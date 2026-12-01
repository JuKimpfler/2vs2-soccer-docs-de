# ESP32-Code

Repo: [koalas/2vs2_soccer/esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) (GitLab, Branch `master`)

PlatformIO-Projekt für den **Seeed XIAO ESP32-S3**. Der ESP32 empfängt die Navigationsdaten vom Teensy und plant darauf Taktik und Weg.

## Repo-Struktur

```
src/Main.cpp             aktuelles Programm
lib/                     Bibliotheken (werden automatisch mitgebaut)
test/                    Tests
platformio.ini           PlatformIO-Konfiguration
```

## Programm

`src/Main.cpp` ist der Einstiegspunkt.

!!! note "Auszubauen"
    Aufbau der Main, FreeRTOS-Tasks und Kernverteilung dokumentieren (Geplant: Kern 0 = SPI-Empfang + Sicherheit, Kern 1 = Pathfinding/Taktik — siehe [Sensorfusion](sensorfusion.md)).

## Bibliotheken (`lib/`)

| Bibliothek | Zweck |
|---|---|
| `BNO055` | IMU (Lage-/Drehmessung) |
| `RadarArray` | Ansteuerung der 4 XM125-Radar-Sensoren |
| `XM125` | Treiber für den Acconeer XM125 Radar-Sensor |
| `esp_link` | SPI-Verbindung zum Teensy (`NavPack`-Empfang) |
| `AmazingMusic` | Sound-Ausgabe |
| `SensorGuard` | Sensor-Plausibilisierung / Schutz |
| `Utils` | Allgemeine Hilfsfunktionen |
| `comProtokoll` | Kommunikationsprotokoll |
| `systemlib` | Systemnahe Grundfunktionen |

## Bauen und Flashen

```bash
pio run              # bauen
pio run -t upload    # flashen
pio device monitor   # serielle Ausgabe
```

!!! note "Auszubauen"
    Notstopp-Logik, WLAN/Flash-Werkzeuge (`NetworkFlasher`) und CI ergänzen.
