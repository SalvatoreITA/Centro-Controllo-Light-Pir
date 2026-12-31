"""Costanti per l'integrazione Centro Controllo Light Pir (DomHouse.it)."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "centro_controllo_light_pir"
VERSION = "2.0.3"
MANUFACTURER = "DomHouse.it"
MODEL = "Centro Controllo Light Pir"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

# Prefisso entity_id: es. switch.light_pir_bagno_modalita_orario
ENTITY_PREFIX = "light_pir"

# ---- Chiavi di configurazione (config entry data/options) ----
CONF_NAME = "nome"
CONF_PIR = "sensori_pir"
CONF_LIGHTS = "luci"
CONF_BLOCKERS = "condizioni_attivazione"

# ---- Storage ----
STORAGE_VERSION = 1

# ---- Chiavi impostazioni regolabili a runtime (persistenti) ----
KEY_TIME_MODE = "modalita_orario"
KEY_SUN_MODE = "modalita_sole"
KEY_START = "orario_inizio"
KEY_END = "orario_fine"
KEY_DELAY = "ritardo_spegnimento"
KEY_ELEV_START = "elevazione_inizio"
KEY_ELEV_END = "elevazione_fine"

DEFAULT_SETTINGS: dict = {
    KEY_TIME_MODE: True,
    KEY_SUN_MODE: False,
    KEY_START: "00:00:00",  # inizio == fine  ->  sempre attivo (24h)
    KEY_END: "00:00:00",
    KEY_DELAY: 120,
    KEY_ELEV_START: 0,
    KEY_ELEV_END: 0,
}

# ---- Limiti entità number ----
DELAY_MIN, DELAY_MAX = 1, 3600
ELEV_MIN, ELEV_MAX = -20, 90

# ---- Chiavi entità di sola lettura ----
KEY_COUNTDOWN = "countdown"
KEY_STATUS = "stato"
KEY_MOTION = "movimento"
KEY_CONTROLLED = "automazione_attiva"

# ---- Stati del sensore "Stato" ----
STATUS_DISABLED = "disattivato"
STATUS_OUT_OF_RANGE = "fuori_fascia"
STATUS_BLOCKED = "bloccato"
STATUS_WAITING = "in_attesa"
STATUS_ON = "acceso"
STATUS_COUNTDOWN = "countdown"
STATUS_MANUAL = "manuale"

STATUS_OPTIONS = [
    STATUS_DISABLED,
    STATUS_OUT_OF_RANGE,
    STATUS_BLOCKED,
    STATUS_WAITING,
    STATUS_ON,
    STATUS_COUNTDOWN,
    STATUS_MANUAL,
]

SUN_ENTITY = "sun.sun"
SUN_ELEVATION_SENSOR = "sensor.sun_solar_elevation"
