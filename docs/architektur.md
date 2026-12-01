# Architektur

Beschreibung strikt nach dem Code der beiden Repos.

## Zwei Boards pro Roboter

```
        Teensy 4.0 (teensy_code)              ESP32-S3 (esp32_code)
  ┌─────────────────────────────┐        ┌──────────────────────────────┐
  │  Taktik (A*-Pathfinding)    │        │  Positionsberechnung aus     │
  │  IR-Ring, Linien (ADC)      │◀══════▶│  4x XM125-Radar + BNO055     │
  │  Antriebe (ESCON, Expander) │  serielle Verbindung          │
  │  Kicker / Dribbler          │  (DataSync / comProtokoll)    │
  │  PDS-Telemetrie (UART)      │        │  SensorGuard (Zeitbudget)    │
  └─────────────────────────────┘        │  Buzzer, Schalter            │
                                         └──────────────┬───────────────┘
                                                        │ ESP-NOW (esp_link)
                                                        ▼
                                         ESP32 des Partnerroboters
```

- Der **ESP32-S3** misst Heading (BNO055) und die 4 Wandabstände (XM125-Radar) und berechnet daraus die Feldposition (`calculatePosition()`). Er liest außerdem das SwitchBoard.
- Der **Teensy 4.0** bekommt Position und Heading vom ESP32, liest IR-Ring und Linien, regelt den Heading mit ADRC/PID, steuert die Antriebe und spielt die Taktik inklusive A*-Pathfinding und Schuss.
- Die **beiden Roboter** des Teams tauschen über die ESP-NOW-Brücke (`esp_link`) Positionen, Ball, `hasBall`, Akkuspannung und Strategie aus.

## Teensy ↔ ESP32: `DataSync` (comProtokoll)

`lib/comProtokoll/comProtokoll.h` definiert die Klasse `DataSync` — **auf beiden Geräten dieselbe Schnittstelle**, die Implementierung liegt je Gerät in einer eigenen `.cpp` (darunter `Serialsync.h`). Richtung laut Code:

**ESP32 → Teensy:**

| Feld | Inhalt |
|---|---|
| `PositionX`, `PositionY` | Feldposition [cm] aus den Radarwerten |
| `Position_Cert` | Plausibilität der Position (0…1) |
| `Position_AtGoal`, `Position_XVal`, `Position_YVal` | Torkorrektur gültig / Achse gültig |
| `BNO_Heading` | Heading in Grad (±180, mit Nachkommastellen) |
| `BNO_Calib` | Kalibrierstatus BNO055 |
| `SW_Bits` | SwitchBoard-Zustand (ESP liest IC1/IC2, Teensy wertet aus) |
| `Sensor_Mask` | welche Sensoren der SensorGuard auf dem ESP abgeschaltet hat |
| `Cycle_min/avg/max`, `Cycle_time` | Loop-Zeiten des ESP32 in µs (Fenster 1 s) — der Teensy gibt sie aus |

**Teensy → ESP32:**

| Feld | Inhalt |
|---|---|
| `Motor_SpeedVL/VR/HL/HR` | Sollgeschwindigkeiten der vier Räder |
| `BallPositionX`, `BallPositionY` | Ballposition im Feld (aus dem IR-Ring) |
| `hasBall` | Ball in der Fangzone (LDR) |
| `Strategie` | aktuelle Strategie |
| `BatteryVoltage` | Akkuspannung [V] |
| `BallPath` | A*-Pfadlänge zum Ball [cm], −1 = unbekannt |

## ESP32 ↔ ESP32: `esp_link` (ESP-NOW)

`lib/esp_link/esp_link.h` im esp32_code — eine **ESP-ESP-WiFi-Bridge** für den Teamtausch:

- Pakettypen: `MSG_HELLO` (Suche per Broadcast, alle 200 ms), `MSG_ACK` (Antwort, unicast), `MSG_DATA` (Nutzdaten, alle 10 ms bei bestehender Verbindung)
- Timeout: 1000 ms ohne Empfang → Verbindung gilt als getrennt
- Kanal: `LINK_CHANNEL 1`, muss auf beiden Boards gleich sein; `DEVICE_NAME` wird pro Board angepasst
- `LinkPacket` (packed): `magic`, `type`, eigene Position `x/y`, Ballposition `ball_x/ball_y`, `battery`, `ballPath`, `strategie`, `hasBall` — beide ESPs müssen mit derselben Paketversion geflasht sein, falsche Länge wird verworfen
- Empfang läuft über den WiFi-Callback in einen Sperrbereich und wird in `update()` verarbeitet; eine Status-LED zeigt den Verbindungsstatus (Blinken bei fehlender Verbindung)

## SensorGuard

Beide Programme benutzen `SensorGuard` (in beiden Repos vorhanden): Jede teure Sensor-Operation bekommt ein Zeitbudget in µs. Läuft ein Zyklus über die Warngrenze, wird der Verursacher unter den Sensoren abgeschaltet (`sys.guards.endCycle(...)`). Auf dem ESP32 wird so z. B. das ESP-NOW-Update abgeschaltet; der Teensy erfährt das über `Sensor_Mask` in der `DataSync`.

## Taktik-Zustandsmaschine (Teensy)

Das Hauptprogramm `src/claudeTactic_Standard_NoDribbler.cpp` arbeitet pro Zyklus in dieser Priorität:

1. **STOP** — Startschalter/RCJ-Modul nicht aktiv → alles anhalten
2. **LINIE** — Liniensensor sieht Weiß → *alles* überstimmen und von der Linie wegfahren (harte Grenze, `lineGuard`)
3. **TOR** — Ball in der Fangzone (`hasBall`) → Richtung Tor fahren, ausrichten, schießen, sobald der Schuss zwischen die Pfosten zeigt
4. **BALL** — Ball gesehen (bis 400 ms nach letztem Sehen) → anfahren: weit weg per A*-Pathfinding zu einem Punkt hinter dem Ball, nah per Umkreisen nach IR-Winkel
5. **SUCHE** — kein Ball in Sicht → zur Warteposition fahren
