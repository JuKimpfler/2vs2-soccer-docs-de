# Teensy-Code

Repo: koalas/2vs2_soccer/teensy_code (Branch `master`)

PlatformIO-Projekt für den **Teensy 4.0**. Dieses Kapitel deckt Projektstruktur, Build-System, CI und die `systemlib` ab. Die Taktik selbst ist im eigenen Kapitel [Teensy-Taktik im Detail](teensy-taktik.md) beschrieben.

## Repo-Struktur

```
src/                    aktuelles Programm (hier darf nur EIN Sketch liegen —
                        zwei gleichzeitig geben einen Linkerfehler, setup mehrfach definiert)
lib/                    Bibliotheken (alles unter lib/ baut PlatformIO automatisch mit)
test/                   Tests
docs/                   Doku-Dateien im Repo (u. a. PDS-Kanalbelegung)
tools/                  Hilfsskripte (z. B. sync_pds.py)
pcbs/                   Bezüge zu den Platinen
platformio.ini          PlatformIO-Konfiguration
extra_script.py         registriert Custom Targets (Build+BT-Upload Node1/2/beide)
.gitlab-ci.yml          CI: Firmware-Build + cppcheck
```

## PlatformIO-Konfiguration (`platformio.ini`)

| Einstellung | Wert | Bedeutung |
|---|---|---|
| Board | `teensy40` | Teensy 4.0 |
| Upload | `teensy-cli` | Flashen über die Teensy-CLI |
| Monitor | 250 000 Baud | serielle Ausgabe |
| `board_build.f_cpu` | `600000000L` | CPU-Takt, siehe unten |
| `lib_deps` | Adafruit SSD1306, Adafruit GFX | Display-Anbindung |

### CPU-Takt

600 MHz ist die Nennfrequenz des i.MX RT1062; alles darüber ist Übertakten. Der Teensy-Core hebt dafür die Kernspannung an (816 MHz = 1,425 V, 912 MHz = 1,525 V, 1008 MHz = 1,575 V; NXP empfiehlt max. 1,3 V). Wählbar: 600 / 720 / 816 / 912 / 960 / 1008 MHz.

- **912 MHz** ist der höchste Takt mit Nachweis im Team (Pathfinding-Messreihe) — stößt `CPU_Temp` im Spiel aber dauerhaft an ~80 °C.
- Sonst: 816 MHz nehmen oder Kühlkörper aufkleben; 960/1008 MHz nur mit Kühlkörper.
- Bei 85/90 °C löst der Core Alarm aus bzw. hält an.
- Die Chiptemperatur steht in **PDS-Kanal 6 (`CPU_Temp`)**.

### Build-Flags (Auswahl)

| Flag | Bedeutung |
|---|---|
| `BUILD_DATE`/`BUILD_TIME`/`BUILD_VERSION` | Versionierungsvariablen |
| `-O2` | Optimierungsstufe 2 |
| `-Wall` | Warnungen einschalten |
| `ACTIVE_CHANNELS=200` | PDS-Kanäle mit Namen/Bindung (≤ `MAX_FLOATS=200`) |
| `PDS_AUTO_CHANNEL_BASE=168` | Kanäle 0–138 sind Systemwerte, 140–155 Radarwerte, 156–167 Motor-Diagnose; der Sketch bekommt ab 168 automatisch Kanäle. Ohne das Flag würde der Sketch feste Kanäle überschreiben; ein zu kleiner Wert bricht den Build ab (`static_assert` in `setupPDS()`) |
| `UART_DBG=Serial1` | Debug-UART: Main V2.0 führt den DBG-INTERCON auf Teensy 0/1 = Serial1. Muss im Ini stehen, weil `params_PDS.h` `enum.h` nicht sieht |
| `PDS_MAX_UNITS=64` | `setupPDS()` vergibt allein 30 Einheiten; 64 Einträge kosten 576 Byte RAM, ohne Reserve verwirft `PDS.setUnit()` die Einheit nur |
| `PDS_Mode` | **D_Mode_Game** (Build ohne Debug-Signale, laufzeitoptimiert) oder **D_Mode_Test** (mit PDS/seriellen Ausgaben, kann verzögerte Laufzeit haben) |

### PDS-Telemetrie

