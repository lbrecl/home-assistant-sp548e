from homeassistant.components.number import NumberEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .codec import CAT,PARAMS

async def async_setup_entry(hass,entry,async_add_entities):
    if entry.runtime_data.experimental:
        async_add_entities([Setting(entry.runtime_data,key,name) for key,name in
              [('speed','Vitesse'),('length','Longueur d’effet'),('gain','Sensibilité')]])

class Setting(CoordinatorEntity,NumberEntity):
    _attr_has_entity_name=True
    _attr_native_step=1

    def __init__(self,c,k,name):
        super().__init__(c)
        self.key=k
        self._attr_name=name
        self._attr_device_info=c.info
        self._attr_unique_id=c.client.mac+'_'+k
        _,self._attr_native_min_value,self._attr_native_max_value=PARAMS[k]

    @property
    def available(self):
        s=self.coordinator.data
        fx=CAT.get(str(s['mode']),{}).get(str(s['effect']),{})
        return super().available and bool(fx.get(self.key) or (self.key=='gain' and s['mode']==5))

    @property
    def native_value(self):
        return self.coordinator.data[self.key]

    async def async_set_native_value(self,value):
        await self.coordinator.apply([dict(cmd=self.key,value=int(value))])
