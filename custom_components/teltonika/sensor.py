"""Number, enum and text parameters, plus last-seen timestamps and delivery delay, as sensors."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DIAGNOSTIC_KEYS, ENABLED_BY_DEFAULT, KEY_DEVICE_CLASS, STATE_CLASS, UNIT_DEVICE_CLASS, UNIT_MAP
from .coordinator import TeltonikaConfigEntry, TeltonikaCoordinator
from .entity import TeltonikaEntity

SENSOR_KINDS = {"number", "enum", "text", "timestamp"}
POSITION_KEYS = {"latitude", "longitude"}
TIMESTAMPS = {"last_seen": "Last seen", "last_record": "Last record"}
DELAY_KEY = "delivery_delay"


async def async_setup_entry(hass: HomeAssistant, entry: TeltonikaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_new() -> None:
        new: list[SensorEntity] = []
        for imei, vehicle in coordinator.data.items():
            for key, parameter in vehicle.parameters.items():
                if parameter["kind"] not in SENSOR_KINDS or key in POSITION_KEYS or f"{imei}_{key}" in known:
                    continue
                known.add(f"{imei}_{key}")
                new.append(TeltonikaSensor(coordinator, imei, key))
            for key in TIMESTAMPS:
                if f"{imei}_{key}" not in known:
                    known.add(f"{imei}_{key}")
                    new.append(TeltonikaTimestampSensor(coordinator, imei, key))
            if f"{imei}_{DELAY_KEY}" not in known:
                known.add(f"{imei}_{DELAY_KEY}")
                new.append(TeltonikaDelaySensor(coordinator, imei, DELAY_KEY))
        if new:
            async_add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class TeltonikaSensor(TeltonikaEntity, SensorEntity):
    def __init__(self, coordinator: TeltonikaCoordinator, imei: str, key: str) -> None:
        super().__init__(coordinator, imei, key)
        parameter = self.parameter or {}
        self._attr_entity_registry_enabled_default = coordinator.all_entities or key in ENABLED_BY_DEFAULT
        if key in DIAGNOSTIC_KEYS:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self.kind = parameter.get("kind", "text")
        if self.kind == "timestamp":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif self.kind == "enum":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(parameter.get("options", []))
        elif self.kind == "number":
            unit = UNIT_MAP.get(parameter.get("unit"), parameter.get("unit"))
            self._attr_native_unit_of_measurement = unit
            self._attr_device_class = KEY_DEVICE_CLASS.get(key, UNIT_DEVICE_CLASS.get(unit))
            self._attr_state_class = STATE_CLASS.get(parameter.get("state_class"))

    @property
    def native_value(self):
        value = self.value
        if not value or value.get("value") is None:
            return None
        if self.kind == "enum" and value["value"] not in (self._attr_options or []):
            return None
        if self.kind == "timestamp":
            return dt_util.parse_datetime(value["value"]) if isinstance(value["value"], str) else None
        return value["value"]


class TeltonikaTimestampSensor(TeltonikaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def name(self) -> str:
        return TIMESTAMPS[self.key]

    @property
    def native_value(self):
        vehicle = self.vehicle
        if vehicle is None:
            return None
        raw = vehicle.last_received_utc if self.key == "last_seen" else vehicle.last_record_utc
        return dt_util.parse_datetime(raw) if raw else None


class TeltonikaDelaySensor(TeltonikaEntity, SensorEntity):
    """Seconds from measurement to arrival for the latest record. Large while the tracker sends stored
    records after a time without connection; those don't wake the event stream, so the safety poll updates it."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def name(self) -> str:
        return "Delivery delay"

    @property
    def native_value(self):
        vehicle = self.vehicle
        return vehicle.last_delay_s if vehicle else None
