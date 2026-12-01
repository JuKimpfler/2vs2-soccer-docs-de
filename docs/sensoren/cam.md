# Kameras (OpenMV)

Zwei OpenMV-Kameras liefern das **Tor-Bearing** (Winkel zum Tor im Feld-Koordinatensystem). Damit kann die Taktik Richtung Tor ausrichten, auch wenn die Position (Radar/Fusion) gerade nicht belastbar ist.

- **Board:** Teensy 4.0 · **Bus:** 2× UART · **Treiber:** `lib/Cam/Cam.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/Cam/Cam.h)

## Verwendung im Hauptprogramm

- **Aufruf:** In `readSensors()` läuft pro Zyklus `Cam1.Update(BNO_OrbitDir)` / `Cam2.Update(...)` — gemessen < 1 µs.
- **Taktik:** `giveCam1Angle()`/`giveCam2Angle()` liefern das Tor-Bearing im Feld-KS; damit richtet sich die Taktik zum Tor aus, wenn die Position nicht belastbar ist.
- **Heading-Quelle:** `BNO_OrbitDir` kommt vom ESP32 (siehe [BNO055](bno055.md)) — Kamera und Heading werden hier zusammengeführt.

## Die zwei Instanzen

| Instanz | UART | Pins | Baud |
|---|---|---|---|
| `Cam1` | `UART_CAM1` = Serial2 | 7/8 | 115200 |
| `Cam2` | `UART_CAM2` = Serial7 | 28/29 | 115200 |

Init: `init(HardwareSerial&, 115200)`. Der Treiber liest Zeilen der OpenMV in einen Puffer (`LINE_BUF` = 96 Zeichen) und parst Winkel + Blob-Größe.

## Kamerawinkel → Feldwinkel

Die Kamera misst den Torwinkel **relativ zum Roboter**. Der Treiber rechnet daraus mit dem IMU-Heading einen Winkel **im Feld-Koordinatensystem** (±180°):

```
angle_field = cam + imu    bzw.    imu − cam   (je nach setSign())
```

Im `systemlib`-Init steht `Cam1.setSign(false); Cam2.setSign(false)` — die Sign-Konvention muss zur verbauten Kamerarichtung passen.

## Zyklisches Lesen

In `readSensors()` wird pro Zyklus `Cam1.Update(BNO_OrbitDir)` / `Cam2.Update(...)` aufgerufen — gemessen **< 1 µs**, also unauffällig. Der Treiber hält den letzten gültigen Winkel samt Zeitstempel vor.

## API

| Funktion | Bedeutung |
|---|---|
| `give_Angle()` | Tor-Bearing im **Feld-Koordinatensystem** (±180°) |
| `give_Angle_Cam()` | Rohwinkel der Kamera (relativ zum Roboter) |
| `give_BlobH()` | Blob-Größe (Zielgröße der Erkennung) |
| `isValid(maxAgeMs = 200)` | ist der letzte Wert jünger als 200 ms? |

In der Taktik gekapselt als `giveCam1Angle()` / `giveCam2Angle()`.
