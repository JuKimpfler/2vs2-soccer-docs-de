# Radar (XM125)

Vier Acconeer XM125 Ultraschall-Radar-Module messen die **Distanz zu den vier Banden** — vorne, rechts, hinten, links. Daraus berechnet der ESP32 die Position auf dem Feld (siehe [Positionsfusion](fusion.md)). Der ESP32 ist hier Master von vier Sensoren am eigenen I2C-Bus `Wire`.

- Board: ESP32-S3 · Bus: I2C `Wire` · vier Instanzen `XM125Distance` im `RadarArray`
- Treiber: lib/RadarArray und lib/XM125 im esp32_code-Repo

## Verwendung im Hauptprogramm

- **Aufruf:** Die Radar-Daten werden in `readSensors()` gezogen (je Sensor ein Guard, Budget 3000 µs) — `update()` selbst wird nie gerufen.
- **Fusion:** `DistRaw` der vier Sensoren ist die Mess-Eingabe von `calculatePosition()` (siehe [Positionsfusion](fusion.md)).
- **Taktik:** `Dist` liefert die Bandenabstände (Torkorrektur `goalOffset`, `AtGoal`); die fertige Position geht per `DataSync` an den Teensy.

## Adressen und Zuordnung

Die Zuordnung steckt in `RadarPos` aus `enum.h` — **nicht** in aufsteigender Adressreihenfolge:

| Position | Enum-Wert | I2C-Adresse |
|---|---|---|
| vorne (`RadarVo`) | 0 | 0x55 |
| rechts (`RadarRe`) | 1 | 0x57 |
| hinten (`RadarHi`) | 2 | 0x52 |
| links (`RadarLi`) | 3 | 0x54 |

Zugriff im Code: `Radar[RadarVo].Dist` usw.

## Lebenzyklus: `begin`, `update`, `calib`

| Schritt | Verhalten |
|---|---|
| `begin()` | **Blockiert etwa 2 s pro Sensor** — Konfiguration + Start der Messequenz beim Chip. Deshalb bewusst nur beim Booten aufrufen. |
| `calib()` | **Blockiert etwa 1 s pro Sensor** — Vorbereitung der Messkette. Nur im Kalibrier-Sketch. |
| `update()` | Wird **nie** aufgerufen. Alle vier Sensoren messen **gleichzeitig** und liefern kontinuierlich Werte; `update()` wäre der synchrone Pfad, den das Design bewusst meidet. |

Die Entkopplung läuft über den XM125-Treiber unten: Jede I2C-Transaktion ist nur ein kleiner Schritt, verteilt über die Zyklen.

## Datenmodell: `RadarData`

| Feld | Bedeutung |
|---|---|
| `Dist` | **alpha-beta-gefilterte** Distanz in Counts — die für Taktik/Fusion relevante Zahl |
| `DistRaw` | **ungefilterte** Distanz — die Fusion benutzt sie für das 1D-Kalman-Modell (siehe [Positionsfusion](fusion.md)) |
| `Strenght` | Signalstärke des Peaks |
| `Peaks` | Anzahl gefundener Peaks (`RADAR_PEAKS_TO_FETCH` = 1) |
| `isCon` | Sensor erreichbar |
| `Time` | Zeitstempel der letzten Messung |

## Ausfallschutz

- Pro Sensor ein **eigener Guard** (`SB_ESP_RADAR0`…`SB_ESP_RADAR3`, Budget je 3000 µs) — ein hängender Sensor legt die anderen drei nicht lahm.
- `RADAR_MAX_CONSEC_FAILURES` = **5** Fehlversuche in Folge → der Sensor wird als tot markiert (`markDead`).
- Bei einem Messfehler oder beim Markieren als tot werden `Dist`, `DistRaw`, `Peaks` und `Strenght` auf 0 gesetzt; so erscheinen keine eingefrorenen Messwerte mehr als aktuelle Daten.
- Nach `RADAR_REINIT_INTERVAL_MS` = **500 ms** wird ein toter Sensor erneut angefragt. Vor dem blockierenden Setup prüft ein kurzer I²C-Adress-Ping, ob der Sensor antwortet; ein fehlender Sensor wird damit nicht für die komplette Wake-up-Wartezeit versucht. Der SensorGuard (siehe [SensorGuard](sensorguard.md)) verdoppelt sein Retry-Intervall bis 30 s.

