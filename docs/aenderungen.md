# Änderungen

Übersicht, was sich im Code der Roboter (GitLab) geändert hat und in der Doku nachgezogen wurde. Die Seite wird vom Docs-Sync-Service automatisch fortgeschrieben.

## Änderungshistorie Teensy (master)

<div class="gitgraph-container" markdown="0" data-src="../diagramme/historie-teensy_code.json"></div>

[:material-download: `historie-teensy_code.json` herunterladen](diagramme/historie-teensy_code.json){: download }

## Änderungshistorie ESP32 (master)

<div class="gitgraph-container" markdown="0" data-src="../diagramme/historie-esp32_code.json"></div>

[:material-download: `historie-esp32_code.json` herunterladen](diagramme/historie-esp32_code.json){: download }

Die Graphen werden mit GitGraph.js im Browser gerendert: ein Punkt pro Commit, die Farbe zeigt den Autor (siehe Legende unter jedem Graphen), der Autor steht zusätzlich hinter der Commit-Beschreibung. Merge-Commits sind als `Merge: <Branch> -> master` beschriftet.

## Letzte Änderungen (kurz)

| Datum | Projekt | Commit | Autor | Änderung (kurz) |
|---|---|---|---|---|
| 2026-12-18 | Teensy | `e8d95cff` | Tobias Schauer (Laptop) | Motoren: ESCON-Rueckmeldung auf Plausibilitaet pruefen -- 0… |
| 2026-12-18 | Teensy | `394fba39` | Tobias Schauer (Laptop) | Motoren: Ist-Richtung auswerten, ESCON-Rohspannungen und Ri… |
| 2026-12-18 | Teensy | `d353b92f` | Tobias Schauer (Laptop) | PID: D-Anteil des Heading-Reglers umgedreht (HEADING_PID_D_… |
| 2026-12-18 | ESP32 | `de702e07` | Tobias Schauer (Laptop) | ESP: alle seriellen Ausgaben aus dem Spielcode entfernt --… |
| 2026-12-18 | ESP32 | `cd18b8e0` | Tobias Schauer (Laptop) | params: I2C_BUS_HZ 1 MHz -> 400 kHz (Datenblatt-Maximum BNO… |
| 2026-12-18 | Teensy | `3e8cb763` | Tobias Schauer (Laptop) | Link: SerialSync MAX_VARS 40 -> 64 -- Radar-Werte Re/Hi/Li… |
| 2026-12-18 | ESP32 | `b0996fff` | Tobias Schauer (Laptop) | Link: SerialSync MAX_VARS 40 -> 64 (Radar Re/Hi/Li kamen ni… |
| 2026-12-18 | Teensy | `4a5d1235` | Tobias Schauer (Laptop) | Move: Vorwaertsfahrt korrigiert (fuhr 90 Grad rechts), PDS:… |
| 2026-12-11 | Teensy | `d9d72b0e` | JuKimpfler | Merge: origin/AI/pid-omega-vorzeichen -> master |
| 2026-12-11 | Teensy | `628a61a6` | Julius Kimpfler | systemlib: Radar-Diagnose alle 5 s wiederholen -- veraender… |
| 2026-12-11 | ESP32 | `c0315d99` | Julius Kimpfler | RadarArray: bei Sensor-Ausfall Messwerte nullen -- eingefro… |
| 2026-12-11 | Teensy | `5ddf93ce` | Julius Kimpfler | PID: Defaults auf die am Roboter abgestimmten Werte Kp=0.6… |
| 2026-12-11 | Teensy | `fd624ea2` | Julius Kimpfler | Move/params: WHEEL_SIGN_* je Rad und MOVE_WHEEL_ANGLE_OFFSE… |
| 2026-12-11 | Teensy | `b32586df` | Julius Kimpfler | systemlib: ESP-Link- und Radar-Status als Meldung in der PD… |
| 2026-12-11 | Teensy | `9534bc56` | Julius Kimpfler | params: MOVE_OMEGA_SIGN +1 -- Omega-Anteil war invertiert,… |
