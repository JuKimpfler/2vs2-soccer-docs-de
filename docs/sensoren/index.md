# Sensor-Bibliotheken und ihre Anbindung

Dieses Kapitel geht Bibliothek für Bibliothek durch: **welche Hardware dranhängt, über welchen Bus, mit welchen Pins/Adressen, wie `systemlib` sie initialisiert und zyklisch liest** und welche API die Taktik benutzt. Grundlage ist ausschließlich der Code am `HEAD` von [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) und [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) (`lib/include/enum.h`, `lib/include/params.h` und die einzelnen `lib/<Name>/`-Ordner).

<div class="grid cards" markdown>

-   :material-chip:{ .lg .middle } **[Teensy-Sensoren](teensy.md)**

    ---

    IR-Ring, ADC + LineDetector, I/O-Expander, Buttons/Start/RCJ, INA219, SRF08, Kameras, Flow-Maus

-   :material-radar:{ .lg .middle } **[ESP32-Sensoren](esp32.md)**

    ---

    BNO055 (IMU/Heading) und 4x XM125-Radar mit dem wartefreien `RadarArray`

-   :material-target:{ .lg .middle } **[Positionsfusion](fusion.md)**

    ---

    1D-Kalman je Achse: Odometrie führt, Radar korrigiert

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

Der Decoder-Adresse 0–5 schalten die Linien-ADCs 1–6 an, Adresse 6 die Flow-Maus, Adresse 7 keinen Baustein.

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
- Das **SwitchBoard** (0x26/0x27) hängt am gleichen Bus wie Radar und BNO — der ESP32 *kann* es mitlesen (`readSwitchboard()`), hat es aber per Default abgeschaltet (siehe [Schalter und Taster](teensy.md#schalter-taster-startrcj-switchboard-fancybtn))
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


## SensorGuard-Budgets
Siehe [Architektur](../architektur.md#sensorguard-zeitbudgets-statt-blockaden) für den Mechanismus. Die Budgets je Sensor (µs):

| Board | Sensor | Budget | Guard |
|---|---|---|---|
| Teensy | IR-Ring | 2500 | `gIR` → `SB_T_IR` |
| Teensy | Linien | 2500 | `gLine` → `SB_T_LINE` |
| Teensy | Expander | 2500 | `gExp` → `SB_T_EXP` |
| Teensy | INA219 | 4000 | `gIna` → `SB_T_INA` |
| ESP32 | Radar (je Sensor) | 3000 | `SB_ESP_RADAR0…3` |
| ESP32 | BNO055 | 3000 | `gBNO` → `SB_ESP_BNO` |
| ESP32 | SwitchBoard | 3000 | `gSW` → `SB_ESP_SWITCH` |
| ESP32 | ESP-NOW-Link | 4000 | `gLink` → `SB_ESP_LINK` |

3 Fehlzyklen in Folge → nur der Verursacher wird abgeschaltet; Wiederanlauf nach `SG_RETRY_MS` = 2000 ms, verdoppelnd bis `SG_RETRY_MAX_MS` = 30000 ms. Im Spiel lässt sich die Suche nach abgeschalteten Sensoren sperren (`setSensorProbes(false)` bzw. `setProbesAllowed(false)`). Die Masken landen in `sensorMask` (PDS-Kanal 27) und `sensorMaskEsp` (Kanal 28, aus der DataSync).

