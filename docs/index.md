# 2vs2 Soccer Roboter

Dokumentation des **2vs2 LWL Soccer-Roboters** der RoboterAG Markdorf (Bodensee Koalas).

Wir spielen beim RoboCup in der Liga **Soccer 2v2 Lightweight**.

## Systemüberblick

Der Roboter besteht aus zwei Rechnern, die per SPI verbunden sind:

| Rechner | Aufgabe | Code |
|---|---|---|
| **Teensy 4.0** | Sensorfusion (Partikelfilter + EKF), 100-Hz-Regelung, Sensorik | [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) |
| **ESP32-S3** | Pathfinding, Taktik, Multithreading (FreeRTOS, Dual-Core) | [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) |

Wichtige Themen dieser Doku:

- [Architektur](architektur.md) — Gesamtaufbau und Datenaustausch
- [Teensy-Code](teensy-code.md) — Module und Programmaufbau
- [ESP32-Code](esp32-code.md) — Module und Programmaufbau
- [Sensorfusion & Navigation](sensorfusion.md) — Partikelfilter, EKF, SPI-Protokoll
- [Pathfinding](pathfinding.md) — A*-Bibliothek auf gewichteter Karte
- [GitLab-Projektübersicht](gitlab-projekte.md) — alle Repos im Umfeld

## Codestand

Alle Code-Repos liegen auf dem selbstgehosteten GitLab: [git.markdorf-robotics.de](https://git.markdorf-robotics.de). Diese Doku beschreibt den Stand der Branches `master`.

!!! note "Doku in Arbeit"
    Diese Doku wird schrittweise ausgebaut. Kapitel, die noch ergänzt werden, sind mit Platzhaltern markiert.
