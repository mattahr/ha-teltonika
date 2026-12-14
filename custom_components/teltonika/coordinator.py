"""Keeps one picture of all vehicles: refreshed from /api/snapshot whenever the change stream says so."""

import asyncio
from dataclasses import dataclass
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import TeltonikaAuthError, TeltonikaClient, TeltonikaConnectionError
from .const import CONF_ENTITIES, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN, ENTITIES_ALL, ENTITIES_CURATED

_LOGGER = logging.getLogger(__name__)


@dataclass
class Vehicle:
    imei: str
    name: str
    records: int
    last_received_utc: str | None
    last_record_utc: str | None
    last_delay_s: float | None   # how late the latest record arrived, stored records included
    parameters: dict[str, dict]  # key -> effective catalog entry (only enabled ones)
    state: dict[str, dict]       # key -> {"value", "unit", "quality", "time_utc", ...}


type TeltonikaConfigEntry = ConfigEntry[TeltonikaCoordinator]


class TeltonikaCoordinator(DataUpdateCoordinator[dict[str, Vehicle]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: TeltonikaClient) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=interval),
                         request_refresh_debouncer=Debouncer(hass, _LOGGER, cooldown=0.3, immediate=False))
        self.client = client
        self.all_entities = entry.options.get(CONF_ENTITIES, ENTITIES_CURATED) == ENTITIES_ALL
        self.instance_id: str | None = None
        self.version: str | None = None
        self.stream_connected = False

    @callback
    def start_stream(self) -> None:
        """Run the change stream for as long as the config entry lives."""
        self.config_entry.async_create_background_task(self.hass, self._run_stream(), "teltonika-stream")

    async def _run_stream(self) -> None:
        backoff = 1
        while True:
            try:
                await self.client.stream(self._on_event)
            except TeltonikaAuthError:
                self.stream_connected = False
                self.config_entry.async_start_reauth(self.hass)
                return
            except TeltonikaConnectionError as exc:
                if self.stream_connected:
                    _LOGGER.info("Change stream lost (%s); reconnecting", exc)
                self.stream_connected = False
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)

    @callback
    def _on_event(self, event: dict) -> None:
        if not self.stream_connected:
            self.stream_connected = True
            _LOGGER.info("Change stream connected")
        if event.get("kind") in ("record", "settings", "devices"):
            self.hass.async_create_task(self.async_request_refresh())

    async def _async_update_data(self) -> dict[str, Vehicle]:
        try:
            snapshot = await self.client.get_snapshot()
        except TeltonikaAuthError as exc:
            raise ConfigEntryAuthFailed from exc
        except TeltonikaConnectionError as exc:
            raise UpdateFailed(str(exc)) from exc
        self.instance_id = snapshot.get("instance_id")
        self.version = snapshot.get("version")
        return {
            device["imei"]: Vehicle(
                imei=device["imei"], name=device.get("name") or device["imei"], records=device.get("records", 0),
                last_received_utc=device.get("last_received_utc"), last_record_utc=device.get("last_record_utc"),
                last_delay_s=device.get("last_delay_s"),
                parameters={p["key"]: p for p in device.get("parameters", []) if p.get("enabled", True)},
                state=device.get("state", {}))
            for device in snapshot.get("devices", [])
        }
