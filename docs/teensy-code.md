# Teensy-Code

Repo: [koalas/2vs2_soccer/teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) (Branch `master`)

PlatformIO-Projekt für den **Teensy 4.0**.

## Repo-Struktur

```
src/                    aktuelles Programm (hier darf nur EIN Sketch liegen)
lib/                    Bibliotheken (werden automatisch mitgebaut)
test/                   Tests
docs/                   Doku-Dateien im Repo (u. a. PDS-Kanalbelegung)
tools/                  Hilfsskripte (z. B. sync_pds.py)
pcbs/                   Bezüge zu den Platinen
platformio.ini          PlatformIO-Konfiguration
extra_script.py         registriert Custom Targets (Build+BT-Upload Node1/2/beide)
```

## PlatformIO-Konfiguration (`platformio.ini`)

- Board `teensy40`, Upload über `teensy-cli`, Monitor mit 250 000 Baud
- `board_build.f_cpu = 600000000L` — 600 MHz sind die Nennfrequenz des i.MX RT1062. Übertaktbar auf 720–1008 MHz; **912 MHz** ist der höchste im Team nachgewiesene Takt (Pathfinding-Messreihe), wird aber im Spiel dauerhaft ~80 °C warm — sonst 816 MHz oder Kühlkörper. Die Chiptemperatur steht in PDS-Kanal 6 (`CPU_Temp`).
- PDS-Telemetrie: Kanäle 0–139 sind durch `systemlib::setupPDS()` fest vergeben, der Sketch bekommt Kanäle ab `PDS_AUTO_CHANNEL_BASE=140`
- Debug-UART: `UART_DBG=Serial1` (DBG-INTERCON auf Teensy 0/1, Main V2.0)
- Zwei Build-Modi: **Game** (keine Debug-Signale, laufzeitoptimiert) und **Test** (mit PDS/seriellen Ausgaben, kann Laufzeit kosten) — umgeschaltet per `-DPDS_Mode`
- Versionierung per `BUILD_DATE`/`BUILD_TIME`/`BUILD_VERSION`

## Hauptprogramm: `src/claudeTactic_Standard_NoDribbler.cpp`

Standardtaktik **ohne Dribbler** (die Dribbler-Variante ist bis auf `TACTIC_USE_DRIBBLER` identisch — Änderungen immer in beiden Dateien nachziehen). Zum Flashen in `src/` kopieren; dort darf nur ein Sketch liegen.

### Ablauf pro `loop()`-Zyklus

```cpp
sys.readSensors();   // Sensoren + Regler + Motoren + Debug (aus systemlib)
worldUpdate();       // Weltmodell füllen (Position, Ball, Linien, ...)
kickerUpdate();      // Kicker-/Dribbler-Nachladen
debugPrint();        // optional: Statuszeile alle 200 ms (TACTIC_DEBUG=1)

// 1. STOP   kein Start (RCJ-Modul/Startschalter) -> alles anhalten
// 2. LINIE  Liniensensor sieht Weiss -> alles überstimmen, von der Linie weg
// 3. TOR    hasBall -> Richtung Tor, ausrichten, schiessen
// 4. BALL   Ball gesehen -> anfahren (A* bzw. Umkreisen)
// 5. SUCHE  kein Ball -> Warteposition (HOME_X/HOME_Y)
```

### Ballanfahrt (`goForBall`)

- **Ball weit weg** (und Position + Ballposition gültig): A*-Pathfinding (`pathTo` → `moveToPointAvoid` in `systemlib`) zu einem Punkt **hinter** dem Ball, der dabei als Hindernis gesetzt ist.
- **Ball nah** (Hysterese: rein bei 38 cm, raus bei 50 cm): Umkreisen und Aufnehmen direkt nach dem IR-Winkel — funktioniert auch ganz ohne Position.
- Die Umkreisungsseite wird festgehalten, wenn der Roboter *vor* dem Ball steht; gefahren wird dann auf der Seite der Feldmitte, damit ein angestoßener Ball nach außen rollt.
- Ohne Dribbler wird schon beim Aufnehmen Richtung Tor geschaut (`pref`), weil geschoben nur geradeaus werden kann.

### Toranfahrt (`attack`)

- Mit Ball zum Tor fahren, Dribbler an, `aimHeading` begrenzt die Verdrehung zum Tor (`AIM_MAX_DEG`).
- Geschossen wird, wenn `shotOnGoal()` einen Treffer zwischen den Pfosten (mit `KICK_GOAL_MARGIN_CM` Abstand) berechnet, der Heading stimmt und der Ball näher als `KICK_RANGE_CM` an der Torlinie ist.
- Ohne Position: blind geradeaus Richtung Gegnertor, nach `BLIND_KICK_MS` schießen.
- Blockiert der Ball länger als `ATTACK_TIMEOUT_MS`, wird trotzdem geschossen, sobald die Schussrichtung grob aufs Tor zeigt.

