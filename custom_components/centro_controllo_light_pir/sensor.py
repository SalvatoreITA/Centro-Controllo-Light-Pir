"""Sensori: countdown (secondi rimanenti) e stato."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_COUNTDOWN, KEY_STATUS, STATUS_OPTIONS
from .entity import LightPirEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CountdownSensor(coordinator), StatusSensor(coordinator)])


class CountdownSensor(LightPirEntity, SensorEntity):
    _attr_icon = "mdi:timer-sand"
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_COUNTDOWN, "sensor")

    @property
    def native_value(self) -> int:
        return self.coordinator.data["remaining"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {
            "attivo": d["timer_active"],
            "termina_alle": d["finishes_at"],
            "durata": d["ritardo_spegnimento"],
        }


class StatusSensor(LightPirEntity, SensorEntity):
    _attr_icon = "mdi:motion-sensor"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUS_OPTIONS

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_STATUS, "sensor")

    @property
    def native_value(self) -> str:
        return self.coordinator.data["status"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        return {
            "sensori_pir": c.pir_sensors,
            "luci": c.lights,
            "condizioni_attivazione": c.blockers,
            "bloccato": c.data["blocked"],
            "luce_accesa": c.data["light_on"],
        }
