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
| 2026-12-05 | ESP32 | `d5b3cf53` | unbekannt | enum.h an Teensy angeglichen (Motor-Zuordnung MO1=VL, MO2=HR) |
| 2026-12-04 | Teensy | `866787aa` | unbekannt | Link Teensy<->ESP: Prioritaeten und Sendebudget statt Sofort-Senden |
| 2026-12-04 | Teensy | `2a612b38` | unbekannt | Motor-Zuordnung angepasst (motorne) |
| 2026-12-04 | Teensy | `3d88788c` | unbekannt | Merge: vibe/adrc-aktiv -> master |
| 2026-12-04 | Teensy | `a0399116` | unbekannt | systemlib: ADRC statt PID als Standard-Heading-Regler |
| 2026-12-04 | Teensy | `98cc9032` | unbekannt | Merge: vibe/drehprofile-instant-slow -> master |
| 2026-12-04 | Teensy | `4409a525` | unbekannt | systemlib: Slow-Heading-Regler beim Umschalten PID <-> ADRC |
| 2026-12-04 | Teensy | `da75c3a9` | unbekannt | Doku: Drehprofile Instant/Slow (Bewegungsfunktionen.md, Lib-Move.md) |
| 2026-12-04 | Teensy | `7171d4d7` | unbekannt | systemlib: Heading-Regler mit zweitem Dreh-Profil 'Slow' |
| 2026-12-04 | Teensy | `877a3dc8` | unbekannt | Move/systemlib: Drehprofile Instant/Slow fuer die Drehregelung |
| 2026-12-04 | ESP32 | `6fd3db2d` | unbekannt | Link Teensy<->ESP: Prioritaeten und Sendebudget statt Sofort-Senden |
| 2026-12-03 | Teensy | `0bdd3f60` | unbekannt | Sim-Tools aktualisiert |
| 2026-12-03 | Teensy | `e8662e93` | unbekannt | Doku: moveToPointAvoid in movePath umbenannt |
| 2026-12-03 | ESP32 | `56d92174` | unbekannt | Merge: master synchronisiert |
| 2026-12-03 | ESP32 | `9f58569d` | unbekannt | Radar-Adressen angepasst |
