# UML-Diagramme

Alle Diagramme sind **Mermaid-Quelltext** in eigenen Dateien unter `docs/diagramme/` — versioniert in Git und jederzeit manuell bearbeitbar. Die Seiten binden sie per Snippet-Include ein; unter jedem Diagramm gibt es den Download der Quelldatei, der Button darunter exportiert das gerenderte SVG.

Die Klassendiagramme wurden direkt aus dem Code von [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) und [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) modelliert (Sichtbarkeiten: `+` public, `-` private).

## Übersicht: Systemarchitektur

``` mermaid
--8<-- "diagramme/systemarchitektur.mmd"
```

[:material-download: `systemarchitektur.mmd` herunterladen](diagramme/systemarchitektur.mmd){: download }

## Datenweg im Überblick

``` mermaid
--8<-- "diagramme/datenweg.mmd"
```

[:material-download: `datenweg.mmd` herunterladen](diagramme/datenweg.mmd){: download }

## `DataSync` — Teensy ↔ ESP32 (comProtokoll)

``` mermaid
--8<-- "diagramme/klassen-comprotokoll.mmd"
```

[:material-download: `klassen-comprotokoll.mmd` herunterladen](diagramme/klassen-comprotokoll.mmd){: download }

## Teensy: Systembibliothek

``` mermaid
--8<-- "diagramme/klassen-teensy-system.mmd"
```

[:material-download: `klassen-teensy-system.mmd` herunterladen](diagramme/klassen-teensy-system.mmd){: download }

## Teensy: Bewegung (Move) und A*-Pathfinding

``` mermaid
--8<-- "diagramme/klassen-teensy-move.mmd"
```

[:material-download: `klassen-teensy-move.mmd` herunterladen](diagramme/klassen-teensy-move.mmd){: download }

## Sensoren und SensorGuard (beide Boards)

``` mermaid
--8<-- "diagramme/klassen-sensoren.mmd"
```

[:material-download: `klassen-sensoren.mmd` herunterladen](diagramme/klassen-sensoren.mmd){: download }

## Heading-Regler (ADRC)

``` mermaid
--8<-- "diagramme/klassen-regler.mmd"
```

[:material-download: `klassen-regler.mmd` herunterladen](diagramme/klassen-regler.mmd){: download }

## ESP32: Positionsfusion, Radar, BNO055 und Partnerlink

``` mermaid
--8<-- "diagramme/klassen-esp32.mmd"
```

[:material-download: `klassen-esp32.mmd` herunterladen](diagramme/klassen-esp32.mmd){: download }

## DataSync-Sequenz

``` mermaid
--8<-- "diagramme/datasync-sequenz.mmd"
```

[:material-download: `datasync-sequenz.mmd` herunterladen](diagramme/datasync-sequenz.mmd){: download }
