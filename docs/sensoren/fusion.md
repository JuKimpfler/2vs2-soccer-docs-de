# Positionsfusion auf dem ESP32

Der Teensy weiß nur, **wohin** er will (Taktik) — wo er auf dem Feld steht, rechnet der **ESP32** aus: aus den vier XM125-Radar-Distanzen und der Odometrie der Motoren, kombiniert in einem **1D-Kalman-Filter je Achse**. Das Ergebnis (X/Y in cm) geht über die `DataSync` zurück an den Teensy.

- Ort im Code: `systemlib.cpp` auf dem ESP32 (`calculatePosition`), Parameter `FUS_*` in `params.h`
- Quellen: [lib/XM125](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/tree/HEAD/lib/XM125) / [lib/RadarArray](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/tree/HEAD/lib/RadarArray), Motorströme vom Teensy über die `DataSync`

## Ablauf in `readSensors()`

```
datasync.update()            DataSync-Paket vom Teensy auswerten (u.a. BNO_Calib-Flag)
   ↓
readBNO()                    Heading lesen → BNO_OrbitDir (siehe BNO055)
   ↓
readSwitchboard()            (Default aus, SYS_EN_SWITCHBOARD = 0)
   ↓
Radar.update()/RadarData     Distanzen der 4 XM125
   ↓
Motor_Speed*                 Speed_real — GEMESSEN über ADC (kein Sollwert!)
   ↓
calculateFieldVelocityFromMotorRpm()
   Radmatrix + Heading-Midpoint → vx, vy
   ODO_SCALE_X / ODO_SCALE_Y = 0.860 (Skalierung auf gemessene Bahn)
   ↓
calculatePosition(millis(), vx, vy, use_radar=true, use_odometry=true)
```

Wichtig: `Motor_Speed*` ist eine **Messung** (ADC, `motorSampleUs` setzt der Teensy in `updateMotors`), kein Sollwert — sonst würde eine nicht drehende Achse die Position driftieren lassen.

## 1D-Kalman je Achse

X und Y werden **unabhängig** gefiltert — es gibt keine 2D-Kovarianzmatrix. Pro Achse: Odometrie **führt** (Vorhersage), Radar **korrigiert** (Update).

### Prozessrauschen Q

```
Q = FUS_Q_BASE + (FUS_Q_SPEED · |v|)² + (FUS_Q_ROT · |omega|)²
```

Ein schneller oder drehender Roboter verliert schneller an Vertrauen in die Vorhersage → das Radar wird stärker gewichtet.

### Messrauschen R

```
R = (FUS_SIGMA_RADAR_CM / certainty)² · tiltFactor
```

- `certainty` = 1 / (1 + 0.3 · max(σx, σy)) — je unbestimmter die Position, desto weniger zählt das Radar.
- **Tilt-Faktor:** Steht der Roboter schräg zur Achse (worst case `FUS_MAX_TILT_DEG` = 25°), wird das Radar dieser Achse mit bis zu **×2,7** unschärfer gewichtet.

### Messungen: `radarAxisMeasurements`

Je Achse 0–2 Radar-Messungen:

- **Paarprüfung:** Zwei Sensoren derselben Achse (Vo+Hi bzw. Re+Li) müssen die Feldbreite/-länge ergeben, sonst wird eine Messung verworfen.
- **Blindbereich:** Sensoren innerhalb `POS_BLIND_CM` zur Bande liefern nichts.
- **Torkorrektur:** Misst ein Radar das Tor (statt Bande), wird um `goalOffset` korrigiert; `AtGoal` wird gesetzt, wenn der Offset > 0,5 cm ist.

### Innovation Gate und Re-ACQ

- **Gate:** Messungen, die mehr als `FUS_GATE_SIGMA` = **3σ** von der Vorhersage abweichen, werden verworfen.
- **Verlust/Re-Acquisition:** Nach 300 ms ohne Radar (Obstacle-Modus 1500 ms) sucht der Filter wieder; die Toleranz ist `FUS_REACQ_TOL_CM` = 4 cm. Ein Sprung von mehr als `MAX_JUMP_CM` = **20 cm** wird mit certainty × 0,2 gedämpft.

### Latenz und Historie

- Historie der Positionen: `FUS_HIST_N` = **128** Einträge.
- **Radar-Latenz:** `FUS_RADAR_LATENCY_MS` = 30 ms — die Messung wird über `histShift` auf den Zeitpunkt des Signals zurückdatiert.
- **Motor-Totzeit:** `FUS_MOTOR_LAG_MS` = 20 ms + Messalter. Achtung: `motorSampleUs` wird **auf dem ESP nicht gesetzt** (nur auf dem Teensy in `updateMotors`) — die Totzeitkompensation der Odometrie ist damit aktuell **inaktiv**. Das ist ein dokumentierter Zustand, kein Bug im Filter.
- **Deadband:** `FUS_V_DEADBAND` = 2 — unter 2 cm/s wird die Odometrie als 0 behandelt.

## Gültigkeit und Startwerte

| Konstante | Wert | Bedeutung |
|---|---|---|
| `FUS_VALID_SIGMA` | 5 | Position gültig, wenn σ < 5 cm |
| `FUS_LOST_SIGMA` | 40 | Position ungültig (`= −1`), wenn σ > 40 cm |
| Startposition | 90 / 120 | X/Y in cm beim Kalibrierstart |
| `certainty` | 1/(1+0.3·σmax) | Gewichtung des Radar-Updates |

Zusätzlich: Bei fehlender BNO-Plausibilität wird das **BNO-Bit** in der Sensor-Mask gesetzt und die Position „blind" weitergeführt (nur Odometrie).

## Tuning-Hilfen

- `latEstX` / `latEstY`: EMA (α = 0.05, nur bei v > 30) als Schätzer der System-Latenz — reine Diagnose, wird im Ende von `calculatePosition` gepflegt.
- Alle Parameter heißen `FUS_*` und stehen gebündelt in `params.h` des esp32_code-Repos.

## Weiterlesen

- Wo die Radar-Distanzen herkommen: [Radar (XM125)](radar.md)
- Wo der Heading herkommt: [BNO055](bno055.md)
- Wie die Position zum Teensy kommt: [Architektur](../architektur.md) und [ESP32-Code](../esp32-code.md)
