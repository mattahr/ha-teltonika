"""Boolean parameters (ignition, movement, position fix) as binary sensors."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import BINARY_DEVICE_CLASS, DIAGNOSTIC_KEYS, ENABLED_BY_DEFAULT
from .coordinator import TeltonikaConfigEntry, TeltonikaCoordinator
from .entity import TeltonikaEntity


async def async_setup_entry(hass: HomeAssistant, entry: TeltonikaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_new() -> None:
        new = []
        for imei, vehicle in coordinator.data.items():
            for key, parameter in vehicle.parameters.items():
                if parameter["kind"] != "boolean" or f"{imei}_{key}" in known:
                    continue
                known.add(f"{imei}_{key}")
                new.append(TeltonikaBinarySensor(coordinator, imei, key))
        if new:
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class TeltonikaBinarySensor(TeltonikaEntity, BinarySensorEntity):
    def __init__(self, coordinator: TeltonikaCoordinator, imei: str, key: str) -> None:
        super().__init__(coordinator, imei, key)
        self._attr_entity_registry_enabled_default = coordinator.all_entities or key in ENABLED_BY_DEFAULT
        self._attr_device_class = BINARY_DEVICE_CLASS.get(key)
        if key in DIAGNOSTIC_KEYS:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        value = self.value
        if not value or value.get("value") is None:
            return None
        return bool(value["value"])
