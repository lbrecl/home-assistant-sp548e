import importlib
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Reading(entry.runtime_data,k,name) for k,name in
        [('ms','Durée TCP'),('mode','Mode'),('effect','Effet'),('audio','Source audio'),
         ('order_index','Indice ordre couleur'),('transition_effect','Transition marche arrêt'),
         ('transition_speed','Vitesse de transition'),('transition_pixels','Pixels de transition'),
         ('startup','Indice de démarrage')]])

    if 'bluetooth' in hass.config.components:
        api=await hass.async_add_executor_job(importlib.import_module,'homeassistant.components.bluetooth')
        async_add_entities([Signal(entry.runtime_data,api.async_discovered_service_info)])


class Reading(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    _attr_entity_category=EntityCategory.DIAGNOSTIC

    def __init__(self,c,k,name):
        super().__init__(c)
        self.key=k
        self._attr_unique_id=c.client.mac+'_'+k
        self._attr_name=name
        self._attr_device_info=c.info
        if k=='ms':
            self._attr_native_unit_of_measurement='ms'

    @property
    def native_value(self):
        return self.coordinator.data[self.key]


def candidate_signal(reports, mac):
    """Match the embedded LAN MAC even when passive BLE omits the scan response."""
    target = b'\x63\x10' + bytes.fromhex(mac.replace(':', ''))
    matches = [r for r in reports if r.manufacturer_data.get(0x5053) == target]
    if len(matches) == 1 and isinstance(matches[0].rssi, int) and -127 <= matches[0].rssi < 0:
        return matches[0].rssi
    return None


class Signal(Reading):
    """Existing HA discovery cache only. Only the manufacturer payload is used for correlation."""
    _attr_native_unit_of_measurement='dBm'

    def __init__(self,c,discovered):
        super().__init__(c,'candidate','Signal BLE du ruban')
        self.discovered=discovered

    @property
    def native_value(self):
        if 'bluetooth' not in self.hass.config.components:
            return None
        return candidate_signal(self.discovered(self.hass,connectable=False),self.coordinator.client.mac)
