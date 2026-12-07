# Änderungen

Übersicht, was sich im Code der Roboter (GitLab) geändert hat und in der Doku nachgezogen wurde. Die Seite wird vom Docs-Sync-Service automatisch fortgeschrieben.

## Änderungshistorie (Commits und Merges)

``` mermaid
--8<-- "diagramme/aenderungshistorie.mmd"
```

[:material-download: `aenderungshistorie.mmd` herunterladen](diagramme/aenderungshistorie.mmd){: download }

## Letzte Änderungen (kurz)

| Datum | Projekt | Commit | Änderung (kurz) |
|---|---|---|---|
| 2026-12-05 | esp32_code | `d5b3cf53` | `enum.h` an Teensy angeglichen (Motor-Zuordnung MO1=VL, MO2=HL, MO3=VR, MO4=HR) |
| 2026-12-04 | teensy_code | `866787aa` | Link Teensy↔ESP: Prioritäten und Sendebudget statt Sofortsenden |
| 2026-12-04 | esp32_code | `6fd3db2d` | Link Teensy↔ESP: Prioritäten und Sendebudget statt Sofortsenden |
| 2026-12-04 | teensy_code | `2a612b38` | Motor-Zuordnung angepasst („motorne") |
| 2026-12-04 | teensy_code | `3d88788c` | Merge: ADRC-Regler aktiviert (`vibe/adrc-aktiv`) |
| 2026-12-04 | teensy_code | `98cc9032` | Merge: Drehprofile Instant/Slow (`vibe/drehprofile-instant-slow`) |
| 2026-12-03 | esp32_code | `9f58569d` | Radar-Adressen angepasst |
| 2026-12-03 | teensy_code | `0bdd3f60` | Sim-Tools aktualisiert |
| 2026-12-03 | teensy_code | `f1d82fe6` | `moveToPointAvoid()` in `movePath()` umbenannt (inkl. Aufrufer) |
| 2026-12-03 | teensy_code | `0cb93ce1`–`6921f652` | Umstellung: Bewegung in neue Library `lib/Move` ausgelagert, alter Fahr-Code aus `systemlib` entfernt |
| 2026-12-01 | teensy_code | `f4f6c067` | README Satzzeichen (Testlauf für den GitHub-Docs-Sync) |
| 2026-11-29 | teensy_code | `95dfdad8` | Merge: Display-Implementierung (`Mistral/display-implement`) |
| 2026-11-28 | teensy_code | `226bfdf0` | Long-Press-Button: 1500 ms → 1000 ms |
| 2026-11-25 | esp32_code | `b331c4e7` | Teensy-zu-ESP-Link aufgebaut |
| 2026-11-23 | esp32_code | `8ee23253` | Radar-Adressen angepasst |