- Die PDS-Bibliothek (Telemetrie/Fernsteuerung) liegt in `lib/PDS` und ist eine Kopie aus dem Repo `Robotic_PDS`; aktualisiert wird sie mit `python tools/sync_pds.py`.
- Kanalbelegung: `docs/PDS_Belegung.md` im Repo; Kanalplan: `lib/PDS/pds_channels.h`.
- Kanäle 156–159 zeigen die rohen ESCON-Drehzahl-Ausgänge (AO2) in mV, 160–163 die Strom-Ausgänge (AO1) in mV und 164–167 die Ist-Richtung der vier Fahrmotoren. Eigene Sketch-Kanäle beginnen ab 168.
- Die Rückmeldung gilt als plausibel, wenn AO2 zwischen 100 und 3200 mV liegt. Außerhalb dieses Bereichs setzt `updateMotors()` die Ist-Drehzahl auf 0, statt einen Anschlag als volle Rückwärtsdrehzahl in PDS und Odometrie zu übernehmen; unplausible AO1-Werte setzen den Strom auf 0. Die Rohspannungen bleiben zur Diagnose sichtbar.
- Optional abschaltbare Feinstellungen (auskommentiert im Ini): Deskriptor-Wiederholung, Event-Queue, Firmware-Version für die GUI, GUI-Einstellungen, Blockierfreiheit (`PDS_UPDATE_BUDGET_US`, `PDS_UPDATE_PANIC_US`, RX-Byte-Budget).

### Test-Sketch (`src/test.cpp`)

Der Grundtest schaltet die Motoren nur frei, wenn **START** aktiv ist. **SW2**
ist unabhängig davon das Motor-Enable: Ist der Schalter aus, hält der
System-Kill in `systemlib::updateMotors()` die Motoren an. Bei freigegebenen
Motoren wählen SW1, SW3, SW4 und SW5 den Modus in dieser Priorität:

| Schalter | Funktion |
|---|---|
| SW1 | Heading-PID auf 0° halten |
| SW3 | Geradeausfahrt mit Heading-PID, 40 % |
| SW4 | Feldmitte (91, 121 cm) mit PID anfahren |
| SW5 | Einzelmotor-Test mit den SwitchBoard-Tastern |

Im Motor-Test treiben die gehaltenen Taster BTN1/BTN2/BTN3/BTN5 einzeln HR/HL/VL/VR
mit 30 % an; BTN4 hat keine Funktion. Die Taster sind aktiv-LOW (gedrückt = 0).
Der PID-Test nutzt `setupHeadingController(false)` und die GUI-Werte `PID_P`
und `PID_D` (Standard `0.6` bzw. `0.0`). Der D-Anteil wird mit
`HEADING_PID_D_SIGN=-1` an die gemessene Drehrichtung angepasst. Ein GUI-Wert `PID_P=0` wird ignoriert und
einmalig gemeldet, damit der Regler nicht zum D-only-Regler wird. PDS-Plots
zeigen Sollwinkel, Winkelfehler, Reglerausgang, Rad-Omega, GUI-Rohwerte und
aktive PID-Werte.

``` mermaid
--8<-- "diagramme/testsketch-ablauf.mmd"
```
[:material-download: `testsketch-ablauf.mmd` herunterladen](diagramme/testsketch-ablauf.mmd){: download }

## `systemlib` — die Hauptbibliothek

`systemlib` ist die **einzige Bibliothek, die das Hauptprogramm einbinden muss**. Sie legt alle Sensor- und Aktor-Instanzen an, initialisiert sie, liest sie zyklisch aus und stellt die Werte über `give*()`/`set*()`-Funktionen bereit. Die Taktik arbeitet ausschließlich gegen diese Schnittstelle, nicht gegen die Treiber.

Die ausführliche Doku liegt im Repo selbst:

