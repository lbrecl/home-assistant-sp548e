from homeassistant.components.light import LightEntity, ColorMode, LightEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .codec import CAT, LIMIT

EFFECTS={f'{m}.{i} · {fx["name"]}':(int(m),int(i)) for m,items in CAT.items() for i,fx in items.items()}


async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Strip(entry.runtime_data)])


class Strip(CoordinatorEntity,LightEntity):
    _attr_has_entity_name=True
    _attr_name=None
    _attr_supported_color_modes={ColorMode.RGB}
    _attr_color_mode=ColorMode.RGB

    def __init__(self,coordinator):
        super().__init__(coordinator)
        self._attr_device_info=coordinator.info
        self._attr_unique_id=coordinator.client.mac
        if coordinator.experimental:
            self._attr_supported_features=LightEntityFeature.EFFECT
            self._attr_effect_list=list(EFFECTS)

    @property
    def is_on(self):
        return self.coordinator.data['power']

    @property
    def brightness(self):
        return self.coordinator.data['brightness']

    @property
    def rgb_color(self):
        s=self.coordinator.data
        return tuple(s['static_rgb']) if s['mode']==1 else None

    @property
    def effect(self):
        s=self.coordinator.data
        if self.coordinator.experimental:
            return next((k for k,v in EFFECTS.items() if v==(s['mode'],s['effect'])),None)
        return None

    async def async_turn_off(self,**kwargs):
        await self.coordinator.apply([{'cmd':'power','value':0}])

    async def async_turn_on(self,**kwargs):
        s=self.coordinator.data
        level=max(1,min(LIMIT,kwargs.get('brightness',s['brightness'])))
        steps=[]
        if 'effect' in kwargs:
            if not self.coordinator.experimental or kwargs['effect'] not in EFFECTS:
                raise HomeAssistantError('Effet non autorisé')
            mode,index=EFFECTS[kwargs['effect']]
            if mode==1:
                steps.append(dict(cmd='rgb',value=s['static_rgb'],level=level))
            else:
                steps.append(dict(cmd='effect',mode=mode,value=index,level=level))
        elif 'rgb_color' in kwargs:
            steps.append(dict(cmd='rgb',value=list(kwargs['rgb_color']),level=level))
        elif 'brightness' in kwargs:
            steps.append(dict(cmd='brightness',value=level))
        if not self.is_on or not steps:
            steps.append(dict(cmd='power',value=1))
        await self.coordinator.apply(steps)
