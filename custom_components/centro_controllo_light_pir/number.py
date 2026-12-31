"""Number: ritardo spegnimento ed elevazioni sole."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import DEGREE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DELAY_MAX,
    DELAY_MIN,
    DOMAIN,
    ELEV_MAX,
    ELEV_MIN,
    KEY_DELAY,
    KEY_ELEV_END,
    KEY_ELEV_START,
)
from .entity import LightPirEntity

# key: (min, max, unità, icona)
_NUMBERS = {
    KEY_DELAY: (DELAY_MIN, DELAY_MAX, UnitOfTime.SECONDS, "mdi:history"),
    KEY_ELEV_START: (ELEV_MIN, ELEV_MAX, DEGREE, "mdi:sun-angle-outline"),
    KEY_ELEV_END: (ELEV_MIN, ELEV_MAX, DEGREE, "mdi:sun-angle-outline"),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(LightPirNumber(coordinator, key) for key in _NUMBERS)


class LightPirNumber(LightPirEntity, NumberEntity):
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "number")
        vmin, vmax, unit, icon = _NUMBERS[key]
        # Ritardo: secondi interi. Elevazioni: fino a 2 decimali (es. 1,67°)
        self._attr_native_step = 1 if key == KEY_DELAY else 0.01
        self._attr_native_min_value = vmin
        self._attr_native_max_value = vmax
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    @property
    def native_value(self) -> float:
        return float(self.coordinator.settings[self._key])

    async def async_set_native_value(self, value: float) -> None:
        value = int(round(value)) if self._key == KEY_DELAY else round(float(value), 2)
        await self.coordinator.async_set_setting(self._key, value)
