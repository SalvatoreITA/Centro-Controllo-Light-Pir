"""Switch: modalità Orario / modalità Elevazione Sole (mutuamente esclusive)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_SUN_MODE, KEY_TIME_MODE
from .entity import LightPirEntity

_ICONS = {KEY_TIME_MODE: "mdi:clock-outline", KEY_SUN_MODE: "mdi:weather-sunset"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(LightPirSwitch(coordinator, key) for key in _ICONS)


class LightPirSwitch(LightPirEntity, SwitchEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "switch")
        self._attr_icon = _ICONS[key]

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.settings[self._key])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, False)
