"""Time: orario inizio / fine funzionamento."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_END, KEY_START
from .coordinator import _parse_time
from .entity import LightPirEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(LightPirTime(coordinator, key) for key in (KEY_START, KEY_END))


class LightPirTime(LightPirEntity, TimeEntity):
    _attr_icon = "mdi:clock-time-four-outline"

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "time")

    @property
    def native_value(self) -> time:
        return _parse_time(self.coordinator.settings[self._key])

    async def async_set_value(self, value: time) -> None:
        await self.coordinator.async_set_setting(self._key, value.strftime("%H:%M:%S"))
