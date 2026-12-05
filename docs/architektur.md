# Architektur

Beschreibung strikt nach dem Code der beiden Repos [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) und [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code).

## Aufgabenverteilung: warum zwei Boards?

```
        Teensy 4.0 (teensy_code)              ESP32-S3 (esp32_code)
  ┌─────────────────────────────┐        ┌─────────────────────────────┐
  │  Taktik (A*-Pathfinding)    │        │  Positionsberechnung aus     │
  │  IR-Ring, Linien (ADC)      │◀══════▶│  4x XM125-Radar + BNO055     │
  │  Antriebe (ESCON, Expander) │  serielle Verbindung          │
  │  Kicker / Dribbler          │  (DataSync / comProtokoll)    │
  │  PDS-Telemetrie (UART)      │        │  SensorGuard (Zeitbudget)    │
  └─────────────────────────────┘        │  Buzzer, Schalter            │
                                         └──────────────┬──────────────┘
                                                        │ ESP-NOW (esp_link)
                                                        ▼
                                         ESP32 des Partnerroboters
```

- Der **ESP32-S3** misst Heading (BNO055) und die 4 Wandabstände (XM125-Radar) und **fusioniert daraus mit der Odometrie (gemessene Raddrehzahlen) die Feldposition** — 1D-Kalman je Achse (`calculatePosition()`). Er betreibt die Funkstrecke zum Partnerroboter.
- Der **Teensy 4.0** bekommt Position und Heading vom ESP32, liest IR-Ring und Linien, regelt den Heading mit ADRC/PID, steuert die Antriebe und spielt die Taktik inklusive A*-Pathfinding und Schuss.
- Die **beiden Roboter** des Teams tauschen über die ESP-NOW-Brücke (`esp_link`) Positionen, Ball, `hasBall`, Akkuspannung und Strategie aus.

Die Aufteilung folgt dem Code: alles, was Zeitbudgets auf dem Teensy braucht (Taktik, A*, Regler, Motor-PWM), bleibt dort; alles, was Radar-Timing und IMU betrifft, liegt auf dem ESP32. Beide Boards binden dieselbe `systemlib` ein, aber mit unterschiedlichen Bausteinen aktiv (Teensy: IR/Linien/Motoren; ESP32: Radar/BNO).

## Datenweg im Überblick

```
XM125 ×4 ─┐
BNO055  ──┤ calculatePosition() ──┐
Switch  ──┘                       │ DataSync (seriell)
                                  ▼
                             Teensy: readSensors()
                                  │
              ┌───────────────────┼────────────────────┐
              ▼                   ▼                    ▼
        Heading-Regler      A*-Taktik            PDS-Telemetrie
              │             (claudeTactic…)     (Kanäle 0–139 System,
              ▼                                        ab 140 Sketch)
        4× ESCON-Motoren                        Serial1 → Debug/GUI
```

## Teensy ↔ ESP32: `DataSync` (comProtokoll)

`lib/comProtokoll/comProtokoll.h` definiert die Klasse `DataSync` — **auf beiden Geräten dieselbe Schnittstelle**, die Implementierung liegt je Gerät in einer eigenen `.cpp` (darunter `Serialsync.h` als serieller Transport). Beide Seiten pflegen dieselben Felder; das eine Board schreibt, das andere liest. So bleiben die Strukturen garantiert synchron.

Das serielle Paketformat bleibt 8 Byte. Geänderte Werte werden nach ihrer `SyncPrio` eingereiht und vom Scheduler nach frühester Deadline gesendet; Mindestabstände pro Wert begrenzen häufige Änderungen. Ein Token-Bucket begrenzt die Senderate standardmäßig auf **40.000 Byte/s** mit **80 Byte Burst**. Vor dem Schreiben prüft der Sender `availableForWrite()`, damit ein voller TX-Puffer den Loop nicht blockiert. Die Prioritätsklassen reichen von CRITICAL (z. B. Position, Heading, Raddrehzahlen) über HIGH (Zustände und Ballposition) und NORMAL (Partnerdaten) bis LOW (Diagnosewerte wie Zykluszeiten und Akkuspannung).

### ESP32 → Teensy

| Feld | Inhalt |
|---|---|
| `PositionX`, `PositionY` | Feldposition [cm], auf dem ESP32 aus Odometrie + Radar fusioniert (1D-Kalman) |
| `Position_Cert` | Plausibilität der Position (0…1) |
| `Position_AtGoal`, `Position_XVal`, `Position_YVal` | Torkorrektur gültig / Achse gültig |
| `BNO_Heading` | Heading in Grad (±180, mit Nachkommastellen) |
| `BNO_Calib` | Kalibrierstatus BNO055 |
| `SW_Bits` | SwitchBoard-Zustand (ESP liest IC1/IC2, Teensy wertet aus) |
| `Sensor_Mask` | welche Sensoren der SensorGuard auf dem ESP abgeschaltet hat |
| `Cycle_min/avg/max`, `Cycle_time` | Loop-Zeiten des ESP32 in µs (Fenster 1 s) — der Teensy gibt sie aus |

### Teensy → ESP32

| Feld | Inhalt |
|---|---|
| `Motor_SpeedVL/VR/HL/HR` | **gemessene** Drehzahlen der vier Räder (`Speed_real`) — gehen auf dem ESP32 in die Positionsfusion ein |
| `BallPositionX`, `BallPositionY` | Ballposition im Feld (aus dem IR-Ring) |
| `hasBall` | Ball in der Fangzone (LDR) |
| `Strategie` | aktuelle Strategie |
| `BatteryVoltage` | Akkuspannung [V] |
| `BallPath` | A*-Pfadlänge zum Ball [cm], −1 = unbekannt |

### Roboter ↔ Roboter (Felder 2)

