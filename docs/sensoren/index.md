# Sensoren — Übersicht

Jeder Sensor hat eine eigene Seite: Hardware, Bus/Pins, wie `systemlib` ihn initialisiert und zyklisch liest, seine API und die Stolperfallen. Grundlage ist ausschließlich der Code am `HEAD` von [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) und [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code).

<div class="grid cards" markdown>

-   :material-soccer:{ .lg .middle } **[IR-Ring](ir-ring.md)**

    ---

    16 IR-Empfänger + 8 TSSP: Ballwinkel und -distanz, LUT-Umrechnung, `giveHasBall`

-   :material-chip:{ .lg .middle } **[ADC108S102](adc.md)**

    ---

    7 SPI-ADCs: 6 Linien-ADCs + Motor-ADC (Ströme/Drehzahlen), Pipelining

-   :material-radar:{ .lg .middle } **[LineDetector](line-detector.md)**

    ---

    48 Linien-Sensoren: adaptive Schwellen, Fluchtrichtung, STUCK-Erkennung

-   :material-memory:{ .lg .middle } **[I/O-Expander (TCA9534)](io-expander.md)**

    ---

    5 Instanzen: Motor-Enable/DIR, Power-Schienen, SwitchBoard-Schalter

-   :material-toggle-switch:{ .lg .middle } **[Schalter & Taster](buttons.md)**

    ---

    SwitchBoard IC1/IC2, fancyBTN (Doppelklick/Longpress), Start/RCJ, Kill

-   :material-battery:{ .lg .middle } **[INA219](ina219.md)**

    ---

    Strom/Spannung Akku, Motor, Dribbler; Energy in Wh

-   :material-sonar:{ .lg .middle } **[SRF08](srf08.md)**

    ---

    Ultraschall, non-blocking + Median/EMA-Filter (aktuell deaktiviert)

-   :material-camera:{ .lg .middle } **[Kameras (OpenMV)](cam.md)**

    ---

    Cam1/Cam2 über UART: Tor-Bearing in Feldkoordinaten

-   :material-mouse:{ .lg .middle } **[PMW3389 Flow-Maus](pmw3389.md)**

    ---

    SPI-Maus über 74HC138-Decoder-Port 6 (nicht in systemlib eingebunden)

-   :material-compass:{ .lg .middle } **[BNO055](bno055.md)**

    ---

    IMU/Heading auf dem ESP32, IMU-Mode, Orbit-Direction

-   :material-radar:{ .lg .middle } **[Radar (XM125)](radar.md)**

    ---

    4× Banden-Distanz, RadarArray, XM125-Register-Maschine, Counts≠mm

-   :material-target:{ .lg .middle } **[Positionsfusion](fusion.md)**

    ---

    1D-Kalman je Achse: Odometrie führt, Radar korrigiert

-   :material-shield-check:{ .lg .middle } **[SensorGuard](sensorguard.md)**

    ---

    Zeitbudgets, Abschaltung nach 3 Fehlzügen, Retry mit Backoff

</div>

## Busse und Pins im Überblick (Teensy 4.0)

Pins und Buszuordnung stammen aus `lib/include/enum.h` bzw. `lib/include/params.h` im teensy_code-Repo.

### I2C

| Bus | Pins | Taktrate | Darauf hängt |
|---|---|---|---|
| `Wire` („ESP-Bus") | Teensy 18/19 (Jumper JP1/JP2) | – | **I2C-INTERCON**: der ESP32 sitzt hier als Master und liest seinen eigenen Sensorbus |
| `Wire1` („TNS-Bus") | SCL 16 / SDA 17 | `Wire1.setClock(1000000)` = **1 MHz** | IR-Ring (`I2C_IR`), SwitchBoard (`I2C_SW`), Main-Expander + INA219 (`I2C_MAIN`) |

### SPI

| Signal | Pin |
|---|---|
| MOSI / MISO / SCK | 11 / 12 / 13 |
| `SPI_TNS_CS` (Bottom) | 10 |
| `ADC108S102_Motor_CS` (Motor-ADC IC10) | 30 |
| 74HC138-Decoder `SPI2_DEC_A/B/C` | 31 / 32 / 33 |

Die Decoder-Adressen 0–5 schalten die Linien-ADCs 1–6 an, Adresse 6 die Flow-Maus, Adresse 7 keinen Baustein.

### PWM und Spezialpins

| Pin | Funktion |
|---|---|
| 2 | `MotorDR` (Dribbler) |
| 3 / 4 / 5 / 6 | `MotorVR` / `MotorHR` / `MotorHL` / `MotorVL` (PWM) |
| 9 | `KICKER_PORT` |
| 21 | `ROBO_ID` |
| 22 | `RGB` |
| 23 | `LIGHT_BARRIER` (`LDR_IN`) |

### UARTs

| Serial | Pins | Zweck |
|---|---|---|
| `Serial` | USB | Monitor |
| `Serial1` (`UART_DBG`) | 0/1 | Debug-INTERCON |
| `Serial2` (`UART_CAM1`) | 7/8 | Kamera 1 (OpenMV) |
| `Serial3` (`UART_DIO`) | 14/15 | DIO-Board |
| `Serial6` (`UART_SUBCPU`) | 24/25 | Sub-CPU |
| `Serial7` (`UART_CAM2`) | 28/29 | Kamera 2 (OpenMV) |

## Busse und Adressen (ESP32-S3)

- `Wire` (`I2C_BNO`, mit `I2C_BUS_HZ 1000000` = 1 MHz — das Datenblatt des BNO055 empfiehlt eigentlich 400 kHz, siehe `Zykluszeit_Analyse.md` im Repo): **BNO055** (0x28) und die vier **XM125**-Radar-Sensoren (0x52–0x55)
- Das **SwitchBoard** (0x26/0x27) hängt am gleichen Bus wie Radar und BNO — der ESP32 *kann* es mitlesen (`readSwitchboard()`), hat es aber per Default abgeschaltet (siehe [Schalter & Taster](buttons.md))
- Serielle `DataSync`-Strecke zum Teensy (siehe [Architektur](../architektur.md))

### I2C-Adressen gesamt

| Gerät | Adresse | Bus | Board |
|---|---|---|---|
| IR-Ring | 0x0A | Wire1 | Teensy |
| INA219 Akku („Main") | 0x40, Shunt 25 A / 5 mΩ | Wire1 | Teensy |
| INA219 Motor (VMOT) | 0x41, Shunt 20 A / 5 mΩ | Wire1 | Teensy |
| INA219 Dribbler | 0x45 (**wird noch nicht ausgelesen**) | Wire1 | Teensy |
| TCA9534 „Motor12_EXP" (IC9) | 0x22 | Wire1 | Teensy |
| TCA9534 „Motor34_EXP" (IC7) | 0x20 | Wire1 | Teensy |
| TCA9534 „Power_EXP" (IC8) | 0x23 | Wire1 | Teensy |
| TCA9534 SwitchBoard IC1 (Schalter) | 0x26 | Wire1 | Teensy |
| TCA9534 SwitchBoard IC2 (Taster) | 0x27 | Wire1 | Teensy |
| BNO055 | 0x28 | Wire | ESP32 |
| XM125 vorne (`RadarVo`) | 0x55 | Wire | ESP32 |
| XM125 rechts (`RadarRe`) | 0x54 | Wire | ESP32 |
| XM125 hinten (`RadarHi`) | 0x53 | Wire | ESP32 |
| XM125 links (`RadarLi`) | 0x52 | Wire | ESP32 |
