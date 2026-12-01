---
hide:
  - navigation
  - toc
---

# 2vs2 Soccer Roboter

Dokumentation des **2vs2 LWL Soccer-Roboters** der RoboterAG Markdorf (Bodensee Koalas, Saison 2027).

Wir spielen beim RoboCupJunior in der Liga **Soccer 2v2 Lightweight**. Diese Doku beschreibt ausschließlich die beiden Code-Repos aus der GitLab-Gruppe `koalas/2vs2_soccer`:

| Rechner | Repo | Aufgabe (laut Code) |
|---|---|---|
| **Teensy 4.0** | [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) | IR-Ring, Linien, Antriebe (ESCON), Kicker/Dribbler, A*-Taktik, PDS-Telemetrie |
| **ESP32-S3** | [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) | Position aus Odometrie + 4x XM125-Radar (Fusion) + BNO055, SensorGuard, ESP-NOW-Verbindung zum Partnerroboter |

<div class="grid cards" markdown>

-   :material-sitemap:{ .lg .middle } **[Architektur](architektur.md)**

    ---

    Datenwege Teensy ↔ ESP32 ↔ Partnerroboter, `DataSync`, ESP-NOW, SensorGuard, Zykluszeiten

-   :material-memory:{ .lg .middle } **[Teensy-Code](teensy-code.md)**

    ---

    `systemlib`, PlatformIO, PDS-Telemetrie, Heading-Regler, Bewegungs-API

-   :material-soccer:{ .lg .middle } **[Teensy-Taktik](teensy-taktik.md)**

    ---

    Das Spielprogramm im Detail: Weltbild, Linien-Guards, Ballannäherung, Angriff, Zustandsautomat

-   :material-radar:{ .lg .middle } **[Sensor-Libraries](sensoren/index.md)**

    ---

    Jede Sensor-Bibliothek: Bus, Pins, Adressen, Anbindung, API, Stolperfallen

-   :material-chip:{ .lg .middle } **[ESP32-Code](esp32-code.md)**

    ---

    `Main.cpp`, Positionsfusion (Odometrie + Radar), `RadarArray`, `esp_link`

</div>

## Wichtigste Quellen im Code

Beide Repos dokumentieren sich größtenteils selbst — die Doku verlinkt direkt hinein:

- [`lib/systemlib/systemlib.md`](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/systemlib.md) — Hauptbibliothek (Hardware-Abstraktion), Instanzen, Regler, Positionsbestimmung
- [`lib/systemlib/Bewegungsfunktionen.md`](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/Bewegungsfunktionen.md) — komplette Fahr-API
- [`lib/README`](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/README) — Bibliotheks-Konventionen

!!! note "Doku in Arbeit"
    Diese Doku wird schrittweise ausgebaut. Alle Angaben stammen direkt aus dem Code der beiden Repos (Stand Branch `master`).
