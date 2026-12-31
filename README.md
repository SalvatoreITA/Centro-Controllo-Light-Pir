# 💡 Centro Controllo Light Pir

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v2.0.3-blue.svg)](https://github.com/SalvatoreITA/Centro-Controllo-Light-Pir/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che **accende le luci quando un sensore PIR rileva un movimento** e le spegne da solo dopo il ritardo che scegli tu. Funziona in una **fascia oraria** oppure in base all'**elevazione del sole**.

È nato come luce di cortesia per la notte, ma va bene per bagno, corridoio, cucina e qualsiasi stanza con un sensore di movimento. Si configura tutto dall'interfaccia.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Entità](#entita) · [Come funziona](#funziona) · [Card](#card) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Più stanze**: aggiungi l'integrazione una volta per ogni stanza, ognuna con le sue impostazioni.
- **Uno o più PIR** per stanza: basta che uno rilevi il movimento.
- **Una o più luci** per stanza: luci, prese e interruttori.
- **Modalità orario**: il PIR lavora solo nella fascia che scegli, anche a cavallo della mezzanotte.
- **Modalità sole**: il PIR lavora solo quando è buio, con soglie anche decimali (es. `-1,67`).
- **Countdown** dei secondi che mancano allo spegnimento: riparte a ogni nuovo movimento.
- **Condizioni di attivazione**: se la luce principale è già accesa, quella di cortesia resta spenta.
- **Rispetta i comandi a mano**: una luce accesa da te non viene mai spenta dal PIR.
- **Riprende dopo un riavvio**: impostazioni e countdown in corso vengono salvati.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2024.11** o successivo.
- Almeno un **sensore di movimento** (`binary_sensor`).
- Almeno una **luce**, presa o interruttore (`light` o `switch`).
- Per la modalità sole: l'integrazione **Sole** (`sun.sun`), che di solito è già attiva.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/Centro-Controllo-Light-Pir`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **Centro Controllo Light Pir**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/centro_controllo_light_pir/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **Centro Controllo Light Pir**.

| Campo | Obbligatorio | Descrizione |
| ----- | ----- | ----- |
| **Nome stanza** | Sì | Es. `Bagno`: diventa parte degli entity_id. |
| **Sensori PIR** | Sì | Uno o più sensori di movimento. |
| **Luci da comandare** | Sì | Una o più luci, prese o interruttori. |
| **Condizioni di attivazione** | No | Entità che devono essere **spente** perché il PIR accenda, per esempio la luce principale. Le luci da comandare sono già considerate. |

Per cambiare sensori, luci o condizioni in un secondo momento usa **Configura**.

<a id="entita"></a>

## 📊 Entità create

Esempio con nome `Bagno`:

| Entità | Cosa indica |
| ----- | ----- |
| `sensor.light_pir_bagno_stato` | Lo stato della stanza (vedi sotto), con sensori, luci e condizioni negli attributi. |
| `sensor.light_pir_bagno_countdown` | Secondi che mancano allo spegnimento. |
| `binary_sensor.light_pir_bagno_movimento` | Acceso se almeno un PIR rileva movimento. |
| `binary_sensor.light_pir_bagno_automazione_attiva` | Acceso se la luce è stata accesa dal PIR. |

**Impostazioni:**

| Entità | Cosa fa |
| ----- | ----- |
| `switch.light_pir_bagno_modalita_orario` | Attiva la modalità orario (**di base è accesa**). |
| `switch.light_pir_bagno_modalita_sole` | Attiva la modalità sole (**di base è spenta**). Le due modalità si escludono a vicenda. |
| `time.light_pir_bagno_orario_inizio` / `_orario_fine` | Fascia oraria. Se i due orari sono uguali, come di base (00:00), funziona 24 ore su 24. |
| `number.light_pir_bagno_ritardo_spegnimento` | Secondi di attesa dopo l'ultimo movimento, da 1 a 3600 (di base 120). |
| `number.light_pir_bagno_elevazione_inizio` | *Elevazione sera*: il PIR si attiva quando il sole scende sotto questo valore (di base 0°). |
| `number.light_pir_bagno_elevazione_fine` | *Elevazione mattina*: il PIR smette quando il sole sale oltre questo valore (di base 0°). |

**Valori di `stato`:**

| Stato | Significato |
| ----- | ----- |
| `in_attesa` | Pronto: al prossimo movimento accende. |
| `acceso` | Luce accesa dal PIR, movimento ancora presente. |
| `countdown` | Movimento finito, spegnimento in corso. |
| `manuale` | Luce accesa a mano: il PIR non la tocca. |
| `bloccato` | Una delle condizioni di attivazione è accesa. |
| `fuori_fascia` | Fuori dalla fascia oraria, oppure c'è ancora luce. |
| `disattivato` | Nessuna delle due modalità è attiva. |

<a id="funziona"></a>

## 🚶 Come funziona

1. **Movimento**: se la luce è spenta, la modalità lo permette e nessuna condizione è accesa, la luce si accende.
2. **Fine movimento**: parte il countdown.
3. **Nuovo movimento**: il countdown si annulla e ripartirà da capo.
4. **Countdown finito**: la luce si spegne, anche se nel frattempo la fascia oraria è terminata.

Se spegni la luce a mano, il countdown viene annullato. Se il PIR sparisce mentre la luce è accesa, per esempio con la batteria scarica, il countdown parte lo stesso.

> ℹ️ L'elevazione è l'altezza del sole sull'orizzonte in gradi: a 0° tramonta, sotto zero è già sceso. Più il valore della sera è basso, più tardi il PIR inizia a lavorare.

<a id="card"></a>

## 🎨 Card Lovelace dedicata

Per vedere e comandare tutto in plancia c'è la **[DomHouse Light Pir Card](https://github.com/SalvatoreITA/domhouse-light-pir-card)**: scegli la stanza e trova da sola tutte le entità. Si installa da HACS come repository personalizzato di tipo **Dashboard**.

[![Anteprima della DomHouse Light Pir Card](https://raw.githubusercontent.com/SalvatoreITA/domhouse-light-pir-card/main/images/preview.png)](https://github.com/SalvatoreITA/domhouse-light-pir-card)

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi il package **Centro Controllo Light Pir** di DomHouse.it, rimuovi il suo file da `packages/`, riavvia, installa l'integrazione e crea una stanza con lo stesso sensore e la stessa luce. Orari, soglie e ritardo vanno reimpostati.

Non serve più `sensor.sun_solar_elevation` e non serve sdoppiare il file per ogni stanza.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **La luce non si accende**: guarda il sensore *Stato*. Ti dice se sei fuori fascia, se una condizione blocca l'accensione o se nessuna modalità è attiva.
- **La luce non si spegne**: se lo stato è `manuale` l'hai accesa tu, quindi il PIR la lascia com'è. Se è `acceso`, il sensore sta ancora rilevando movimento.
- **La luce si spegne troppo presto o troppo tardi**: cambia il *Ritardo spegnimento*. Al ritardo si somma il tempo che il PIR impiega a tornare su "nessun movimento".
- **La modalità sole non parte**: verifica che esista `sun.sun`. Se manca, aggiungi l'integrazione **Sole**.
- **Il database cresce**: durante lo spegnimento il countdown si aggiorna ogni secondo. Puoi escluderlo dal `recorder`:

```yaml
recorder:
  exclude:
    entity_globs:
      - sensor.light_pir_*_countdown
```

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