- `lib/systemlib/systemlib.h` — öffentliche `systemlib`-Schnittstelle
- [lib/Move/Bewegungsfunktionen.md](libs/bewegungsfunktionen.md) — komplette Fahr-API der Bewegungs-Library
- [lib/README](bibliotheken.md#konventionen) — Konventionen

### Grundgerüst im Sketch

```cpp
#include <systemlib.h>

systemlib sys;

void setup() {
    sys.initialize();
}

void loop() {
    sys.readSensors();          // Sensoren + Regler + Motoren + Debug

    sys.setHeading(0.0f);       // Sollrichtung [rad]
    float u = sys.giveHeadingController();

    MotorData m = sys.giveMotorData(MotorVL_ID);
    m.Speed  = 50;              // 0..100 %
    m.Dir    = true;
    m.Enable = true;
    sys.setMotorData(m);
}
```

### `readSensors()` — Ablauf pro Zyklus

1. Zykluszeit erfassen (`cycleTime`, `cycleTime_us`); `guards.endCycle()` — bei > `CYCLE_WARN_US` (10000 µs) schaltet der SensorGuard den Verursacher ab
2. `delay(debugTimeout)` — blockierende Pause, **im Init auf 0 gesetzt** (`setDebugTimeout(0)`); nur für Tests interessant
3. `Cam1.Update(BNO_OrbitDir)` / `Cam2.Update(...)` (< 1 µs) — Tor-Bearing der OpenMV-Kameras
4. `readIR()` (≈ 260 µs) — IR-Ring lesen, Ballwinkel ins Feld-KS drehen, Distanz per LUT umrechnen
5. `updateArray()` (< 1 µs), `updateLine()` (≈ 250 µs) — Linien-ADCs → LineDetector
6. `readExpanders()` (≈ 200 µs) — Schalter/Taster/Start/RCJ, I2C-Zugriff im 50-ms-Takt
7. `datasync.update()` (2–4 µs) — **Position/Heading vom ESP32 übernehmen**, `Motor_Speed*` = gemessene Drehzahlen
8. `updateBallPath()` (A*-Pfadlänge zum Ball, Berechnung an `Move` delegiert), Ballposition/`hasBall`, `updateTeamBall()` (eigener Ball, sonst Partner)
9. Akku-/Leistungswerte (Spielmodus 10 Hz); im Test-Modus zusätzlich die PDS-Telemetrie
10. `updateHeadingController()` → `updateMotors()` (70–160 µs) → `kickUpdate(100)` — pflegt den 100-ms-Kicker-Impuls und setzt das Ausgangspin zuverlässig zurück
11. `BNO_Calib`-Flag nach 200 ms zurücksetzen

Alle Sensoren und ihre Anbindung im Detail: [Sensor-Libraries](sensoren/index.md).

### Hardware-Schalter (`SYS_EN_*` in `params.h`)

Jede Platine/jeder Sensor lässt sich per Flag abschalten (`1` = an, Default). Abgeschaltet wird weder eingerichtet noch gelesen, die Werte bleiben 0. Überschreibbar per `build_flags`, z. B. `-DSYS_EN_RADAR=0`:

| Flag | Betrifft | Abgeschaltet |
|---|---|---|
| `SYS_EN_BNO` | BNO055 | Heading bleibt 0 |
| `SYS_EN_RADAR` | 4x XM125 | spart mehrere Sekunden Start; Position nur aus Odometrie |
| `SYS_EN_LINE` | 6x Linien-ADC | keine Linie erkannt, `giveADC()` = 0 |
| `SYS_EN_POWER` | INA219 Akku/Motor | Spannungen/Strome = 0 |
| `SYS_EN_SWITCHBOARD` | SW_EXP, Button_EXP | Schalter/Taster/Start/RCJ = false |
| `SYS_EN_MOTORS` | Motor12/34_EXP, ADC_Motor | `updateMotors()` tut nichts, PWM bleibt 0 |

### Heading-Regler (ADRC/PID)

`setupHeadingController(bool useADRC = true)` wählt den Reglertyp. Standardmäßig wird ADRC verwendet; mit `setupHeadingController(false)` lässt sich weiterhin PID auswählen. Für beide Typen werden Instant- und Slow-Drehprofile angelegt und parallel berechnet:

- **ADRC (Default):** Instant-Profil mit Ordnung `SECOND`, `wc = 15`, `wo = 80` (≈ 5× `wc`), `b0 = 8` und `outputRateLimit = 6`; Slow-Profil mit `wc = 6`, `wo = 30` und `outputRateLimit = 3`.
- **PID:** Instant-Profil mit `Kp/Ki/Kd = 0.6/0/0` (am Roboter abgestimmt, GUI-Standard), Slow-Profil mit `Kp = 0.08` und `outputRateLimit = 3`; der D-Anteil ist gefiltert, sein Vorzeichen ist per `HEADING_PID_D_SIGN` (Default `-1`) einstellbar und wird mit `sampleHoldDerivative` nur bei einem neuen Heading-Wert vom ESP neu berechnet.

`moveDir()`, beide `moveToPoint()`-Varianten und `movePath()` akzeptieren optional `Slow = true`, um das langsamere Drehprofil zu verwenden; ohne den Parameter gilt weiterhin Instant. Ein `ArrayPoint` kann das Profil ebenfalls über sein `Slow`-Feld wählen. `HEADING_SLOW_WC`, `HEADING_SLOW_WO`, `HEADING_SLOW_KP` und `HEADING_SLOW_RATE` überschreiben die Slow-Parameter per Build-Flag. Die Slow-Werte sind laut Quellcode Startwerte und auf dem Roboter noch nicht erprobt.

Der Regler rechnet intern im Bogenmaß; `setHeading()` erwartet den Sollwert deshalb in Radiant.

### Position — kommt vom ESP32

Der Teensy rechnet die Position **nicht** selbst: Nach `datasync.update()` übernimmt `readSensors()` sie aus der `DataSync` — der ESP32 fusioniert dort Odometrie + Radar (1D-Kalman je Achse). Details: [ESP32-Code](esp32-code.md#positionsbestimmung-systemlib-auf-dem-esp32) und [Sensor-Libraries](sensoren/fusion.md).

```cpp
PositionData p = sys.givePosition();   // X, Y [cm], Certainty 0..1, AtGoal, XValid/YValid
if (p.Certainty > 0.5f) { /* Position ist belastbar */ }
```

**BNO_Valid:** Fehlt das BNO-Bit (`SB_ESP_BNO`) in der `Sensor_Mask` der DataSync, gibt der Heading-Regler 0 aus — die Motoren bleiben an, die Translation läuft weiter. Nach Rückkehr des BNO setzt `resetHeadingController()` den Regler zurück.

### Bewegungsfunktionen — die Fahr-API

Die Bewegungslogik liegt in der Library `lib/Move` (Klasse `Move`); `systemlib` besitzt die Instanz und stellt sie über Wrapper bereit. Beim Initialisieren verbindet `systemlib` die Hardwarezugriffe für Position, Heading, Reglerausgang und Radbefehle über `MoveHooks`. So kann `Move` Bewegungen, Punkt-Arrays und A*-Pfadplanung implementieren, ohne direkt auf Sensoren oder Motor-Treiber zuzugreifen. Details inkl. aller Parameter: [Bewegungsfunktionen.md](libs/bewegungsfunktionen.md).

``` mermaid
--8<-- "diagramme/bewegungsablauf.mmd"
```
[:material-download: `bewegungsablauf.mmd` herunterladen](diagramme/bewegungsablauf.mmd){: download }

```
movePath()              Pfadplanung: A* um Ball und Partner herum
        │  erzeugt Wegpunkte
        ▼
Punkt-Array             setPointArray / startArray / updateArray ...
        │  fährt Punkt für Punkt, schaltet weiter
        ▼
moveToPoint()           ein Ziel, Speed-Pattern, Zielkreis, Winkel
        │
        ▼
setOmniWheelDir()       Richtung + Speed + Drehung → 4 Motoren
```

- **`moveToPoint(X, Y, SpeedPattern, MaxSpeed, MinSpeed, Andrehwinkel, Slow = false)`** — fährt zum Punkt und dreht dabei auf den Andrehwinkel. `Slow = true` verwendet das Slow- statt des Instant-Drehprofils. Der Speed folgt einem von **19 Speed-Patterns** (`SPattern_Linear`, `SPattern_Trapezoid`, `SPattern_LateBrake`, …); der Zielkreis (`MOVE_ARRIVE_CM`, 4 cm) gilt als angekommen, darunter gilt eine Hysterese von 3 cm, der Anlauf ist auf 600 %/s begrenzt. Jeden Zyklus aufrufen.
- **Punkt-Array (Routen)** — Liste von `ArrayPoint`s (eigenes Ziel, eigener Winkel, eigenes Pattern, `HoldMs`, optional Durchfahrpunkt `PassCm` und `Slow` für das Drehprofil). Zustände: `Idle → Running → Finished` (sowie `Paused`); Weiterschalten bei Zielkreis + Winkeltoleranz (5°) + Wartezeit.
- **`movePath(X, Y, Pattern, Max, Min, Winkel, Slow = false)`** — A* plant auf einem Raster von **90 × 120 Zellen (≈ 2 cm je Zelle)** um Ball und Partner; der Zellpfad wird zu freien Geraden vereinfacht, Zwischenpunkte werden durchfahren, nur das letzte Teilstück fährt das Pattern mit Zielkreis. `Slow = true` wählt das Slow-Drehprofil. Ein vollständig umschlossenes Ziel wird im Umkreis von `PF_SNAP_RADIUS` (Standard: 6 Zellen) auf eine freie Zelle verschoben. Scheitert die Planung, wird ohne Ball, dann ohne Hindernisse und schließlich je `PF_FALLBACK_DIRECT` geradeaus gefahren oder gestanden.
- **Zeitscheiben-Suche:** A* rechnet standardmäßig höchstens `PF_SLICE_US` (150 µs) je Zyklus und setzt die Suche in Folgezyklen fort; eine bestehende Route wird dabei weitergefahren. Neuplanung bei geändertem Ziel/Pattern/Tempo, Hindernisbewegung > 8 cm (frühestens nach 50 ms) oder alle 300 ms während der Fahrt; nach einer gescheiterten Suche erst nach 1.000 ms.
- `resetMoveProfile()` / `resetArray()` / `resetPathPlan()` setzen Fahrprofil, Punkt-Array bzw. alles zurück — **bei jedem Moduswechsel `resetPathPlan()` aufrufen**.
- Wichtig: `systemlib::readSensors()` ruft `updateArray()` auf. Läuft das Punkt-Array des Pathfinders, überschreibt es jeden direkten Motorbefehl.

## Bibliotheken in `lib/`

Ein Überblick über alle genutzten Bibliotheken (Teensy **und** ESP32) steht unter [Bibliotheken](bibliotheken.md). Die in `lib/` liegenden Bibliotheken:

| Bibliothek | Zweck |
|---|---|
| `systemlib` | Hauptbibliothek (s. o.) |
| `IR` | IR-Ballsensorik (IR-Ring, 16 Sensoren, Kalibrierung mit Offset/Gain) |
| `ADC108S102` | 8-Kanal-ADC: `ADC_Motor` (CS 30) + `ADC_Line1…6` (CS über 74HC138 an 31/32/33) |
| `LineDetector` | Linien-/Feldrand-Erkennung |
| `INA219` | Haupt- (0x40) und Motorstromkreis (0x41) an `Wire1`, 15 A Shunt |
| `TCA9534DW` | GPIO-Expander: `SW_EXP`/`Button_EXP` (SwitchBoard IC1/IC2, 0x26/0x27), `Motor12_EXP`/`Motor34_EXP`/`Power_EXP` (Main IC9/IC7/IC8) |
| `Regler` | PID-/ADRC-Heading-Regler (Tuning-Anleitungen im Repo) |
| `Cam` | Kamera-Anbindung |
| `PDS` | Telemetrie/Fernsteuerung (Kopie aus `Robotic_PDS`, Sync mit `tools/sync_pds.py`) |
| `ConfigMenu` | Einstellungen/Config-Menü |
| `fancyBTN` | `BTN1…BTN5`, Parameter (50, 6, 8, true) → 100 ms Doppelklick, 3 s Long-Press, 8 ms Entprellung |
| `SensorGuard` | Zeitbudgets je Sensor; `endCycle()` schaltet den Verursacher bei Zyklusüberschreitung ab |
| `comProtokoll` | `DataSync`-Schnittstelle zum ESP32 (siehe [Architektur](architektur.md)) |
| `Move` | Bewegungs-Library für OmniDrive, Fahrprofile, Punkt-Arrays und A*-Pfadplanung |
| `pathfinding` | A*-Bibliothek, wird von `movePath()` benutzt |
| `Utils` | Hilfsfunktionen |

## CI (`.gitlab-ci.yml`)

- **`build:teensy40`:** `pio run -e teensy40` bei jedem Push; die fertige `firmware.hex`/`firmware.elf` wird als Artefakt (4 Wochen) angehängt — Flashen ohne lokalen Build. Die Toolchain wird unter `$CI_PROJECT_DIR/.platformio` gecacht (~200 MB je Pipeline gespart); der Build-Ordner `.pio` wird bewusst **nicht** gecacht, damit jede Pipeline sauber von Null baut.
- **`check:cppcheck`:** `pio check --fail-on-defect high` mit `allow_failure: true` — die statische Analyse blockiert nicht, bis die vorhandenen Findings abgearbeitet sind.

## Bauen und Flashen

```bash
pio run              # bauen
pio run -t upload    # flashen
pio device monitor   # serielle Ausgabe
```

Im PlatformIO-Sidebar erscheinen zusätzlich Custom Targets für Build + BT-Upload auf Node1/Node2/beide (via `extra_script.py`).

## Bekannte Baustellen (aus `systemlib.md`)

- `delay(debugTimeout)` ist im Init auf 0 gesetzt (`setDebugTimeout(0)`) — im Spielbetrieb blockiert nichts; für Tests per `setDebugTimeout()` einstellbar.
- IR-Rohdaten-Ausgabe per `#if false` deaktiviert; die Distanz-Umrechnung existiert (`xAusY`/LUT), siehe [Sensor-Libraries](sensoren/ir-ring.md).
- Regler werden mit `new` angelegt und nie freigegeben.
- `MotorData::Break`, `Dir_real`, `Speed_diff`, `is_running` werden nirgends ausgewertet; der Dribbler wird in `updateMotors()` nicht angesteuert.
- `src/Test-Controller.cpp` ist in diesem Zustand nicht übersetzbar (ruft nicht existierende Funktionen auf).
