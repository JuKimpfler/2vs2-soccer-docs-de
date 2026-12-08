# Bibliotheken

Beide Firmware-Repos sind PlatformIO-Projekte: Alles unter `lib/` wird automatisch mitgebaut, dieSketchs in `src/` bleiben klein und rufen nur die Bibliotheken auf. Diese Seite gibt einen Überblick über **alle genutzten Bibliotheken** — wie sie zusammenwirken steht unter [Architektur](architektur.md), Details zur Sensorik unter [Sensoren](sensoren/index.md).

## Teensy (`teensy_code/lib/`)

### Sensorik und Hardware-Treiber

| Bibliothek | Zweck | Details |
|---|---|---|
| `systemlib` | Hauptbibliothek: Initialisierung aller Busse/Sensoren, `readSensors()`-Zyklus, Hardware-Schalter (`SYS_EN_*`), Heading-Berechnung | [Teensy-Code](teensy-code.md) |
| `IR` | IR-Ballsensorik: IR-Ring (16 Sensoren), Kalibrierung mit Offset/Gain, LUT-Umrechnung | [IR-Ring](sensoren/ir-ring.md) |
| `ADC108S102` | 8-Kanal-SPI-ADC: `ADC_Motor` (CS 30) + `ADC_Line1…6` (CS über 74HC138 an 31/32/33), Pipelining | [ADC108S102](sensoren/adc.md) |
| `LineDetector` | Linien-/Feldrand-Erkennung: adaptive Schwellen, Fluchtrichtung, STUCK-Erkennung | [LineDetector](sensoren/line-detector.md) |
| `INA219` | Strom/Spannung: Akku (0x40), Motor (0x41), Dribbler (0x45) an `Wire1` | [INA219](sensoren/ina219.md) |
| `TCA9534DW` | GPIO-Expander: Motor-Enable/DIR, Power-Schienen, SwitchBoard IC1/IC2 (0x26/0x27) | [I/O-Expander](sensoren/io-expander.md) |
| `Cam` | Kamera-Anbindung (OpenMV über UART): Tor-Bearing in Feldkoordinaten | [Kameras](sensoren/cam.md) |

### Bewegung und Regelung

| Bibliothek | Zweck | Details |
|---|---|---|
| `Move` | OmniDrive-Bewegung: `setOmniWheelDir()`, `moveToPoint()` mit 19 Speed-Patterns, Punkt-Arrays | [Bewegungsfunktionen](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/Move/Bewegungsfunktionen.md) |
| `pathfinding` | A*-Pfadplanung auf 90 × 120-Zellen-Raster, wird von `movePath()` benutzt | [Teensy-Code](teensy-code.md) |
| `Regler` | Heading-Regler: PID und ADRC, Tuning-Anleitungen liegen bei | [Regler](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/tree/master/lib/Regler) |

### Kommunikation und Infrastruktur

| Bibliothek | Zweck | Details |
|---|---|---|
| `comProtokoll` | `DataSync`-Schnittstelle zum ESP32 | [Architektur](architektur.md) |
| `PDS` | Telemetrie/Fernsteuerung (Kopie aus `Robotic_PDS`, Sync mit `tools/sync_pds.py`) | [PDS](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/PDS/PDS.md) |
| `SensorGuard` | Zeitbudgets je Sensor; `endCycle()` schaltet den Verursacher bei Zyklusüberschreitung ab | [SensorGuard](sensoren/sensorguard.md) |
| `Utils` | Hilfsfunktionen | [Utils](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/Utils/Utils.md) |

### Bedienung

| Bibliothek | Zweck | Details |
|---|---|---|
| `ConfigMenu` | Einstellungen/Config-Menü auf dem OLED | [ConfigMenu](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/ConfigMenu/ConfigMenu.md) |
| `fancyBTN` | Taster `BTN1…BTN5`: Doppelklick (100 ms), Long-Press (3 s), 8 ms Entprellung | [Schalter & Taster](sensoren/buttons.md) |
| `include` | Zentrale Parameter (`params.h`, `enum.h`) | [Parameter](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/include/params.h) |

### Externe Abhängigkeiten (`platformio.ini` → `lib_deps`)

- `adafruit/Adafruit SSD1306@^2.5.9` und `adafruit/Adafruit GFX Library@^1.11.9` — OLED-Display (Config-Menü/PDS). Alle anderen Treiber liegen als Bibliothek im Repo.

## ESP32 (`esp32_code/lib/`)

| Bibliothek | Zweck | Details |
|---|---|---|
| `systemlib` | Hauptbibliothek: initialisiert alle Sensoren, rechnet die Positionsfusion (`calculatePosition()`) | [ESP32-Code](esp32-code.md) |
| `BNO055` | IMU (Heading), IMU-Mode, Orbit-Direction | [BNO055](sensoren/bno055.md) |
| `XM125` | Treiber für den Acconeer XM125 Radar-Sensor | [Radar](sensoren/radar.md) |
| `RadarArray` | 4× XM125, wartefreie zyklische Messung (Register-Maschine) | [Radar](sensoren/radar.md) |
| `esp_link` | ESP-NOW-Brücke zum Partnerroboter | [ESP32-Code](esp32-code.md) |
| `comProtokoll` | `DataSync`-Schnittstelle zum Teensy | [Architektur](architektur.md) |
| `SensorGuard` | Zeitbudgets je Sensor; schaltet Übergreifer (z. B. ESP-NOW) ab | [SensorGuard](sensoren/sensorguard.md) |
| `AmazingMusic` | Sound-Ausgabe (Buzzer) | — |
| `Utils` | Hilfsfunktionen | [Utils](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/Utils/Utils.md) |
| `include` | Zentrale Parameter (`params.h`, `enum.h`) | [include](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/blob/master/lib/include/include.md) |

### Externe Abhängigkeiten (`platformio.ini` → `lib_deps`)

- `pfeerick/elapsedMillis@^1.0.6` — alles andere (Radar, IMU, Busse) liegt als Bibliothek im Repo.

## In beiden Repos vorhanden

`comProtokoll`, `SensorGuard` und `Utils` liegen in identischer Aufgabe in beiden Firmware-Repos: `comProtokoll` trägt die `DataSync`-Struktur zwischen Teensy und ESP32, `SensorGuard` überwacht auf beiden Boards die Zykluszeiten, `Utils` bündelt Hilfsfunktionen. Bei Änderungen immer beide Kopien pflegen.
