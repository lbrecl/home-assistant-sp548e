"""Experimental choices, available only when supported by the active mode."""
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .codec import CAT

CHOICES = {
    'direction': ('Sens', ['Sens 0', 'Sens 1']),
    'play': ('Animation', ['Pause', 'Lecture']),
    'loop': ('Défilement automatique', ['Arrêt', 'Marche']),
    'audio': ('Entrée musicale', ['Micro intégré', 'Lecteur', 'Micro externe']),
}


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data.experimental:
        async_add_entities([Choice(entry.runtime_data, key) for key in CHOICES])


class Choice(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_name, self._attr_options = CHOICES[key]
        self._attr_unique_id = coordinator.client.mac + '_' + key
        self._attr_device_info = coordinator.info

    @property
    def available(self):
        state = self.coordinator.data
        mode = state['mode']
        fx = CAT.get(str(mode), {}).get(str(state['effect']), {})
        return super().available and bool(
            fx.get(self.key) or (self.key == 'loop' and mode in (3, 5))
            or (self.key == 'audio' and mode == 5)
        )

    @property
    def current_option(self):
        value = self.coordinator.data[self.key]
        return self.options[value] if 0 <= value < len(self.options) else None

    async def async_select_option(self, option):
        await self.coordinator.apply([dict(cmd=self.key, value=self.options.index(option))])
