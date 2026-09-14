"""The vehicle's position as a GPS device tracker."""

from homeassistant.components.device_tracker.config_entry import TrackerEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TeltonikaConfigEntry, TeltonikaCoordinator
from .entity import TeltonikaEntity

ATTRIBUTE_KEYS = ("satellites", "altitude", "heading", "position_fix", "gnss_hdop")


async def async_setup_entry(hass: HomeAssistant, entry: TeltonikaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_new() -> None:
        new = [TeltonikaTracker(coordinator, imei) for imei, vehicle in coordinator.data.items()
               if imei not in known and "latitude" in vehicle.parameters and "longitude" in vehicle.parameters]
        known.update(tracker.imei for tracker in new)
        if new:
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class TeltonikaTracker(TeltonikaEntity, TrackerEntity):
    _attr_name = None  # the entity carries the vehicle's name

    def __init__(self, coordinator: TeltonikaCoordinator, imei: str) -> None:
        super().__init__(coordinator, imei, "position")

    @property
    def name(self) -> None:
        return None

    def _coordinate(self, key: str) -> float | None:
        vehicle = self.vehicle
        value = vehicle.state.get(key) if vehicle else None
        return value.get("value") if value else None

    @property
    def latitude(self) -> float | None:
        return self._coordinate("latitude")

    @property
    def longitude(self) -> float | None:
        return self._coordinate("longitude")

    @property
    def extra_state_attributes(self) -> dict:
        vehicle = self.vehicle
        if vehicle is None:
            return {}
        attributes = {}
        for key in ATTRIBUTE_KEYS:
            value = vehicle.state.get(key)
            if value and value.get("value") is not None:
                attributes[key] = value["value"]
        position = vehicle.state.get("latitude") or {}
        attributes["measured"] = position.get("time_utc")
        if position.get("stale_since"):
            attributes["stale_since"] = position["stale_since"]
        return attributes
