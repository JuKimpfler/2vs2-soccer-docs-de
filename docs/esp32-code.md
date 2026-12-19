# ESP32-Code

Repo: koalas/2vs2_soccer/esp32_code (Branch `master`)

PlatformIO-Projekt für den **Seeed XIAO ESP32-S3** (ein `esp32c3`-Environment existiert ebenfalls, Default ist der S3).

## Repo-Struktur

```
src/Main.cpp             aktuelles Programm (einziger Sketch)
lib/                     Bibliotheken (werden automatisch mitgebaut)
test/                    Tests
platformio.ini           PlatformIO-Konfiguration
.gitlab-ci.yml           CI: Firmware-Build + cppcheck
```

## PlatformIO-Konfiguration (`platformio.ini`)

- Environments: `seeed_xiao_esp32s3` (Default) und `seeed_xiao_esp32c3`, Framework Arduino
- Einzige externe Abhängigkeit: `pfeerick/elapsedMillis@^1.0.6` — alles andere (Radar, IMU, Busse) liegt als Bibliothek im Repo
- `monitor_dtr = 0`, `monitor_rts = 0` (XIAO-Serial)
- Der gemeinsame I²C-Bus für BNO055, Radar und SwitchBoard läuft mit 400 kHz (`I2C_BUS_HZ`).

## Hauptprogramm: `src/Main.cpp` (87 Zeilen)

Der ESP32 ist die **Sensoreinheit** des Roboters und die **Funkstrecke** zum Partnerroboter. Der Sketch ist bewusst klein — die Arbeit liegt in `systemlib` (Radar, BNO, Position) und `esp_link`.

Globale Instanzen (aus dem Code):

```cpp
systemlib sys;
esp_link esplink;
elapsedMicros cycle_tim;
SensorGuard gLink("ESP-NOW", SG_BUDGET_LINK_US, 3, SG_RETRY_MS, SG_RETRY_MAX_MS);
```

### `setup()`

1. `sys.initialize()` — Busse, Sensoren, Expander (systemlib)
2. `sys.guards.add(gLink, SB_ESP_LINK)` — das ESP-NOW-Update unter die Zeitbudget-Überwachung des SensorGuard stellen
3. `esplink.begin()` — ESP-NOW-Brücke starten
4. `pinMode(2, OUTPUT)` (Buzzer), `pinMode(3, INPUT)` (Schalter)
5. Kurzer Buzzer-Piep: 100 ms HIGH — „Initialisierung fertig"

### `loop()` — Zyklus für Zyklus

```cpp
sys.readSensors();                       // Sensoren lesen, Position berechnen

// 1. Eigene Daten in die Funkstrecke legen:
//    Position vom ESP (Radar), Rest vom Teensy (über DataSync)
esplink.x  = ds.PositionX;   // eigene Feldposition (Radar+BNO, im ESP gerechnet)
esplink.y  = ds.PositionY;
esplink.Ball_x = ds.BallPositionX;       // Ballposition vom Teensy (IR-Ring)
esplink.hasBall = ds.hasBall;
esplink.Strategie = ds.Strategie;
esplink.Battery = ds.BatteryVoltage;
esplink.BallPath = ds.BallPath;          // A*-Pfadlänge zum Ball (Teensy)

// 2. ESP-NOW nur bedienen, wenn der SensorGuard es erlaubt
if (gLink.allow()) {
    gLink.begin();
    esplink.update();                    // Hello/Data-Takt, Empfang verarbeiten
    gLink.end();
} else if (esplink.Connected) {
    esplink.reset();                     // Verbindung verwerfen
}

// 3. Partnerdaten zurück in die DataSync -> Teensy
ds.espCon          = esplink.Connected;
ds.PositionX2      = esplink.x2;
ds.PositionY2      = esplink.y2;
ds.BallPositionX2  = esplink.Ball_x2;
ds.BallPositionY2  = esplink.Ball_y2;
ds.hasBall2        = esplink.hasBall2;
ds.Strategie2      = esplink.Strategie2;
ds.BatteryVoltage2 = esplink.Battery2;
ds.BallPath2       = esplink.BallPath2;

// 4. Zykluszeit: elapsedMicros cycle_tim -> Cycle_time -> DataSync
//    Min/Mittel/Max über ein 1-s-Fenster -> Cycle_min/avg/max -> DataSync
//    (der Teensy gibt die Werte über PDS aus)
sys.guards.endCycle((uint32_t)cycle);    // bei Zyklus > CYCLE_WARN_US:
                                         // Verursacher unter den Sensoren abschalten
```

Interessant an dieser Struktur:

