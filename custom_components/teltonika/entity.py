"""Base entity: one Home Assistant device per vehicle, names from the app."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TeltonikaCoordinator, Vehicle


class TeltonikaEntity(CoordinatorEntity[TeltonikaCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TeltonikaCoordinator, imei: str, key: str) -> None:
        super().__init__(coordinator)
        self.imei = imei
        self.key = key
        self._attr_unique_id = f"{imei}_{key}"

    @property
    def vehicle(self) -> Vehicle | None:
        return self.coordinator.data.get(self.imei)

    @property
    def parameter(self) -> dict | None:
        vehicle = self.vehicle
        return vehicle.parameters.get(self.key) if vehicle else None

    @property
    def value(self) -> dict | None:
        vehicle = self.vehicle
        return vehicle.state.get(self.key) if vehicle else None

    @property
    def device_info(self) -> DeviceInfo:
        vehicle = self.vehicle
        return DeviceInfo(identifiers={(DOMAIN, self.imei)}, name=vehicle.name if vehicle else self.imei,
                          manufacturer="Teltonika", model="FMC003", serial_number=self.imei,
                          configuration_url=self.coordinator.client.url)

    @property
    def name(self) -> str | None:
        parameter = self.parameter
        return parameter["name"] if parameter else self.key

    @property
    def available(self) -> bool:
        return super().available and self.vehicle is not None

    @property
    def extra_state_attributes(self) -> dict | None:
        value = self.value
        if not value:
            return None
        attributes = {"quality": value.get("quality"), "measured": value.get("time_utc"),
                      "received": value.get("received_utc")}
        if value.get("stale_since"):
            attributes["stale_since"] = value["stale_since"]
        if value.get("io_id") is not None:
            attributes["io_id"] = value["io_id"]
        return attributes
