# Teensy-Code

Repo: [koalas/2vs2_soccer/teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) (GitLab, Branch `master`)

PlatformIO-Projekt für den **Teensy 4.0**. Der Teensy ist das Sensorik- und Regelungsherz des Roboters.

## Repo-Struktur

```
src/                    aktuelles Programm (Taktik)
lib/                    Bibliotheken (werden automatisch mitgebaut)
test/                   Tests
docs/                   eigene Doku-Dateien im Repo
pcbs/                   Bezüge zu den Platinen
tools/                  Hilfsskripte
platformio.ini          PlatformIO-Konfiguration
```

## Aktuelles Programm

`src/claudeTactic_Standard_NoDribbler.cpp` — Standard-Taktik ohne Dribbler.

!!! note "Auszubauen"
    Hier folgen: Programmaufbau, Regelschleife, Startverhalten (ConfigMenu), Debug-Ausgaben.

## Bibliotheken (`lib/`)

| Bibliothek | Zweck |
|---|---|
| `ADC108S102` | 8-Kanal-ADC (u. a. IR-Ring) |
| `Cam` | Kamera-Anbindung über UART |
| `ConfigMenu` | Einstellungen/Config-Menü am Roboter |
| `INA219` | Spannungs-/Strommessung |
| `IR` | IR-Ballsensorik |
| `LineDetector` | Linien-/Feldrand-Erkennung |
| `PDS` | Entfernungssensorik (PDS) |
| `PMW3389` | Optische Flow-Maus (Odometrie) |
| `Regler` | Motorregler / Fahrregelung |
| `SRF08` | Ultraschall-Entfernungsmesser |
| `SensorGuard` | Sensor-Plausibilisierung / Schutz |
| `TCA9534DW` | GPIO-Expander |
| `Utils` | Allgemeine Hilfsfunktionen |
| `comProtokoll` | Kommunikationsprotokoll (u. a. zum ESP32) |
| `fancyBTN` | Taster-Handling |
| `pathfinding` | Pfadsuche-Bibliothek (siehe [Pathfinding](pathfinding.md)) |
| `systemlib` | Systemnahe Grundfunktionen |

## Bauen und Flashen

```bash
pio run              # bauen
pio run -t upload    # flashen
pio device monitor   # serielle Ausgabe
```

!!! note "Auszubauen"
    Pinbelegung, CI-Pipeline (`.gitlab-ci.yml`) und Debug-Abläufe ergänzen.