- **Der ESP32 leitet Teamdaten durch.** Sein Ball-Wissen kommt vom Teensy (`ds.BallPositionX`), und er sendet es zusammen mit der eigenen Position zum Partner. Umgekehrt landen die Partnerdaten wieder in der `DataSync`, aus der der Teensy sie liest — der ESP32 ist ein Router zwischen serieller und Funkstrecke.
- **ESP-NOW ist optional.** Schaltet der SensorGuard `gLink` ab (Budget überschritten), wird eine bestehende Verbindung sofort verworfen statt mit veralteten Daten weiterzulaufen.
- **Zykluszeiten wandern mit:** die 1-s-Statistik (min/avg/max) wird an den Teensy durchgereicht und über PDS sichtbar gemacht.

## RadarArray — die wartefreie Messung

`lib/RadarArray/RadarArray.md` im Repo beschreibt die 4 XM125-Sensoren; die Bibliothek löst das zentrale Problem: ein XM125 braucht mehrere ms pro Messung — seriell abgefragt würde das den Zyklus sprengen.

- **Nicht-blockierend:** Jede Radar-Messung läuft über mehrere zyklische Schritte (Anstoßen → auf Ergebnis prüfen → auslesen), verteilt über viele Loop-Zyklen. Pro Zyklus fällt nur ~1 ms Arbeit an, keine Wartepausen.
- **Start und Wiederanlauf:** Beim Start wird bis zu 1,5 s gemeinsam auf die vier Sensoradressen gewartet. Vor einem blockierenden Setup- oder Wiederanlaufversuch wird die Adresse geprüft, damit ein fehlender Sensor den Loop nicht lange anhält. Während notwendiger Wartezeiten bedient ein Idle-Hook weiterhin den Teensy-Link.
- **Diagnose:** Serielle Ausgaben über USB/Serial sind im Spielprogramm deaktiviert, da der XIAO ESP32-S3 sonst erst mit offenem seriellen Monitor startet. Radar- und Linkstatus werden stattdessen an den Teensy übertragen und dort in der PDS-Diagnose angezeigt.
- **Datensatz:** `RadarData { Dist, DistRaw, Strenght, Peaks, isCon, Time }` —
  - `Dist` ist der **alpha-beta-gefilterte Wert in Counts**, `DistRaw` der ungefilterte (für die Positions-Fusion); Counts, nicht direkt mm
  - `Strenght` = Signalqualität des Peaks,
  - `Peaks` = Anzahl gefundener Reflexionen,
  - `isCon` = Verbindung zum Sensor steht,
  - `Time` = Zeitstempel der Messung (Basis für den Alters-/Certainty-Abfall).
- **Sensorreihenfolge:** `RadarVo = 0` (0x55), `RadarRe = 1` (0x57), `RadarHi = 2` (0x52), `RadarLi = 3` (0x54) — vorne/rechts/hinten/links.
- Ein ausführliches Unterkapitel zum XM125-Treiber und zur Radar-Anbindung: [Sensor-Libraries](sensoren/radar.md).

## Positionsbestimmung (systemlib auf dem ESP32)

Die Feldposition wird **auf dem ESP32** aus **Odometrie + Radar** fusioniert und per `DataSync` an den Teensy gemeldet:

- **Odometrie:** der ESP32 liest die **gemessenen** Drehzahlen der vier Räder (`Motor_SpeedVL/VR/HL/HR` = `Speed_real` vom Teensy) und rechnet sie mit `calculateFieldVelocityFromMotorRpm()` in eine Feldgeschwindigkeit um (Radmatrix, Rotation mit Heading-Midpoint, `ODO_SCALE_X/Y` 0.860)
- **Radar:** 4x XM125 (`RadarArray`, vorne/rechts/hinten/links) und der **BNO055** (Heading)
- `calculatePosition()` führt pro Achse einen **1D-Kalman-Filter**: die Odometrie führt (Vorhersage `x += v·dt`), das Radar korrigiert (`R = (FUS_SIGMA_RADAR_CM / certainty)² · tiltFactor`)
- **Die Radar-Paarprüfung** liefert dem Filter 0–2 Messungen je Achse: beide gegenüberliegenden Sensoren messen dieselbe Feldspanne, die Summe muss stimmen
  - Einzeln: Sensor muss antworten, Peak haben, Wert muss ins Feld passen
  - **Blindbereich** nahe der Wand: Werte, die über `span − POS_BLIND_CM` liegen, fliegen raus (Radar kann dort die Wand nicht mehr sehen)
  - **Paarprüfung:** Summe zu klein → ein Sensor hat ein Hindernis gesehen, der **längere** Weg gewinnt; Summe zu groß → Wand verpasst (Mehrwegecho), der **kürzere** Weg gewinnt
- **Torkorrektur:** steht der Roboter vor einem Tor, sieht der Sensor die Torrückwand statt der Feldwand; die Korrektur wird in den `goalOffset` der Y-Messungen eingerechnet, `AtGoal` zeigt sie an
- **Ausgabefilter:** Abweichungen über `FUS_GATE_SIGMA` = 3σ werden ignoriert (Gate); stabil abweichende Werte über 300/1500 ms setzen die Position neu (Reacquisition); Radar-Korrekturen werden um `FUS_RADAR_LATENCY_MS` = 30 ms in die Filterhistorie nachgetragen
- **Gültigkeit:** σ ≤ `FUS_VALID_SIGMA` (5) → Achse gültig; σ > `FUS_LOST_SIGMA` (40) → `Position = −1` (verloren); `Certainty = 1/(1 + 0.3·max(σx, σy))`

