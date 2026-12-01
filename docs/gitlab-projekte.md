# GitLab-Projektübersicht

Alle Code- und Hardware-Repos liegen auf dem selbstgehosteten GitLab [git.markdorf-robotics.de](https://git.markdorf-robotics.de). Diese Doku deckt die Gruppe **[koalas/2vs2_soccer](https://git.markdorf-robotics.de/koalas/2vs2_soccer)** ab.

## Kernprojekte (2vs2 Soccer)

| Projekt | Pfad | Inhalt |
|---|---|---|
| **Teensy_Code** | `koalas/2vs2_soccer/teensy_code` | PlatformIO-Firmware Teensy 4.0 (Sensorfusion, Regelung, Sensorik) |
| **ESP32_Code** | `koalas/2vs2_soccer/esp32_code` | PlatformIO-Firmware ESP32-S3 (Pathfinding, Taktik) |
| **pathfinding** | `koalas/2vs2_soccer/pathfinding` | Eigenes Repo der A*-Bibliothek mit GUI, Benchmark und PC-Build |
| **Cam_Code** | `koalas/2vs2_soccer/cam_code` | Code der Kamera |
| **lwl-2v2** | `koalas/2vs2_soccer/lwl-2v2` | Planung & Allgemeines (Sensorfusion-Konzept, TDP, ZeilenMesser, Medien) |
| **code_archive** | `koalas/2vs2_soccer/code_archive` | Archiv alter Programmstände |

## Verwandte Projekte (außerhalb der Gruppe)

| Projekt | Pfad | Inhalt |
|---|---|---|
| Teensy-Bibliotheken | `libraries/teensy-40/*` | `ir-ring`, `bno085`, `xm125-radar` |
| Firmware einzelner Sensoren | `firmware/*` | `ir-ring-fw`, `ir-golf-ball-fw`, `xm125-radar`, `lego-bno-fw` |
| PCBs des Roboters | `PCBs/Drachen-2vs2-Lightweight/*` | Main-, Top-, Line-, IR-Breakout-, Debugger-Boards |
| PCBs (ältere Generation) | `PCBs/Adler-2vs2-Open/*`, `PCBs/Luchse-2vs2-Lightweight/*` | Main-, Top-, Bottom-, Line-, Power-, Switch-Boards |
| Simulation | `soccersim/simulation`, `soccersim/teensy` | Simulator und zugehöriger Teensy-Code |
| Werkzeuge | `koalas/networkflasher`, `koalas/esp32_com` | Netzwerk-Flasher, ESP-Kommunikation |

## CI

Die Code-Repos haben jeweils eine `.gitlab-ci.yml` (GitLab-Pipelines, Badge im Repo-README).
