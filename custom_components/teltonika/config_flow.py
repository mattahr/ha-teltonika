"""Config flow: URL + token + entity selection, reauth, and options (selection, safety-poll interval)."""

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .client import TeltonikaAuthError, TeltonikaClient, TeltonikaConnectionError
from .const import (CONF_API_TOKEN, CONF_ENTITIES, CONF_SCAN_INTERVAL, CONF_URL, DEFAULT_SCAN_INTERVAL, DOMAIN,
                    ENABLED_BY_DEFAULT, ENTITIES_ALL, ENTITIES_CURATED, MIN_API_VERSION)

ENTITIES_SELECTOR = SelectSelector(SelectSelectorConfig(options=[ENTITIES_CURATED, ENTITIES_ALL],
                                                        translation_key=CONF_ENTITIES, mode=SelectSelectorMode.LIST))
USER_SCHEMA = vol.Schema({vol.Required(CONF_URL, default="http://localhost:8080"): str,
                          vol.Optional(CONF_API_TOKEN, default=""): str,  # empty when the app runs with auth off
                          vol.Required(CONF_ENTITIES, default=ENTITIES_CURATED): ENTITIES_SELECTOR})


async def validate(hass, url: str, token: str) -> dict:
    snapshot = await TeltonikaClient(async_get_clientsession(hass), url, token).get_snapshot()
    if snapshot.get("api_version", 0) < MIN_API_VERSION or not snapshot.get("instance_id"):
        raise TeltonikaConnectionError("Unsupported app version")
    return snapshot


@callback
def apply_entity_selection(hass: HomeAssistant, entry: ConfigEntry, all_entities: bool) -> None:
    """Enable/disable the entry's existing entities to match the selection. Entities the user disabled by hand stay off."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.disabled_by not in (None, er.RegistryEntryDisabler.INTEGRATION):
            continue
        key = (entity.unique_id or "").partition("_")[2]
        wanted = all_entities or key in ENABLED_BY_DEFAULT
        if (entity.disabled_by is None) != wanted:
            registry.async_update_entity(entity.entity_id,
                                         disabled_by=None if wanted else er.RegistryEntryDisabler.INTEGRATION)


class TeltonikaConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].rstrip("/")
            try:
                snapshot = await validate(self.hass, url, user_input[CONF_API_TOKEN])
            except TeltonikaAuthError:
                errors["base"] = "invalid_auth"
            except TeltonikaConnectionError:
                errors["base"] = "cannot_connect"
            else:
                data = {CONF_URL: url, CONF_API_TOKEN: user_input[CONF_API_TOKEN]}
                await self.async_set_unique_id(snapshot["instance_id"])
                self._abort_if_unique_id_configured(updates=data)
                return self.async_create_entry(title=f"Teltonika ({url})", data=data,
                                               options={CONF_ENTITIES: user_input[CONF_ENTITIES]})
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            try:
                await validate(self.hass, entry.data[CONF_URL], user_input[CONF_API_TOKEN])
            except TeltonikaAuthError:
                errors["base"] = "invalid_auth"
            except TeltonikaConnectionError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_TOKEN: user_input[CONF_API_TOKEN]})
        return self.async_show_form(step_id="reauth_confirm",
                                    data_schema=vol.Schema({vol.Required(CONF_API_TOKEN): str}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return TeltonikaOptionsFlow()


class TeltonikaOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = self.config_entry.options
        if user_input is not None:
            if user_input[CONF_ENTITIES] != options.get(CONF_ENTITIES, ENTITIES_CURATED):
                apply_entity_selection(self.hass, self.config_entry, user_input[CONF_ENTITIES] == ENTITIES_ALL)
            return self.async_create_entry(data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_ENTITIES, default=options.get(CONF_ENTITIES, ENTITIES_CURATED)): ENTITIES_SELECTOR,
            vol.Required(CONF_SCAN_INTERVAL, default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)):
                vol.All(int, vol.Range(min=15, max=600)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
