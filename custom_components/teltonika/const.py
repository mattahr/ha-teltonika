"""Constants and catalog-to-Home-Assistant mappings."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import CONF_API_TOKEN, CONF_SCAN_INTERVAL, CONF_URL  # noqa: F401  re-exported

DOMAIN = "teltonika"
DEFAULT_SCAN_INTERVAL = 60  # safety poll; the event stream delivers changes within a second
CONF_ENTITIES = "entities"  # "curated" (ENABLED_BY_DEFAULT on, the rest disabled) or "all"
ENTITIES_CURATED = "curated"
ENTITIES_ALL = "all"
MIN_API_VERSION = 1

# The app's unit strings -> Home Assistant's.
UNIT_MAP = {"l": "L", "l/h": "L/h", "l/100km": "L/100 km"}

UNIT_DEVICE_CLASS = {
    "°C": SensorDeviceClass.TEMPERATURE, "V": SensorDeviceClass.VOLTAGE, "A": SensorDeviceClass.CURRENT,
    "km/h": SensorDeviceClass.SPEED, "km": SensorDeviceClass.DISTANCE, "m": SensorDeviceClass.DISTANCE,
    "kPa": SensorDeviceClass.PRESSURE, "L": SensorDeviceClass.VOLUME_STORAGE,
    "s": SensorDeviceClass.DURATION, "min": SensorDeviceClass.DURATION,
}
KEY_DEVICE_CLASS = {"device_battery_level": SensorDeviceClass.BATTERY, "refuel_total": SensorDeviceClass.VOLUME}
BINARY_DEVICE_CLASS = {"movement": BinarySensorDeviceClass.MOVING, "instant_movement": BinarySensorDeviceClass.MOVING,
                       "ignition": BinarySensorDeviceClass.RUNNING}
STATE_CLASS = {"measurement": SensorStateClass.MEASUREMENT, "total_increasing": SensorStateClass.TOTAL_INCREASING}

# The tracker's own housekeeping values: shown under Diagnostic on the device page.
DIAGNOSTIC_KEYS = {
    "device_battery_level", "device_battery_voltage", "device_battery_current", "gsm_signal", "mobile_operator",
    "mobile_operator_code", "gnss_status", "gnss_hdop", "gnss_pdop", "satellites", "position_fix", "sleep_mode",
    "coordinate_text", "vin", "last_seen", "last_record", "device_odometer", "gnss_io_speed",
}

# Curated set that is enabled when a vehicle is added; everything else exists but is disabled in HA.
ENABLED_BY_DEFAULT = {
    "position", "ignition", "movement", "gnss_speed", "obd_engine_rpm", "obd_coolant_temperature",
    "obd_intake_air_temperature", "external_voltage", "obd_oem_odometer", "obd_oem_fuel_level", "trip_odometer",
    "obd_dtc_count", "gsm_signal", "mobile_operator", "device_battery_level", "satellites", "sleep_mode", "vin",
    "last_seen", "last_record", "last_refuel_datetime", "last_refuel_volume", "refuel_total", "power_source",
}