Beim Start wartet `RadarArray::begin()` einmalig bis zu **1,5 s gemeinsam** auf die vier Sensoradressen, statt für jeden fehlenden Sensor einzeln zu warten. Das eigentliche Setup antwortender Sensoren kann weiterhin blockieren; während der XM125-Wartephasen bedient ein Idle-Hook den SerialSync-Link zum Teensy. Status und Messwerte werden dem Teensy über die DataSync gemeldet und dort in der PDS-Diagnosebox dargestellt.

## API-Überblick (`RadarArray`)

| Funktion | Zweck |
|---|---|
| `giveCon(i)` | Sensor `i` erreichbar |
| `giveAge(i)` | Alter der letzten Messung |
| `giveCount(i)` | Zähler empfangener Messungen |
| `giveSensor(i)` | Zeiger auf die `RadarData` des Sensors |

---

## XM125-Treiber (`lib/XM125`)

Der eigentliche Treiber `XM125Distance` ist eine **3-Kommando-Maschine** auf Acconeer-Register-Ebene:

1. `startMeasurement` — **1 Write**, startet die Distanzmessung (Kommando 2 `MEASURE_DISTANCE` ab Register 0x0100).
2. `isMeasuring` — **max. 1 Read**, fragt ab, ob der Chip fertig ist.
3. `getLastResult` — liest das Ergebnis aus dem Cache (Register 0x0010/0x0011, Peak-Info 0x001B).

### Zustandsmaschine

`IDLE` → `RUNNING` → `SETTLING` → `READY` / `FAILED`. Zwei Wartezeiten strukturieren die Settle-Phasen:

| Konstante | Wert |
|---|---|
| `XM125D_BUSY_SETTLE_US` | 2000 |
| `XM125D_PEAK_SETTLE_US` | 5000 |

Die Konfiguration des Chips liegt in den Registern 0x0040–0x004C; es können **maximal 10 Peaks** abgeholt werden, konfiguriert per `setMaxPeaksToFetch` (im Roboter: 1, `RADAR_PEAKS_TO_FETCH`).

### Registerüberblick

| Register | Bedeutung |
|---|---|
| 0x0010 / 0x0011 | Messergebnis (Distanz, Status) |
| 0x001B | Peak-Informationen |
| 0x0040–0x004C | Messkonfiguration |
| 0x0100+ | Kommandos: 1 = `APPLY_CONFIG_AND_CALIBRATE`, 2 = `MEASURE_DISTANCE` |

!!! danger "Counts, nicht Millimeter"
    Die **Peak-Distanz aus dem Register ist ein Byte-Wert (0–255 Counts), NICHT Millimeter**. Der Umrechnungsfaktor ist im Datenblatt nicht dokumentiert — die Einheit muss durch eine **Kalibriermessung** mit bekannter Distanz bestimmt werden. `getPeakDistanceReg()` liefert den 32-bit-Wert ungekürzt (dazu `XM125_WallCalibration.cpp`).

### Kalibrier-Werkzeuge

| Sketch | Zweck |
|---|---|
| `XM125_WallCalibration` | Distanz zu einer Wand mit bekanntem Abstand messen, Counts→mm bestimmen |
| `XM125_Calib_Sensitivity` / `_Alignment` / `_Module` / `_Crosstalk` | Einzelne Konfigurationsgrößen der Module justieren |
| `hardCalibration()` | Blockierend 1–3 s, legt intern die Referenz beim Chip ab — nur im Setup |

### Aktuelle Tuning-Parameter

| Parameter | Wert | Bedeutung |
|---|---|---|
| `START` | 150 mm | Messfenster Anfang |
| `END` | 2700 mm | Messfenster Ende |
| `SIGNAL_QUALITY` | 30000 | Acconeer-Qualitätsmaß |
| `THRESHOLD_SENSITIVITY` | 0 | Empfindlichkeit des Peaks |
| `MEASURE_TIMEOUT` | 3000 ms | Abbruch nach |
| Profil | 5 | Acconeer-Messprofil |

## Stolperfallen

- **`Dist` ist gefiltert, `DistRaw` nicht.** Die Fusion arbeitet mit `DistRaw` (alpha-beta und Kalman würden doppelt glätten); die Taktik liest `Dist`.
- **Counts statt mm** siehe Danger-Box oben — ohne Kalibriermessung sind alle Distanzwerte relativ.
- **`begin()` blockiert ~8 s** für alle vier Sensoren — im Betrieb niemals aufrufen.

## Weiterlesen

- Aus den vier Distanzen wird eine Position: [Positionsfusion](fusion.md)
- Abschalt-Mechanik der Sensoren: [SensorGuard](sensorguard.md)
