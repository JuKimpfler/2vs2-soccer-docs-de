# Pathfinding

Quelle: [koalas/2vs2_soccer/pathfinding](https://git.markdorf-robotics.de/koalas/2vs2_soccer/pathfinding) · Bibliothek auch eingebunden in den Teensy-Code (`lib/pathfinding`)

A*-Pfadsuche auf einer **gewichteten 90×120-Karte** für den 2vs2-Soccer-Roboter. Zielplattformen sind Teensy 4.0 und Seeed XIAO ESP32-S3/C3 (PlatformIO).

## Aufbau

```
src/                        hier liegt genau ein Programm (siehe unten)
lib/pathfinder/             Pfadsuche + Telemetrie-Protokoll + Karte/Masken
                            (komplette echte Implementierung, plug-and-play)
lib/pathfinderdemo/         Einstellungen, Szenario-Generator, Ausgabe (nur Demos/Tests)
test/pathfinder_example.cpp Minimalbeispiel: eine Suche, feste Punkte/Hindernisse
test/benchmark.cpp          Programm 1: Laufzeitmessung
test/gui_demo.cpp           Programm 2: Einzelpfade für die GUI
test/integration_demo.cpp   Programm 3: Beispielintegration
test/native/                Host-Test und PC-Ausführung
test/pathfinding_gui/       PyQt6-Viewer für die Telemetrie
```

Alles unter `lib/` baut PlatformIO automatisch mit. In `src/` gehört **genau ein** Programm — zwei gleichzeitig geben einen Linkerfehler (`setup` mehrfach definiert).

## Programm auswählen und hochladen

```bash
cp test/gui_demo.cpp src/       # Linux/macOS
copy test\gui_demo.cpp src\     # Windows (vorher das alte aus src/ löschen)
pio run -t upload
```

Frisch geklont ist `src/` leer; `pio run` meldet dann *"Nothing to build"*.

| Programm | was es tut |
|---|---|
| `pathfinder_example.cpp` | eine Suche zwischen zwei festen Punkten mit festen Hindernissen — zeigt die Benutzung der Bibliothek |
| `benchmark.cpp` | `PF_BENCHMARK_RUNS` zufällige Szenarien; Min./Mittelwert/**Median**/Max. von Suchdauer und Pfadlänge |
| `gui_demo.cpp` | alle `PF_GUI_INTERVAL_MS` (Standard 2000) ein neues Szenario, Telemetrie an den Viewer |
| `integration_demo.cpp` | fährt den Pfad Zelle für Zelle ab, bewegt Ball und Gegner, plant jeden Takt neu |

### Beispielintegration (Spielbetrieb)

Alle `PF_STEP_INTERVAL_MS` (Standard 200 ms):

1. Pfad von der aktuellen Position zum Ziel suchen
2. Ergebnis ausgeben bzw. an die GUI schicken
3. **eine** Zelle weit fahren (`path[1]`) — der Rest wird verworfen, weil gleich neu geplant wird
4. Neue Sensordaten übernehmen (Ball und Gegner haben sich bewegt)

Beim Ballanfahren folgt das Ziel dem rollenden Ball; der Anfahrpunkt wird aus der günstigsten Zone der Ballmaske abgeleitet (Schwerpunkt, bei der mitgelieferten Maske 11 Zellen unterhalb des Balls).

## Bibliothek benutzen

```cpp
#include <Arduino.h>
#include "pathfinder.h"
#include "weights.h"

uint8_t path[pathfinder::kPathMaxLength][2];
uint16_t pathLength = 0;

void setup()
{
    pathfinder::begin(field, Ball, robot);   // einmalig
}

void loop()
{
    const pathfinder::Obstacle hindernisse[] = {
        {ballX,    ballY,    pathfinder::ObstacleKind::Ball},
        {gegner1X, gegner1Y, pathfinder::ObstacleKind::Robot},
        {gegner2X, gegner2Y, pathfinder::ObstacleKind::Robot},
    };

    auto status = pathfinder::search(startX, startY, targetX, targetY,
                                     hindernisse, 3, path, pathLength);
    if (status == pathfinder::Status::Ok)
        fahre(path, pathLength);
    else
        Serial.println(pathfinder::statusText(status));
}
```

- Bis zu `kMaxObstacles` (Standard 8) Hindernisse pro Suche; Reihenfolge im Array egal (erst Bälle stempeln, dann Roboter).
- Steckt der Ball im Dribbler, einfach nicht in die Liste aufnehmen — dann gibt es auch keine Ballmaske.
- Ein Hindernis weit außerhalb der Karte (z. B. 255/255) wird übersprungen.
- `findPath(...)` mit genau einem Ball und einem Roboter gibt es weiterhin und liefert nur `true`/`false`.
- `begin()` merkt sich Zeiger auf die übergebenen Arrays — sie müssen gültig bleiben und liegen im Flash.

## Kostenmodell

- Gerader Schritt: `10 * Gewicht`, diagonal: `14 * Gewicht` (14/10 ≈ √2). Das Gewicht der Zielzelle zählt mit.
- Gewicht `255` (`kBlocked`) = nicht begehbar, `100` (`kNeutralWeight`) = normaler Untergrund.
- Die **Ballmaske ersetzt** die Grundkarte (günstige Anfahrzonen). **Robotermasken** werden per **Maximum** eingerechnet — ein Hindernis kann eine Zelle nur teurer machen, nie billiger.
- Diagonalen durch Wandecken sind gesperrt (`PATHFINDER_ALLOW_CORNER_CUTTING=1` erlaubt sie).
- Die Zielzelle gilt immer als betretbar; ein Start *in* einer Wand ist erlaubt (Herausfahren ja, Hineinfahren nein).

### Heuristik

`setHeuristicWeight(w)` — gemessen über 300 Suchen auf der echten Karte:

| Einstellung | expandierte Knoten | Zeit | Kosten / Optimum |
|---|---|---|---|
| `0` (Dijkstra) | 4857 | 264 µs | 1,0000 |
| `35` (kleinstes Kartengewicht) | 3376 | 198 µs | 1,0000 |
| `100` (Standard) | **665** | **54 µs** | 1,0175 |

Standard = 7× weniger Knoten, ~5× schneller, im Mittel 1,8 % über dem Optimum. Für beweisbar optimale Pfade das kleinste vorkommende Kartengewicht einsetzen.

## Speicher und Laufzeit

RAM der Bibliothek (ohne Karte des Aufrufers): **79 792 Byte** (−41 % gegenüber vorher), dazu 12,8 kB Kartendaten im Flash. Auf dem Teensy 4.0 brauchen GUI-/Integrationsprogramm ~84,6 kB RAM1, der Benchmark 102,2 kB.

Die offene Liste ist über `PATHFINDER_OPEN_SET_CAPACITY` einstellbar (6 Byte/Eintrag); läuft sie voll, werden veraltete Einträge aussortiert. `stats().maxOpenSize` und `stats().openSetOverflow` zeigen die Auslastung.

## Auf dem PC ausführen (`test/native`)

Die Bibliothek braucht kein Arduino; ein kleiner Arduino-Ersatz liegt bei. Voraussetzung: C++17-Compiler (Windows: Visual Studio, sonst `g++`).

```bash
./test/native/run_test.sh                       # Bibliothekstest (vs. Dijkstra-Referenz)
./test/native/run_program.sh benchmark
./test/native/run_program.sh gui_demo 40 500
./test/native/run_program.sh integration_demo 300 200
```

Erster Parameter = Dateiname aus `test/` ohne `.cpp`, danach Anzahl `loop()`-Durchläufe und ms pro Durchlauf. `millis()` ist eine virtuelle Uhr, `micros()` misst echte Zeit.

Einstellungen pro Lauf: `PF_DEFINES="-DPF_ROBOT_COUNT=5" ./test/native/run_program.sh benchmark`

Worst Case für die Regelschleife: `-DPF_OBSTACLE_CLEARANCE=0` (unlösbare Szenarien, ~800 µs statt ~410 µs auf dem PC).

### Telemetrie-GUI

```bash
python test/pathfinding_gui/pathfinding_viewer.py
python test/pathfinding_gui/check_stream.py strom.bin --walk
```

`gui_demo` und `integration_demo` senden Binärframes (Meta, Karte, Pfad) über `Serial`. Der Parser sucht Sync-Bytes und überspringt alles andere — normale `Serial.println`-Ausgaben stören nicht.