### Linienbehandlung

- **Weiche Grenze** (`fieldGuard`): Zielpunkte werden ins erlaubte Feld gezogen, direkte Fahrten zur Linie werden abgebremst. Die Robotermitte bleibt innerhalb der Linie (`SOFT_MARGIN`) und außerhalb beider Strafräume (80 × 25 cm) — „out of bounds“ kostet sonst 1 Minute.
- **Harte Grenze** (`lineGuard`): sieht ein Liniensensor Weiß (48 Sensoren im 7,5°-Raster), wird *alles* überstimmt und mit `LINE_ESCAPE_SPEED` von der Linie wegefahren, `LINE_CLEAR_MS` lang nachhallend. Ein Sensor, der länger als `LINE_STUCK_MS` dauernd Weiß meldet, wird ignoriert.

### Einstellungen

Alle Stellschrauben liegen im Namespace `cfg` am Dateianfang, gruppiert nach Feld (182 × 243 cm, Tore 60 cm, Strafräume), Liniensensoren, IR-Ring (`IR_ANGLE_SIGN`, `IR_DIST_TO_CM`, …), Kicker/Dribbler (`KICK_PULSE_MS`, `KICK_COOLDOWN_MS`, …), Fahren (Geschwindigkeiten, Hysteresen) und Warteposition. Der Kommentarblock im Dateikopf listet die Prüfpunkte vor dem ersten Spiel (Vorzeichen von IR-Winkel/Liniensensoren, `KICK_PULSE_MS`, …).

### Winkelkonvention

Grad, **0 = Richtung gegnerisches Tor (+Y)**, positiv = gegen den Uhrzeigersinn (links) — die Konvention von `systemlib::moveToPoint()`.

## `systemlib` (Hauptbibliothek)

Die Taktik arbeitet ausschließlich gegen `systemlib` — sie legt alle Sensor-/Aktor-Instanzen an, initialisiert und liest sie zyklisch. Die ausführliche Doku liegt im Repo:

- [lib/systemlib/systemlib.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/systemlib.md) — Instanzen (I2C-Busse, Expander, ADCs), Heading-Regler (ADRC/PID), `readSensors()`-Ablauf, MotorData, API-Übersicht, bekannte Baustellen
- [lib/systemlib/Bewegungsfunktionen.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/Bewegungsfunktionen.md) — Fahr-/Bewegungs-API
- [lib/README](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/README) — Konventionen: Sublibs haben genau zwei Dateien, `give`/`set`-Funktionen; Parameter in `lib/include/`

Kurzüberblick der an `systemlib` hängenden Bibliotheken (aus dem Repo-Baum):

| Bibliothek | Zweck |
|---|---|
| `IR` | IR-Ballsensorik (IR-Ring) |
| `ADC108S102` | 8-Kanal-ADC (Motorströme, 6x Linien-ADCs) |
| `LineDetector` | Linien-/Feldrand-Erkennung |
| `SRF08` | Ultraschall-Entfernungsmesser |
| `INA219` | Spannungs-/Strommessung (Haupt-/Motorstromkreis) |
| `TCA9534DW` | GPIO-Expander (Motoren, Power-Freigaben, SwitchBoard) |
| `Regler` | PID/ADRC-Heading-Regler |
| `Cam` | Kamera-Anbindung |
| `PMW3389` | Optische Flow-Maus |
| `PDS` | Telemetrie/Fernsteuerung über UART (Kopie aus Repo `Robotic_PDS`, Sync mit `tools/sync_pds.py`, Kanalbelegung in `docs/PDS_Belegung.md`) |
| `ConfigMenu` | Einstellungen/Config-Menü |
| `fancyBTN` | Taster-Handling |
| `SensorGuard` | Zeitbudgets je Sensor, Abschaltung bei Zyklusüberschreitung |
| `comProtokoll` | `DataSync`-Schnittstelle zum ESP32 (siehe [Architektur](architektur.md)) |
| `pathfinding` | A*-Pfadsuche, von der Taktik benutzt (`BallPath` = Pfadlänge zum Ball) |
| `Utils` | Hilfsfunktionen |
| `systemlib` | s. o. |

## Bauen und Flashen

```bash
pio run              # bauen
pio run -t upload    # flashen
pio device monitor   # serielle Ausgabe
```

Im PlatformIO-Sidebar erscheinen zusätzlich Custom Targets für Build + BT-Upload auf Node1/Node2/beide (via `extra_script.py`). CI läuft als GitLab-Pipeline (`.gitlab-ci.yml`).
