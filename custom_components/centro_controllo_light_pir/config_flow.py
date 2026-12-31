"""Config flow: una voce per ogni stanza/PIR."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.util import slugify

from .const import CONF_BLOCKERS, CONF_LIGHTS, CONF_NAME, CONF_PIR, DOMAIN


def _schema(current: dict[str, Any], with_name: bool) -> vol.Schema:
    fields: dict = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=current.get(CONF_NAME, ""))] = (
            selector.TextSelector()
        )
    fields[vol.Required(CONF_PIR, default=current.get(CONF_PIR, []))] = (
        selector.EntitySelector(
            selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
        )
    )
    fields[vol.Required(CONF_LIGHTS, default=current.get(CONF_LIGHTS, []))] = (
        selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["light", "switch"], multiple=True)
        )
    )
    fields[vol.Optional(CONF_BLOCKERS, default=current.get(CONF_BLOCKERS, []))] = (
        selector.EntitySelector(selector.EntitySelectorConfig(multiple=True))
    )
    return vol.Schema(fields)


def _validate(user_input: dict[str, Any]) -> dict[str, str]:
    """Servono almeno un PIR e una luce."""
    errors: dict[str, str] = {}
    if not user_input.get(CONF_PIR):
        errors[CONF_PIR] = "nessun_pir"
    if not user_input.get(CONF_LIGHTS):
        errors[CONF_LIGHTS] = "nessuna_luce"
    return errors


class LightPirConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Aggiunge una stanza."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            name = user_input[CONF_NAME].strip()
            if not name:
                errors[CONF_NAME] = "nome_vuoto"
            if not errors:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                user_input[CONF_NAME] = name
                return self.async_create_entry(title=name, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}, with_name=True),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LightPirOptionsFlow:
        return LightPirOptionsFlow(config_entry)


class LightPirOptionsFlow(config_entries.OptionsFlow):
    """Modifica PIR / luci / condizioni di una stanza esistente."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(title="", data=user_input)

        current = {**self._entry.data, **self._entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(user_input or current, with_name=False),
            errors=errors,
        )
