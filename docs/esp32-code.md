# ESP32-Code

Repo: [koalas/2vs2_soccer/esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) (Branch `master`)

PlatformIO-Projekt für den **Seeed XIAO ESP32-S3** (ein `esp32c3`-Environment existiert ebenfalls, Default ist der S3).

## Repo-Struktur

```
src/Main.cpp             aktuelles Programm (einziger Sketch)
lib/                     Bibliotheken (werden automatisch mitgebaut)
test/                    Tests
platformio.ini           PlatformIO-Konfiguration
```

## PlatformIO-Konfiguration (`platformio.ini`)

- Environments: `seeed_xiao_esp32s3` (Default) und `seeed_xiao_esp32c3`, Framework Arduino
- Einzige externe Abhängigkeit: `pfeerick/elapsedMillis@^1.0.6`
- `monitor_dtr = 0`, `monitor_rts = 0` (XIAO-Serial)

## Hauptprogramm: `src/Main.cpp`

Der ESP32 ist die **Sensoreinheit** des Roboters und die **Funkstrecke** zum Partnerroboter.

### `setup()`

1. `sys.initialize()` — Busse, Sensoren, Expander (systemlib)
2. `sys.guards.add(gLink, SB_ESP_LINK)` — das ESP-NOW-Update unter die Zeitbudget-Überwachung des SensorGuard stellen
3. `esplink.begin()` — ESP-NOW-Brücke starten
4. Buzzer an Pin 2 (Ausgang), Schalter an Pin 3 (Eingang); kurzer Buzzer-Piep signalisiert „Initialisierung fertig“

### `loop()`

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
ds.espCon = esplink.Connected;
ds.PositionX2 = esplink.x2;              // Position des Partnerroboters
ds.BallPositionX2 = esplink.Ball_x2;     // Ball laut Partnerroboter
ds.hasBall2 = esplink.hasBall2;
// ...

// 4. Zykluszeit messen: Min/Mittel/Max über 1 s -> DataSync
//    (der Teensy gibt die Werte über PDS aus)
sys.guards.endCycle((uint32_t)cycle);    // Zeitbudget-Kontrolle
```

## Positionsbestimmung (systemlib auf dem ESP32)

Die Feldposition wird **auf dem ESP32** gerechnet und per `DataSync` an den Teensy gemeldet:

- Sensoren: **4x XM125-Radar** (`RadarArray`, Positionen vorne/links/hinten/rechts) und **BNO055** (Heading)
- `calculatePosition()` rechnet pro Achse mit dem **Paar gegenüberliegender Sensoren**: beide messen dieselbe Feldspanne, die Summe muss stimmen
  - Einzeln: Sensor muss antworten, Peak haben, Wert muss ins Feld passen
  - **Blindbereich** nahe der Wand: Werte, die über `span − POS_BLIND_CM` liegen, fliegen raus (Radar kann dort die Wand nicht mehr sehen)
  - **Paarprüfung:** Summe zu klein → ein Sensor hat ein Hindernis gesehen, der **längere** Weg gewinnt; Summe zu groß → Wand verpasst (Mehrwegecho), der **kürzere** Weg gewinnt
- **Torkorrektur:** steht der Roboter vor einem Tor, sieht der Sensor die Torrückwand statt der Feldwand; im ±12 cm-Band der Torkante wird geblendet, `AtGoal` zeigt die Korrektur an
- **Certainty** = Plausibilität × Altersfaktor (fällt linear auf 0 nach 1000 ms); Werte: 1,00 Paar passt / 0,60 nur ein Sensor / 0,30 Widerspruch / 0 unbrauchbar

Alle Parameter und Details: [lib/systemlib/systemlib.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/systemlib/systemlib.md) im esp32_code-Repo (Abschnitte *Position aus den Radarwerten*, *Tore*, *Certainty*).

## ESP-NOW-Brücke (`esp_link`)

Details und Paketformat: siehe [Architektur](architektur.md#esp32-esp32-esp_link-esp-now). Kurz:

- `begin()` startet die Brücke, `update()` sucht periodisch den Partner (`MSG_HELLO`-Broadcast alle 200 ms) und sendet bei bestehender Verbindung alle 10 ms ein `MSG_DATA`-Paket
- Nach 1000 ms ohne Empfang gilt die Verbindung als getrennt; `Connected` zeigt den Status
- `DEVICE_NAME` (`"ESP2"`) muss pro Board angepasst werden, `LINK_CHANNEL` muss auf beiden Boards gleich sein
- Beide ESPs müssen mit derselben Paketversion geflasht sein — Pakete mit falscher Länge werden verworfen

## Bibliotheken (`lib/`)

| Bibliothek | Zweck |
|---|---|
| `systemlib` | Hauptbibliothek: initialisiert alle Sensoren, rechnet die Position ([systemlib.md im Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/systemlib/systemlib.md)) |
| `BNO055` | IMU (Heading) |
| `RadarArray` | 4x XM125-Radar, wartefreie zyklische Messung |
| `XM125` | Treiber für den Acconeer XM125 Radar-Sensor |
| `esp_link` | ESP-NOW-Brücke zum Partnerroboter |
| `comProtokoll` | `DataSync`-Schnittstelle zum Teensy (siehe [Architektur](architektur.md)) |
| `SensorGuard` | Zeitbudgets je Sensor; schaltet Übergriffe (z. B. ESP-NOW) ab |
| `AmazingMusic` | Sound-Ausgabe |
| `Utils` | Hilfsfunktionen |
| `include` | Zentrale Parameter |

## Bauen und Flashen

```bash
pio run -e seeed_xiao_esp32s3              # bauen
pio run -e seeed_xiao_esp32s3 -t upload    # flashen
pio device monitor                         # serielle Ausgabe
```

CI läuft als GitLab-Pipeline (`.gitlab-ci.yml`).
