# IR-Ring

Der IR-Ring ist das zentrale Sensorik-Element des Roboters: er erkennt den Ball und liefert **Richtung und Distanz** — die Basis für Ballverfolgung, `hasBall` und die Ballposition im Feld-Koordinatensystem.

- **Board:** Teensy 4.0 · **Bus:** `Wire1` (TNS-Bus, 1 MHz) · **Adresse:** 0x0A
- **Treiber:** `lib/IR/ir_ring.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/IR/ir_ring.h)

## Verwendung im Hauptprogramm

- **Aufruf:** `readIR()` in jedem Zyklus der Teensy-Hauptschleife — bewacht von `gIR` (Budget 2500 µs, gemessen ≈ 260 µs), also nicht gedrosselt, aber abschaltbar.
- **Taktik:** `IR_Angle`, `IR_Distance` und `giveHasBall()` sind die Basis für Ballverfolgung und Orbit; daraus baut `systemlib` die `Ball_Position` im Feld-Koordinatensystem.
- **Zusammenspiel:** Der Ballwinkel wird mit `BNO_OrbitDir` (Heading vom ESP32, siehe [BNO055](bno055.md)) ins Feld-KS gedreht.

## Hardware

Der Ring ist eine Eigenentwicklung (externes Repo `libraries/teensy-40/ir-ring`, Autor Rafael Günther) und trägt:

- **16 IR-Empfänger** rundum — daraus berechnet die Firmware Ballwinkel und Ballstärke
- **8 TSSP-Empfänger** — separat auslesbar über `read_tssp`
- Hardware-Versionen `v1_0` / `v1_1` (im Treiber abfragbar)
- Auslesbare **Firmware-Version**

## Anbindung: `bus-interface`

Der Treiber kapselt den Buszugriff über `bus-interface/i2c_interface.h`:

```cpp
I2C_bus i2cIR(I2C_IR);
Device_handle ir_ring_handle = { i2cIR, I2C_target{IR_ADDRESS} };
```

`systemlib` legt daraus das Objekt `ir_ring` an und liest es in `readIR()` — bewacht durch `gIR` (SensorGuard, Budget `SG_BUDGET_IR_US` = 2500 µs). Gemessen liegt der Lesezugriff bei **≈ 260 µs pro Zyklus**.

## Lesen: `read_ball()` in einer Transaktion

Die zentrale Lesefunktion ist `read_ball(angle, distance)`: **ein einziger I2C-Blocktransfer**, der die Register 0x11–0x14 in einer Transaktion holt. Winkel und Distanz gehören dadurch zwingend zu einem gemeinsamen Messzeitpunkt — keinsplitting über zwei Zugriffe, die auseinanderlaufen könnten.

### Rohdaten → Feldwerte

!!! warning "Rohdaten-Pfad deaktiviert"
    Der direkte Ausgabepfad der Rohdaten ist im Code per `#if false` deaktiviert; gelesen wird trotzdem (für Winkel, Distanz und `hasBall`).

Ist `IR_rawDistance > IR_BALL_SEEN_RAW` (25), wird der Ball gesehen:

- `IR_Angle = AMap(IR_rawAngle + BNO_OrbitDir)` — der Ballwinkel wird mit dem BNO-Heading ins **Feld-Koordinatensystem** gedreht
- `IR_Distance = xAusY(IR_rawDistance − 25)` — Umrechnung des Rohwerts in Millimeter, siehe unten

Die Ballposition im Feld-KS entsteht aus eigener Position + Ballwinkel/-distanz (`PDS_BALL_ANGLE_SIGN = 1.0`, `PDS_BALL_DIST_TO_CM = 0.1`, Distanz in mm):

```cpp
Ball_Position.X = Position.X − IR_Distance·0.1·sin(IR_Angle);
Ball_Position.Y = Position.Y + IR_Distance·0.1·cos(IR_Angle);
```

## Distanz-Umrechnung: `xAusY` / Lookup-Table

Der Rohwert des IR-Rings ist **keine Distanz**. Die Umrechnung basiert auf einer gemessenen Kurve

```
yVonX(x) = 467.19·exp(−0.0136558·x) + 833.60·exp(−0.00260057·x)
```

und deren numerischer Umkehrung `xAusY(y)`:

| Bereich | Weg |
|---|---|
| `y > 53` | Suche in `ballLut[1302]` — wird einmalig von `buildBallLut()` per Bisektion (~1300 Halbierungen) aufgebaut |
| `1 < y ≤ 53` | geschlossene Lösung `logf(164.14 / y) · 943.4` |
| sonst | 0 |

## `giveHasBall()`

Drei Bedingungen müssen gleichzeitig erfüllt sein:

1. `IR_rawDistance > 25` — Ball überhaupt im Sichtbereich
2. `|AMap(IR_rawAngle)| < HAS_BALL_ANGLE` (10°) — Ball vorne
3. `IR_Distance < IR_DISTANCE_SCHWELLE` (100 mm) — Ball nah genug

## API des Treibers (Auszug)

| Funktion | Zweck |
|---|---|
| `read_ball(angle, distance)` | Blocktransfer Register 0x11–0x14 (Winkel + Distanz) |
| `read_tssp` | Auslesen der 8 TSSP-Empfänger |
| `write/read/save/load/reset_calibration` | Kalibrierung je Sensor (Offset/Gain) |
| `ball_visibility_threshold` | Sichtbarkeitsschwelle konfigurieren |
| `sensor_power_supply` | Versorgung IR-A / IR-B / TSSP steuern |
| `read_user_input` | Benutzereingabe des Moduls |
| Firmware-Version | auslesbar |

!!! note "Kalibrierung"
    Der Ring erlaubt Offset/Gain je Sensor, inklusive Speichern/Laden im nichtflüchtigen Speicher des Moduls. Nach Hardware-Änderungen oder Alterung lohnt eine Neukalibrierung.
