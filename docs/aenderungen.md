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
| 2026-12-11 | Teensy | `d9d72b0e` | JuKimpfler | Merge: origin/AI/pid-omega-vorzeichen -> master |
| 2026-12-11 | Teensy | `9534bc56` | Julius Kimpfler | params: MOVE_OMEGA_SIGN +1 -- Omega-Anteil war invertiert,… |
| 2026-12-11 | Teensy | `358b1ce6` | Julius Kimpfler | test: Motor-Test -- Taster sind aktiv-LOW, Logik invertiert… |
| 2026-12-11 | Teensy | `827007d4` | Julius Kimpfler | Merge: AI/test-grundtest-radar-pds -> master |
| 2026-12-11 | Teensy | `5d4d1a6c` | Julius Kimpfler | test: SW5 = Motor-Test -- Taster 1/2/3/5 treiben einzeln HR… |
| 2026-12-11 | Teensy | `20ad1a97` | Julius Kimpfler | Move/params: Vorzeichen-Schalter MOVE_VY_SIGN und MOVE_OMEG… |
| 2026-12-11 | Teensy | `db29bb3f` | Julius Kimpfler | PID: Referenzpunkt unterkritisch (Kp=1, Kd=1 als Defaults i… |
| 2026-12-11 | Teensy | `025be97d` | Julius Kimpfler | Move: vy-Vorzeichen korrigiert ((sin, cos) statt (sin, -cos… |
| 2026-12-11 | Teensy | `c4b7c9d2` | Julius Kimpfler | Move: Fahrwinkel-Umrechnung um 90 Grad entdreht (fahrenheit… |
| 2026-12-11 | Teensy | `10d4790a` | Julius Kimpfler | test/systemlib: Kp=0 aus der GUI nicht uebernehmen (sonst D… |
| 2026-12-11 | Teensy | `0962b0b4` | Julius Kimpfler | test: SW2 ist Motor-Enable (Kill in updateMotors) -- Modi a… |
| 2026-12-11 | Teensy | `1b41a208` | Julius Kimpfler | Doku: Radar-Kanaele 140-155, Sketch-Basis 156, Schalterbele… |
| 2026-12-11 | Teensy | `2852a120` | Julius Kimpfler | Test-Main (src/test.cpp) mit Schaltermodi + Radar-Kanaele i… |
| 2026-12-05 | ESP32 | `d5b3cf53` | Tobias Schauer HOME | enum.h an Teensy angeglichen (Motor-Zuordnung MO1=VL, MO2=H… |
| 2026-12-04 | Teensy | `866787aa` | Tobias Schauer (Laptop) | Link Teensy<->ESP: Prioritaeten und Sendebudget statt Sofor… |
