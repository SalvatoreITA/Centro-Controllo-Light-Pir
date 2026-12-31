"""Coordinator del Centro Controllo Light Pir.

Sulla falsariga di Batterie/Elettrodomestici: un coordinator per ogni stanza
tiene tutta la logica (PIR -> luce -> countdown -> spegnimento) e PERSISTE su
Store le impostazioni regolabili a runtime + lo stato del countdown, così
sopravvive ai riavvii. Le entità sono CoordinatorEntity che leggono da qui e
scrivono tramite async_set_setting().
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    CONF_BLOCKERS,
    CONF_LIGHTS,
    CONF_NAME,
    CONF_PIR,
    DEFAULT_SETTINGS,
    DOMAIN,
    KEY_DELAY,
    KEY_ELEV_END,
    KEY_ELEV_START,
    KEY_END,
    KEY_START,
    KEY_SUN_MODE,
    KEY_TIME_MODE,
    STATUS_BLOCKED,
    STATUS_COUNTDOWN,
    STATUS_DISABLED,
    STATUS_MANUAL,
    STATUS_ON,
    STATUS_OUT_OF_RANGE,
    STATUS_WAITING,
    SUN_ELEVATION_SENSOR,
    SUN_ENTITY,
)

_LOGGER = logging.getLogger(__name__)


def _parse_time(value: str) -> time:
    """'HH:MM[:SS]' -> time."""
    parts = [int(p) for p in str(value).split(":")]
    while len(parts) < 3:
        parts.append(0)
    return time(parts[0], parts[1], parts[2])


class LightPirCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Gestisce una singola stanza (PIR + luci)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, store: Store) -> None:
        """Inizializza il coordinator."""
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_{entry.entry_id}")
        cfg = {**entry.data, **entry.options}
        self.entry_id = entry.entry_id
        self.room_name: str = cfg[CONF_NAME]
        self.slug: str = slugify(cfg[CONF_NAME])
        self.pir_sensors: list[str] = list(cfg.get(CONF_PIR, []))
        self.lights: list[str] = list(cfg.get(CONF_LIGHTS, []))
        self.blockers: list[str] = [
            e for e in cfg.get(CONF_BLOCKERS, []) if e not in self.lights
        ]

        self._store = store
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.controlled = False  # luce accesa dall'automazione
        self.finishes_at: datetime | None = None
        self._sun_warned = False

        self._unsubs: list[CALLBACK_TYPE] = []
        self._timer_unsub: CALLBACK_TYPE | None = None
        self._tick_unsub: CALLBACK_TYPE | None = None

    # ------------------------------------------------------------------ #
    # Setup / teardown
    # ------------------------------------------------------------------ #
    async def async_setup(self) -> None:
        """Carica lo Store, registra i listener, riprende un countdown pendente."""
        stored = await self._store.async_load() or {}
        for key, value in (stored.get("settings") or {}).items():
            if key in DEFAULT_SETTINGS:
                self.settings[key] = value
        self.controlled = bool(stored.get("controlled", False))

        self._unsubs.append(
            async_track_state_change_event(self.hass, self.pir_sensors, self._on_pir)
        )
        self._unsubs.append(
            async_track_state_change_event(self.hass, self.lights, self._on_light)
        )
        watch = self.blockers + [SUN_ENTITY, SUN_ELEVATION_SENSOR]
        self._unsubs.append(
            async_track_state_change_event(self.hass, watch, self._on_other)
        )

        # Countdown rimasto in sospeso prima del riavvio
        fa = dt_util.parse_datetime(stored["finishes_at"]) if stored.get("finishes_at") else None
        if self.controlled and fa is not None:
            remaining = (fa - dt_util.utcnow()).total_seconds()
            # minimo 10 s per dare tempo alle entità di tornare disponibili
            self._start_timer(max(10, int(remaining)), save=False)

        self._publish()
        # A fine avvio (subito, se HA è già avviato) ricalcola lo stato
        self._unsubs.append(async_at_started(self.hass, self._on_started))

    async def async_shutdown(self) -> None:
        """Rimuove listener e timer, salva subito."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._stop_timer_handles()
        await self._store.async_save(self._data_to_save())
        await super().async_shutdown()

    async def _async_update_data(self) -> dict[str, Any]:
        """Nessun polling: lo stato è guidato dagli eventi."""
        return self._build()

    # ------------------------------------------------------------------ #
    # Stato derivato
    # ------------------------------------------------------------------ #
    def _is_on(self, entity_id: str) -> bool:
        st = self.hass.states.get(entity_id)
        return st is not None and st.state == STATE_ON

    @property
    def motion(self) -> bool:
        """Almeno un PIR in movimento."""
        return any(self._is_on(e) for e in self.pir_sensors)

    @property
    def light_on(self) -> bool:
        """Almeno una luce accesa."""
        return any(self._is_on(e) for e in self.lights)

    @property
    def blocked(self) -> bool:
        """Una delle entità 'condizioni di attivazione' è ON."""
        return any(self._is_on(e) for e in self.blockers)

    @property
    def timer_active(self) -> bool:
        return self._timer_unsub is not None

    @property
    def remaining(self) -> int:
        if not self.timer_active or self.finishes_at is None:
            return 0
        return max(0, round((self.finishes_at - dt_util.utcnow()).total_seconds()))

    def _in_time_window(self) -> bool:
        """Stessa logica della condition 'time' di HA (gestisce la mezzanotte)."""
        now = dt_util.now().time()
        start = _parse_time(self.settings[KEY_START])
        end = _parse_time(self.settings[KEY_END])
        if start < end:
            return start <= now < end
        return now >= start or now < end  # a cavallo della mezzanotte / 24h

    def _sun_data(self) -> tuple[float, bool] | None:
        """(elevazione, in salita) da sun.sun, con ripiego su sensor.sun_solar_elevation."""
        sun = self.hass.states.get(SUN_ENTITY)
        if sun is not None and sun.attributes.get("elevation") is not None:
            try:
                return float(sun.attributes["elevation"]), bool(sun.attributes.get("rising"))
            except (TypeError, ValueError):
                pass
        sensor = self.hass.states.get(SUN_ELEVATION_SENSOR)
        if sensor is not None:
            try:
                elevation = float(sensor.state)
            except (TypeError, ValueError):
                return None
            # senza sun.sun non c'è 'rising': mattina = prima di mezzogiorno solare (circa)
            return elevation, dt_util.now().hour < 13
        return None

    def _sun_ok(self) -> bool:
        """Sera: attiva sotto 'elevazione inizio'. Mattina: fino a 'elevazione fine'."""
        data = self._sun_data()
        if data is None:
            # All'avvio il Sole può non essere ancora caricato: avvisa una sola volta
            # e solo a Home Assistant avviato.
            if self.hass.is_running and not self._sun_warned:
                self._sun_warned = True
                _LOGGER.warning(
                    "%s: modalità Sole attiva ma l'integrazione Sole non è disponibile "
                    "(né sun.sun né %s). Aggiungila da Impostazioni → Dispositivi e servizi",
                    self.room_name,
                    SUN_ELEVATION_SENSOR,
                )
            return False
        self._sun_warned = False
        elevation, rising = data
        if rising:
            return elevation < float(self.settings[KEY_ELEV_END])
        return elevation < float(self.settings[KEY_ELEV_START])

    @property
    def mode_enabled(self) -> bool:
        return bool(self.settings[KEY_TIME_MODE] or self.settings[KEY_SUN_MODE])

    def _mode_allows(self) -> bool:
        if self.settings[KEY_TIME_MODE] and self._in_time_window():
            return True
        if self.settings[KEY_SUN_MODE] and self._sun_ok():
            return True
        return False

    def _status(self) -> str:
        if self.controlled and self.timer_active:
            return STATUS_COUNTDOWN
        if self.controlled:
            return STATUS_ON
        if self.light_on:
            return STATUS_MANUAL
        if not self.mode_enabled:
            return STATUS_DISABLED
        if not self._mode_allows():
            return STATUS_OUT_OF_RANGE
        if self.blocked:
            return STATUS_BLOCKED
        return STATUS_WAITING

    def _build(self) -> dict[str, Any]:
        return {
            **self.settings,
            "motion": self.motion,
            "light_on": self.light_on,
            "controlled": self.controlled,
            "blocked": self.blocked,
            "timer_active": self.timer_active,
            "remaining": self.remaining,
            "finishes_at": self.finishes_at.isoformat() if self.timer_active and self.finishes_at else None,
            "status": self._status(),
        }

    @callback
    def _publish(self) -> None:
        self.async_set_updated_data(self._build())

    # ------------------------------------------------------------------ #
    # Eventi
    # ------------------------------------------------------------------ #
    @callback
    def _on_pir(self, event: Event) -> None:
        new = event.data.get("new_state")
        old = event.data.get("old_state")
        if new is None:
            return
        if new.state == STATE_ON and (old is None or old.state != STATE_ON):
            self._motion_on()
        elif new.state != STATE_ON and not self.motion:
            # off, oppure PIR sparito (batteria scarica): la luce non deve restare accesa
            self._motion_off()
        self._publish()

    @callback
    def _on_light(self, event: Event) -> None:
        new = event.data.get("new_state")
        # Luce spenta a mano (o da altro): annulla countdown e controllo
        if new is not None and new.state == STATE_OFF and not self.light_on:
            if self.controlled or self.timer_active:
                self._cancel_timer()
                self.controlled = False
                self._save()
        elif new is not None and new.state == STATE_ON and not self.motion:
            # Luce lenta: il movimento è finito prima che risultasse accesa
            self._motion_off()
        self._publish()

    @callback
    def _on_other(self, _event: Event) -> None:
        self._publish()

    @callback
    def _on_started(self, _hass: HomeAssistant) -> None:
        if self.controlled:
            states = [self.hass.states.get(e) for e in self.lights]
            if all(st is not None and st.state == STATE_OFF for st in states):
                # Spenta mentre HA era fermo
                self._cancel_timer()
                self.controlled = False
                self._save()
            elif not self.motion:
                # Il movimento è finito mentre HA era fermo
                self._motion_off()
        self._publish()

    # ------------------------------------------------------------------ #
    # Logica
    # ------------------------------------------------------------------ #
    @callback
    def _motion_on(self) -> None:
        """Movimento: annulla il countdown ed eventualmente accende."""
        self._cancel_timer()
        if self.light_on:  # già accesa (a mano o da noi): niente da fare
            return
        if not self._mode_allows() or self.blocked:
            return
        self.controlled = True
        self._save()
        self.hass.async_create_task(self._async_switch("turn_on"))

    @callback
    def _motion_off(self) -> None:
        """Nessun movimento: parte il countdown se la luce l'abbiamo accesa noi."""
        if not self.controlled or not self.light_on or self.timer_active:
            return
        self._start_timer(int(self.settings[KEY_DELAY]))

    @callback
    def _timer_finished(self, _now: datetime) -> None:
        self._stop_timer_handles()
        self.finishes_at = None
        if self.controlled and not self.motion:
            self.controlled = False
            self.hass.async_create_task(self._async_switch("turn_off"))
        self._save()
        self._publish()

    async def _async_switch(self, action: str) -> None:
        await self.hass.services.async_call(
            "homeassistant", action, {"entity_id": self.lights}, blocking=False
        )

    # ------------------------------------------------------------------ #
    # Timer interno (sostituisce timer.countdown_light_pir_X)
    # ------------------------------------------------------------------ #
    @callback
    def _start_timer(self, seconds: int, save: bool = True) -> None:
        self._stop_timer_handles()
        self.finishes_at = dt_util.utcnow() + timedelta(seconds=seconds)
        self._timer_unsub = async_call_later(self.hass, seconds, self._timer_finished)
        self._tick_unsub = async_track_time_interval(
            self.hass, self._tick, timedelta(seconds=1)
        )
        if save:
            self._save()

    @callback
    def _tick(self, _now: datetime) -> None:
        self._publish()

    @callback
    def _cancel_timer(self) -> None:
        if self.timer_active:
            self._stop_timer_handles()
            self.finishes_at = None
            self._save()

    @callback
    def _stop_timer_handles(self) -> None:
        if self._timer_unsub:
            self._timer_unsub()
            self._timer_unsub = None
        if self._tick_unsub:
            self._tick_unsub()
            self._tick_unsub = None

    # ------------------------------------------------------------------ #
    # Impostazioni (chiamate dalle entità)
    # ------------------------------------------------------------------ #
    async def async_set_setting(self, key: str, value: Any) -> None:
        """Aggiorna un'impostazione, la salva e notifica le entità."""
        self.settings[key] = value
        # Orario e Sole si escludono a vicenda (come nel package originale)
        if key == KEY_TIME_MODE and value:
            self.settings[KEY_SUN_MODE] = False
        elif key == KEY_SUN_MODE and value:
            self.settings[KEY_TIME_MODE] = False
        self._save()
        self._publish()

    # ------------------------------------------------------------------ #
    # Persistenza
    # ------------------------------------------------------------------ #
    def _data_to_save(self) -> dict[str, Any]:
        return {
            "settings": self.settings,
            "controlled": self.controlled,
            "finishes_at": self.finishes_at.isoformat() if self.timer_active and self.finishes_at else None,
        }

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(self._data_to_save, 1)
