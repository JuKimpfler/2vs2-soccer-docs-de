# ESP32-Code

Repo: [koalas/2vs2_soccer/esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) (Branch `master`)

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
- **Datensatz:** `RadarData { Dist, Strenght, Peaks, isCon, Time }` —
  - `Dist` in Zählern (nicht direkt mm; Umrechnung über die Systemlib-Parameter),
  - `Strenght` = Signalqualität des Peaks,
  - `Peaks` = Anzahl gefundener Reflexionen,
  - `isCon` = Verbindung zum Sensor steht,
  - `Time` = Zeitstempel der Messung (Basis für den Alters-/Certainty-Abfall).
- **Sensorreihenfolge:** `RadarVo = 0`, `RadarLi = 1`, `RadarHi = 2`, `RadarRe = 3` (vorne/links/hinten/rechts).

## Positionsbestimmung (systemlib auf dem ESP32)

Die Feldposition wird **auf dem ESP32** gerechnet und per `DataSync` an den Teensy gemeldet:

- Sensoren: **4x XM125-Radar** (`RadarArray`, Positionen vorne/links/hinten/rechts) und **BNO055** (Heading)
- `calculatePosition()` rechnet pro Achse mit dem **Paar gegenüberliegender Sensoren**: beide messen dieselbe Feldspanne, die Summe muss stimmen
  - Einzeln: Sensor muss antworten, Peak haben, Wert muss ins Feld passen
  - **Blindbereich** nahe der Wand: Werte, die über `span − POS_BLIND_CM` liegen, fliegen raus (Radar kann dort die Wand nicht mehr sehen)
  - **Paarprüfung:** Summe zu klein → ein Sensor hat ein Hindernis gesehen, der **längere** Weg gewinnt; Summe zu groß → Wand verpasst (Mehrwegecho), der **kürzere** Weg gewinnt
- **Torkorrektur:** steht der Roboter vor einem Tor, sieht der Sensor die Torrückwand statt der Feldwand; im ±12 cm-Band der Torkante wird geblendet, `AtGoal` zeigt die Korrektur an, dort gilt `certainty = 0.5`
- **Certainty** = Plausibilität × Altersfaktor (fällt linear auf 0 nach 1000 ms); Werte: 1,00 Paar passt / 0,60 nur ein Sensor / 0,30 Widerspruch / 0 unbrauchbar

Der Certainty-Wert ist die Sprache, in der dem Teensy gesagt wird, wie viel Vertrauen in die Position steckt — die Taktik entscheidet danach z. B. zwischen Pfadfahren und blindem Balllauf.

Alle Parameter und Details: [lib/systemlib/systemlib.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/systemlib/systemlib.md) im esp32_code-Repo (Abschnitte *Position aus den Radarwerten*, *Tore*, *Certainty*).

## SwitchBoard, Buzzer, Schalter

- `SW_Bits` in der `DataSync` wird auf dem ESP32 gefüllt: er liest die Expander des SwitchBoards (`SW_EXP` IC1/IC2, Adressen 0x26/0x27) und verpackt die Schalterstellungen als Bits. Der Teensy wertet sie aus — so hängt die Startlogik nur an einem Datenfeld.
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
| `systemlib` | Hauptbibliothek: initialisiert alle Sensoren, rechnet die Position ([systemlib.md im Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/systemlib/systemlib.md)) |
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
