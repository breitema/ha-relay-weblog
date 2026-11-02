"""Electricity sensors for the WebLog 250 meter."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity import DeviceInfo
from .const import DOMAIN

# Verified positions for SBC ALE3D5FM10C3A00; other meters may use different ordering.
SENSORS = (
    ("energy", "Energy", 0, "kWh", SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING),
    ("power", "Power", 16, "kW", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
    ("voltage_l1", "Voltage L1", 2, "V", SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT),
    ("voltage_l2", "Voltage L2", 6, "V", SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT),
    ("voltage_l3", "Voltage L3", 10, "V", SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT),
    ("current_l1", "Current L1", 3, "A", SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT),
    ("current_l2", "Current L2", 7, "A", SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT),
    ("current_l3", "Current L3", 11, "A", SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT),
    ("power_l1", "Power L1", 4, "kW", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
    ("power_l2", "Power L2", 8, "kW", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
    ("power_l3", "Power L3", 12, "kW", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    meter_uids = entry.options.get("meter_uids", [entry.data["meter_uid"]])
    meter_names = entry.options.get("meter_names", {})
    async_add_entities([
        WebLogSensor(
            coordinator,
            entry,
            meter_uid,
            meter_names.get(str(meter_uid), f"Meter {meter_uid}"),
            meter_uid == entry.data.get("meter_uid"),
            *spec,
        )
        for meter_uid in meter_uids
        for spec in SENSORS
    ])

class WebLogSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, meter_uid, meter_name, is_legacy_meter, key, label, index, unit, device_class, state_class):
        super().__init__(coordinator)
        self._meter_uid = meter_uid
        self._index = index
        self._attr_unique_id = (
            f"{entry.entry_id}_{key}"
            if is_legacy_meter
            else f"{entry.entry_id}_{meter_uid}_{key}"
        )
        self._attr_name = label
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_state_class = state_class
        self._attr_device_info = DeviceInfo(
            identifiers={
                (
                    DOMAIN,
                    entry.entry_id if is_legacy_meter else f"{entry.entry_id}_{meter_uid}",
                )
            },
            name=entry.title if is_legacy_meter else f"{entry.title} - {meter_name}",
            manufacturer="Relay / Saia-Burgess Controls",
            model="WebLog 250 M-Bus meter",
        )

    @property
    def native_value(self):
        try:
            return float(self.coordinator.data[self._meter_uid][self._index]["Value"])
        except (ValueError, TypeError, KeyError, IndexError):
            return None