Alle Parameter (`FUS_*` in `params.h`) und Details des Filters: [Sensor-Libraries](sensoren/fusion.md).

Alle Parameter und Details: [lib/systemlib/systemlib.md](libs/esp32-systemlib.md) im esp32_code-Repo (Abschnitte *Position aus den Radarwerten*, *Tore*, *Certainty*).

## SwitchBoard, Buzzer, Schalter

- `SW_Bits` in der `DataSync` **kann** auf dem ESP32 gefüllt werden: `readSwitchboard()` liest die Expander des SwitchBoards (IC1/IC2, Adressen 0x26/0x27, Drossel `SW_READ_PERIOD_MS`, Guard `gSW`, Fehlerzähler bis `SW_FAIL_LIMIT`) und verpackt die Bytes als `swByte | btnByte<<8 | valid<<16`. **Default ist das aber abgeschaltet** (`SYS_EN_SWITCHBOARD = 0` auf dem ESP, `SYS_SWITCHBOARD_ON_ESP = 0` auf dem Teensy) — standardmäßig liest der Teensy das SwitchBoard selbst über `Wire1`. Details: [Sensor-Libraries](sensoren/buttons.md).
- **Buzzer (Pin 2):** Piep nach erfolgreicher Initialisierung; über `AmazingMusic` sind weitere Töne möglich.
- **Schalter (Pin 3):** direkter Eingang am XIAO.

## SensorGuard auf dem ESP32

- `gLink` (Budget `SG_BUDGET_LINK_US`, 3 Versuche, Retry `SG_RETRY_MS` → `SG_RETRY_MAX_MS`) bewacht das ESP-NOW-Update — die teuerste Operation im Zyklus (WiFi).
- `allow()` entscheidet vor jedem `esplink.update()`, ob der Sensor diesen Zyklus laufen darf; `endCycle()` wertet aus und schaltet bei Überschreitung von `CYCLE_WARN_US` den Verursacher ab.
- Abgeschaltete Sensoren stehen in `Sensor_Mask`, das in der `DataSync` zum Teensy geht.

## ESP-NOW-Brücke (`esp_link`)

Details und Paketformat: siehe [Architektur](architektur.md#esp32-esp32-esp_link-esp-now). Kurz:

- `begin()` startet die Brücke, `update()` sucht periodisch den Partner (`MSG_HELLO`-Broadcast alle 200 ms) und sendet bei bestehender Verbindung alle 10 ms ein `MSG_DATA`-Paket
- Nach 1000 ms ohne Empfang gilt die Verbindung als getrennt; `Connected` zeigt den Status
- `DEVICE_NAME` (`"ESP2"`) muss pro Board angepasst werden, `LINK_CHANNEL` muss auf beiden Boards gleich sein
- Beide ESPs müssen mit derselben Paketversion geflasht sein — Pakete mit falscher Länge werden verworfen
- Status-LED: `LINK_LED_PIN` 21 (XIAO User-LED, aktiv low), Blinkintervall 250 ms bei fehlender Verbindung

## Bibliotheken (`lib/`)

| Bibliothek | Zweck |
|---|---|
| `systemlib` | Hauptbibliothek: initialisiert alle Sensoren, rechnet die Position ([systemlib.md im Repo](libs/esp32-systemlib.md)) |
| `BNO055` | IMU (Heading) |
| `RadarArray` | 4x XM125-Radar, wartefreie zyklische Messung (s. o.) |
| `XM125` | Treiber für den Acconeer XM125 Radar-Sensor |
| `esp_link` | ESP-NOW-Brücke zum Partnerroboter |
| `comProtokoll` | `DataSync`-Schnittstelle zum Teensy (siehe [Architektur](architektur.md)) |
| `SensorGuard` | Zeitbudgets je Sensor; schaltet Übergreifer (z. B. ESP-NOW) ab |
| `AmazingMusic` | Sound-Ausgabe |
| `Utils` | Hilfsfunktionen |
| `include` | Zentrale Parameter |

## CI (`.gitlab-ci.yml`)

- Baut **beide** Environments (`seeed_xiao_esp32s3` und `seeed_xiao_esp32c3`) bei jedem Push
- Artefakte `firmware.bin`/`firmware.elf` für 2 Wochen
- `cppcheck` mit `allow_failure: true` — statische Analyse blockiert nicht
- Pipeline-Regeln: läuft nur für Merge-Requests und den Default-Branch

## Bauen und Flashen

```bash
pio run -e seeed_xiao_esp32s3              # bauen
pio run -e seeed_xiao_esp32s3 -t upload    # flashen
pio device monitor                         # serielle Ausgabe
```
