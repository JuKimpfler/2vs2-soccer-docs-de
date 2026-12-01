# Schalter & Taster

Alle Bedienelemente des Roboters: fünf Schalter, der Start-Schalter, fünf Taster und die RCJ-Jury-Start-Schnittstelle. Sie hängen an zwei TCA9534-Expandern auf dem SwitchBoard und werden von `systemlib` ausgewertet.

- **Board:** Teensy 4.0 · **Bus:** `Wire1` · **Treiber:** `lib/fancyBTN/fancyBTN.h` (+ TCA9534DW, siehe [I/O-Expander](io-expander.md))
- **Relevanter Code:** `readExpanders()`, `giveStart()`, `updateMotors()` in `lib/systemlib/systemlib.cpp`

## Verwendung im Hauptprogramm

- **Aufruf:** `readExpanders()` alle 50 ms (Guard `gExp`); `fancyBTN.update()` dagegen **jeden Zyklus**.
- **Taktik/Start:** `giveStart()` entscheidet über RCJ-Jury oder physischen Start-Schalter; die `fancyBTNstates[5]` stehen für Menüs/Debug bereit.
- **Sicherheit:** Der Kill-Schalter wird in `updateMotors()` aus dem Cache gelesen; bei `swValid == false` stoppt `SW_FAILSAFE_KILL` alle Motoren.

## Pin-Belegung

Am SwitchBoard hängen zwei TCA9534 (reine Eingänge, Power-Up-Default):

| IC1 = `SW_EXP` (0x26) | | IC2 = `Button_EXP` (0x27) | |
|---|---|---|---|
| P0…P4 | SW5…SW1 (`swPin(4…0)` → `SWI[0…4]`) | P0…P4 | BTN1…BTN5 (`btnPin(0…4)`, je ein `fancyBTN`) |
| P5 | **Start** (`startSwitch = !swPin(5)` — low aktiv) | P5 | **RCJ** (`RCJ = btnPin(5)`) |
| P6 | RCJ-Disable (`RCJ_Disable = swPin(6)`) | P6 | RCJ-Out2 |
| P7 | RCJ erkannt (`RCJ_present = swPin(7)`) | P7 | PX2_DIO |

Dazu am Main-Board: `MAIN_SWITCH1` (Bit 14) und `MAIN_BUTTON1` (Bit 15) am IC7.

## Lesen: `readExpanders()`

- Die I2C-Lesezugriffe werden auf **`EXP_READ_PERIOD_MS` = 50 ms** gedrosselt (Schalter/Taster ändern sich nur durch Menschenhand); die Rohtableben liegen im Cache (`swByte`, `btnByte`).
- Der Block ist mit `gExp` (SensorGuard, Budget 2500 µs) bewacht; wenn er nicht darf, bleiben die letzten Bytes stehen.
- **`fancyBTN.update(...)` läuft dagegen in jedem Zyklus** — sonst bliebe z. B. `fancy_CLICKED` 50 ms stehen und würde in vielen Loop-Durchläufen als neuer Klick fehlinterpretiert.
- `swValid` zeigt an, ob die Schalterdaten belastbar sind (bei `SYS_SWITCHBOARD_ON_ESP` zusätzlich: `datasync.isConnected()`).

## fancyBTN: Entprellen und Klick-Erkennung

`lib/fancyBTN/fancyBTN.h` ist ein winziger Taster-Parser: `update(bool pressed)` pro Zyklus, `getStatusCode()` liefert den Zustand. Die Instanzierung in `systemlib.cpp` leitet die Schwellen aus der 50-ms-Leseperiode ab:

| Parameter | Wert im Code | Bedeutung |
|---|---|---|
| `sensitivity` | `BTN_DOUBLE_WINDOW_MS / 2` = 200 | Einheit 2 ms → Doppelklick-Fenster `BTN_DOUBLE_WINDOW_MS` = 400 ms |
| `longPressTime` | `BTN_LONG_PRESS_MS / 500` = 2 | Einheit 0,5 s → langer Druck `BTN_LONG_PRESS_MS` = 1000 ms |
| `debounceTime` | `BTN_DEBOUNCE_MS` = 40 | Entprellung, knapp unter einer Leseperiode (50 ms) |

Statuscodes (`fancyBTNStatusCode`):

| Code | Name | Bedeutung |
|---|---|---|
| 0 | `NOT_PRESSED` | Taster losgelassen |
| 1 | `NEW_PRESSED` | gerade heruntergedrückt |
| 2 | `PRESSED` | gehalten |
| 3 | `NEW_RELEASED` | gerade losgelassen |
| 4 | `fancy_CLICKED` | Klick |
| 5 | `fancy_DOUBLE_CLICK` | Doppelklick (innerhalb 400 ms) |
| 6 | `fancy_LONG_PRESS` | ≥ 1000 ms gehalten |

Die Werte aller fünf Taster stehen in `fancyBTNstates[5]`.

## Start-Logik: `giveStart()`

```
RCJ_present  →  Start = RCJ && !RCJ_Disable     (RCJ-Jury-Start, abschaltbar)
sonst       →  Start = startSwitch              (physischer Schalter, low aktiv)
```

Ist der RCJ-Stecker erkannt (`RCJ_present`), zählt nur die Jury: der Start kommt über `RCJ` (IC2, P5) und lässt sich über den Schalter RCJ-Disable (IC1, P6) ausblenden. Ohne RCJ-Stecker gilt der physische Start-Schalter.

## Kill-Schalter und Failsafe

- `updateMotors()` liest den Kill-Schalter aus dem `readExpanders()`-Cache (`giveExpander(0, 3)`) — kein zusätzlicher I2C-Zugriff im Motoren-Zyklus.
- `SW_FAILSAFE_KILL = 1`: solange `swValid == false` (ESP-Link weg oder SwitchBoard nicht lesbar), werden **alle Motoren gestoppt** (`Enable = false`, `Break = true`). Das ist der unabhängige Schutz neben dem SensorGuard.

## Auf dem ESP32 (optional)

`readSwitchboard()` kann die beiden Expander am ESP-Bus lesen (`SW_READ_PERIOD_MS`-Drossel, `gSW`-Guard, Fehlerzähler bis `SW_FAIL_LIMIT`) und verpackt das Ergebnis in ein `DataSync`-Feld:

```
SW_Bits = swByte | (btnByte << 8) | (valid << 16)
```

Der Teensy entpackt genau diese Bytes, wenn `SYS_SWITCHBOARD_ON_ESP = 1`. **Default ist aber `SYS_EN_SWITCHBOARD = 0` auf dem ESP32** und `SYS_SWITCHBOARD_ON_ESP = 0` auf dem Teensy — das SwitchBoard wird also standardmäßig direkt vom Teensy gelesen.