Die ESP-NOW-Brücke legt die Partnerdaten in dieselben `DataSync`-Felder mit Suffix `2`:

`espCon` (Verbindung steht), `PositionX2/Y2`, `BallPositionX2/Y2`, `hasBall2`, `Strategie2`, `BatteryVoltage2`, `BallPath2`. Die Taktik kann daraus Absprachen ableiten (z. B. wer den Ball nimmt); im aktuellen Taktikprogramm werden die Partnerwerte ausgelesen, aber noch nicht in Entscheidungen verrechnet.

## ESP32 ↔ ESP32: `esp_link` (ESP-NOW)

`lib/esp_link/esp_link.h` im esp32_code — eine **ESP-ESP-WiFi-Bridge** für den Teamtausch:

- Pakettypen: `MSG_HELLO` (Suche per Broadcast, alle 200 ms), `MSG_ACK` (Antwort, unicast), `MSG_DATA` (Nutzdaten, alle 10 ms bei bestehender Verbindung)
- Timeout: 1000 ms ohne Empfang → Verbindung gilt als getrennt
- Kanal: `LINK_CHANNEL 1`, muss auf beiden Boards gleich sein; `DEVICE_NAME` wird pro Board angepasst (Default `"ESP2"`)
- `LinkPacket` (packed struct): `magic 0xA5`, `type`, eigene Position `x/y`, Ballposition `ball_x/ball_y`, `battery`, `ballPath`, `strategie (int32)`, `hasBall (u8)`. Beide ESPs müssen mit derselben Paketversion geflasht sein — Pakete mit falscher Länge werden verworfen.
- Empfang läuft über den WiFi-Callback in einen Puffer (`rxPending`) und wird in `update()` verarbeitet — die Callback-Routine selbst bleibt kurz.
- Status-LED: Pin 21 am XIAO, **aktiv low**; bei getrennter Verbindung blinkt sie alle 250 ms.

## SensorGuard: Zeitbudgets statt Blockaden

Beide Programme benutzen `SensorGuard` (in beiden Repos vorhanden):

1. Jede teure Sensor-Operation wird mit einem Budget in µs angemeldet — z. B. `sys.guards.add(gLink, SB_ESP_LINK)` für das ESP-NOW-Update auf dem ESP32.
2. Um die Operation herum wird `guard.begin()` … `guard.end()` gemessen. `allow()` fragt vorher, ob das Budget im letzten Zyklus überschritten wurde.
3. Am Ende des Zyklus meldet `sys.guards.endCycle(...)` die Gesamtzykluszeit. Übersteigt ein Verursacher die Warngrenze, wird er für die folgenden Zyklen **abgeschaltet** — der Roboter läuft weiter, nur der teure Sensor pausiert.
4. Der Teensy sieht über `Sensor_Mask` in der `DataSync`, welche ESP-Sensoren gerade gedrosselt sind — die Positionsbewertung (Certainty) kann das berücksichtigen.

Konsequenz für eigene Erweiterungen: Neuer Code sollte teure Blöcke ebenfalls in ein Budget einschließen, sonst kann er die Zykluszeit sprengen und den Sensor abschalten.

## Zykluszeit-Monitoring (ganz bis zur GUI)

Der Weg der Zykluszeit im Code:

1. ESP32 stoppt in `loop()` die Zykluszeit (`elapsedMicros cycle_tim`).
2. `sys.guards.endCycle(...)` führt Min/Mittel/Max über ein 1-s-Fenster.
3. Die Werte landen als `Cycle_min/avg/max/Cycle_time` in der `DataSync`.
4. Der Teensy gibt sie über PDS aus (Kanäle der Systemlib, 0–139) — so sieht man auf dem Debug/GUI-Klienten sofort, wenn der ESP ins Stocken kommt.

## Taktik-Zustandsmaschine (Teensy)

Das Hauptprogramm `src/claudeTactic_Standard_NoDribbler.cpp` arbeitet pro Zyklus in dieser Priorität (Details: [Teensy-Taktik](teensy-taktik.md)):

1. **STOP** — Startschalter/RCJ-Modul nicht aktiv → alles anhalten
2. **LINIE** — Liniensensor sieht Weiß → *alles* überstimmen und von der Linie wegfahren (harte Grenze, `lineGuard`)
3. **TOR** — Ball in der Fangzone (`hasBall`) → Richtung Tor fahren, ausrichten, schießen, sobald der Schuss zwischen die Pfosten zeigt
4. **BALL** — Ball gesehen → anfahren: weit weg per A*-Pathfinding zu einem Punkt hinter dem Ball, nah per Umkreisen nach IR-Winkel
5. **SUCHE** — kein Ball in Sicht → zur Warteposition fahren

## Wichtige Zeitkonstanten im Zusammenspiel

| Taktgeber | Wert | Wirkung |
|---|---|---|
| ESP-NOW `MSG_HELLO` | 200 ms | Suche des Partners, wenn getrennt |
| ESP-NOW `MSG_DATA` | 10 ms | Teamdaten-Takt bei bestehender Verbindung |
| ESP-NOW Timeout | 1000 ms | danach gilt die Verbindung als getrennt |
| DataSync (seriell) | je Zyklus | beide Seiten füllen/lesen in jedem Loop |
| Kicker Impuls | 30 ms | `KICK_PULSE_MS`, danach Stopp in jedem Zyklus |
| Kicker Abklingzeit | 1200 ms | kein zweiter Schuss vorher |
| Line-Guard Aktivfenster | 180 ms | Fluchtwinkel bleibt nach letztem Weiß wirksam |
| A*-Neuplanung | 300 ms | plus bei Zielwechsel / Hindernis > 8 cm |
| Positionsalter | 1000 ms | danach fällt Certainty auf 0 |
