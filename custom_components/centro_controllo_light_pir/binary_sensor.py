"""Binary sensor: movimento (OR dei PIR) e luce accesa dall'automazione."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_CONTROLLED, KEY_MOTION
from .entity import LightPirEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MotionSensor(coordinator), ControlledSensor(coordinator)])


class MotionSensor(LightPirEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.MOTION

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_MOTION, "binary_sensor")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data["motion"]


class ControlledSensor(LightPirEntity, BinarySensorEntity):
    _attr_icon = "mdi:lightbulb-auto"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_CONTROLLED, "binary_sensor")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data["controlled"]
