# Sensor-Bibliotheken und ihre Anbindung

Dieses Kapitel geht Bibliothek für Bibliothek durch: **welche Hardware dranhängt, über welchen Bus, mit welchen Pins/Adressen, wie `systemlib` sie initialisiert und zyklisch liest** und welche API die Taktik benutzt. Grundlage ist ausschließlich der Code am `HEAD` von [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) und [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) (`lib/include/enum.h`, `lib/include/params.h` und die einzelnen `lib/<Name>/`-Ordner).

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
- Das **SwitchBoard** (0x26/0x27) hängt am gleichen Bus wie Radar und BNO — der ESP32 *kann* es mitlesen (`readSwitchboard()`), hat es aber per Default abgeschaltet (siehe [Schalter und Taster](#schalter-taster-startrcj-switchboard-fancybtn))
- Serielle `DataSync`-Strecke zum Teensy (siehe [Architektur](architektur.md))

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

## IR-Ring (`lib/IR/ir_ring.h`)

### Hardware und Bus

Der IR-Ring ist eine Eigenentwicklung (externes Repo `libraries/teensy-40/ir-ring`, Autor Rafael Günther) und hängt am TNS-Bus (`Wire1`, 1 MHz), Adresse 0x0A. Er trägt **16 IR-Empfänger plus 8 TSSP-Empfänger**, existiert in den Hardware-Versionen `v1_0`/`v1_1`, und die Firmware-Version ist auslesbar.

Die Anbindung läuft über `bus-interface/i2c_interface.h`:

```cpp
I2C_bus i2cIR(I2C_IR);
Device_handle ir_ring_handle = { i2cIR, I2C_target{IR_ADDRESS} };
```

### Anbindung in `systemlib`

`systemlib` legt ein `ir_ring`-Objekt an und liest es in `readIR()` — bewacht durch `gIR` (SensorGuard-Budget `SG_BUDGET_IR_US` = 2500 µs). Die zentrale Lesefunktion ist `read_ball(angle, distance)`: **ein einziger I2C-Blocktransfer**, der die Register 0x11–0x14 in einer Transaktion holt (Winkel und Distanz gehören also zwingend zusammen).

### Rohdaten → Feldwerte

!!! warning "Rohdaten-Pfad deaktiviert"
    Der direkte Ausgabepfad der Rohdaten ist im Code per `#if false` deaktiviert; gelesen wird trotzdem (für Winkel, Distanz und `hasBall`).

- Ist `IR_rawDistance > IR_BALL_SEEN_RAW` (25), wird der Ball gesehen:
  - `IR_Angle = AMap(IR_rawAngle + BNO_OrbitDir)` — der Ballwinkel wird mit dem BNO-Heading ins **Feld-Koordinatensystem** gedreht
  - `IR_Distance = xAusY(IR_rawDistance − 25)` — siehe unten
- Ballposition im Feld-KS (`PDS_BALL_ANGLE_SIGN = 1.0`, `PDS_BALL_DIST_TO_CM = 0.1`, Distanz in mm):

```cpp
Ball_Position.X = Position.X − IR_Distance·0.1·sin(IR_Angle);
Ball_Position.Y = Position.Y + IR_Distance·0.1·cos(IR_Angle);
```

### Distanz-Umrechnung: `xAusY` / Lookup-Table

Der Rohwert des IR-Rings ist keine Distanz. Die Umrechnung basiert auf einer Messkurve

```
yVonX(x) = 467.19·exp(−0.0136558·x) + 833.60·exp(−0.00260057·x)
```

und deren numerischer Umkehrung `xAusY(y)`:

- `y > 53` → Suche in `ballLut[1302]` (vom `buildBallLut()` per Bisektion, ~1300 Halbierungen, einmalig aufgebaut)
- `1 < y ≤ 53` → geschlossene Lösung `logf(164.14 / y) · 943.4`
- sonst → 0

**`giveHasBall()`** kombiniert drei Bedingungen: `IR_rawDistance > 25` **und** `|AMap(IR_rawAngle)| < HAS_BALL_ANGLE` (10°) **und** `IR_Distance < IR_DISTANCE_SCHWELLE` (100 mm).

### API des Treibers (Auszug)

- `read_ball(angle, distance)` — Blocktransfer, siehe oben
- `read_tssp` — Auslesen der 8 TSSP-Empfänger
- Kalibrierung je Sensor: Offset/Gain schreiben/lesen/speichern/laden/zurücksetzen (`write/read/save/load/reset_calibration`)
- `ball_visibility_threshold`, `sensor_power_supply` (IR-A/IR-B/TSSP), `read_user_input`, Firmware-Version auslesen

## ADC108S102 (`lib/ADC108S102`) — SPI-ADC

### Hardware und Anbindung

Der ADC108S102 ist ein 8-Kanal-SPI-ADC. Im Teensy-Code gibt es zwei Konstruktoren:

- **einfach:** nur ein CS-Pin — so ist der Motor-ADC IC10 an Pin 30 angeschlossen
- **mit Decoder:** 3 Decoder-Pins + Port — so hängen die **6 Linien-ADCs** am 74HC138 (Decoder-Adressen 0–5)

### Pipelining — `readBurst()`

Der ADC ist **gepipelined**: das Ergebnis von Frame *k* gehört zum Kanal, der in Frame *k−1* kommandiert wurde (`comandlist` 2048…16384). `readBurst()` liest deshalb die Kanäle 0–7 in fester Reihenfolge und legt die Spannungen als `raw_mV[k]` (0–3300 mV) ab. Einzelzugriffe in Kanalreihenfolge passen nur „zufällig" zur Zuordnung — der Codekommentar in `updateMotors()` warnt explizit davor.

- `SYS_LINE_ADC_BURST = 1` (Default): Linien-ADCs werden im Burst gelesen
- `SYS_MOTOR_ADC_INORDER = 0` (Default): der Motor-ADC nutzt Einzelzugriffe; Umstellung auf Burst **erst nach Prüfung** (CheckSystems, Stufe 12 = `'m'`)

### Motor-ADC (IC10): Kanäle und Skalierung

Die Kanäle 0–7 messen an den vier Maxon-ESCON-Reglern Strom (`*_CUR`) und Drehzahl (`*_RPM`), je Rad zwei Kanäle (AO1/AO2; AO1 = Strom, AO2 = Drehzahl — mit CheckSystems `'m'` nachzuprüfen):

| Kanal | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Bedeutung | VR_CUR | VR_RPM | HR_CUR | HR_RPM | HL_CUR | HL_RPM | VL_CUR | VL_RPM |

`scaleMotorRpm()`/`scaleMotorCur()` (statisch) rechnen mV in Drehzahl bzw. Strom. **Verkabelung:** MO1 = VR, MO2 = HR, MO3 = HL, MO4 = VL (bestätigt 30.10.26).

In `updateMotors()` landen die Werte in `MoData*.Speed_real` und `MoData*.Current` — **das sind die gemessenen Drehzahlen**, die der Teensy per `DataSync` (`Motor_SpeedVL/VR/HL/HR`) an den ESP32 schickt, wo sie in die Positionsfusion eingehen (siehe unten).

## LineDetector (`lib/LineDetector`)

### Idee

`LineDetector.h` ist **hardwareunabhängig** (auf dem PC testbar: `tools/line_test`, Doku im Repo als `LineDetector.md`) und verarbeitet **48 Sensorwerte**. Statt fester Schwellen arbeitet er mit **dynamischen Schwellen**: Beim Start wird angenommen, dass keine Linie da ist — der Boden wird gemessen.

- **Start-Kalibrierung:** `LINE_INIT_MS` = 300 ms **und** mindestens 20 Samples, um Bodenlinie und Rauschen je Sensor zu lernen
- **Mindestkontrast:** `max(LINE_MIN_CONTRAST_MV = 200 mV, LINE_NOISE_K = 6 × gemessenes Rauschen)`
- **Hysterese:** `FRAC_ON = 0.55` / `FRAC_OFF = 0.40`, Debounce 2/2 Zyklen
- **Boden-Adaption:** Anheben langsam (`TAU_UP = 2.0 s`), Absenken schnell (`TAU_DOWN = 0.2 s`), verdächtige Werte nach `SUSPECT = 8 s`
- **Peak-Gedächtnis:** Attack 0.02 s, Decay 60 s — ein kurz gesehener Peak bleibt lange als Obergrenze
- **STUCK-Erkennung:** 3 s lang ein einzelner Sensor ohne Nachbarn → Boden wird neu gelernt
- **MASS-Wechsel:** ≥ `LINE_MASS_COUNT` = 36 von 48 Sensoren „aktiv" → Untergrundwechsel

### Geometrie und Ausgabe

- `FRONT_CHORD = 0.855`; die vorn eingedellten Sensoren 46, 47, 0, 1, 2 sprechen erst ab Tiefe ≈ 0.07 an
- `LINE_ANGLE_TO_LINE = 1` — der Winkel zeigt **zur Linie**, die Fluchtrichtung ist also +180°
- Ergebnis: `LineResult { angle (±180°, 0 = vorne, im Uhrzeigersinn), depth (0 = Berührung, 0.5 = Mitte, 1 = hinter dem gegenüberliegenden Rand), present, count }`

### Anbindung in `systemlib`

```cpp
int  line_array[48];        // Spannungen der 48 Sensoren (mV)
bool line_bool_array[48];   // entprellte Ein/Aus-Werte
LineDetector lineDet;
```

Der Teensy liest die sechs Linien-ADCs (Burst, siehe ADC108S102) und legt die 48 Werte in `line_array` ab. `updateLine()` (SensorGuard-Budget 2500 µs) ruft `lineDet.update(line_array, nowUs)`; **ohne neue ADC-Daten wird keine Linie gemeldet**. Die API der Taktik:

| Funktion | Bedeutung |
|---|---|
| `giveLineAngle()` | Winkel zur Linie (±180°) |
| `giveLineDepth()` | Tiefe 0…1 |
| `giveLinePresent()` | Linie aktuell gesehen |
| `giveLineCalibrated()` | Start-Kalibrierung abgeschlossen |
| `resetLineCalibration(keepPeak = true)` | Boden neu lernen (z. B. nach Untergrundwechsel) |

`line_bool_array` (entprellt) und `LineSensorSchwelle[48]` dienen als Richtwerte für das Weltbild der Taktik.

## TCA9534DW (`lib/TCA9534DW`) — I/O-Expander

### Treiber und Instanzen

Der Treiber ist bewusst minimal: `TCA9534DW(TwoWire*, address)` mit `setup(...)` (Richtung je Pin), `write`/`writePin`, `read`/`readPin`, `getPinState`. In `systemlib.cpp` gibt es **fünf Instanzen**:

| Instanz | IC | Adresse | Belegung |
|---|---|---|---|
| `Motor12_EXP` | IC9 | 0x22 | Bits 0–7: ESCON-Leitungen VR/HR/DR (siehe `updateMotors()`) |
| `Motor34_EXP` | IC7 | 0x20 | Bits 8–15: ESCON HL/VL, dazu `MAIN_SWITCH1` (Bit 14) und `MAIN_BUTTON1` (Bit 15) |
| `Power_EXP` | IC8 | 0x23 | Versorgungs-Freigaben |
| `SW_EXP` | IC1 (SwitchBoard) | 0x26 | Schalter + Start + RCJ |
| `Button_EXP` | IC2 (SwitchBoard) | 0x27 | Taster + RCJ-Out |

### Init-Reihenfolge: Ausgang VOR Richtung

!!! danger "Wichtig"
    Nach dem Einschalten liest das Ausgangsregister 0xFF. **Zuerst `write(0x00)`, dann `setup(false)`** — sonst zöge ein `setup()` zuerst alle ESCON-Freigaben HIGH und die Motorregler würden freigegeben.

```cpp
Motor12_EXP.write(0x00);   Motor12_EXP.setup(false);
Motor34_EXP.write(0x00);   Motor34_EXP.setup(false,false,false,false,false,false,true,true);
                           // P6/P7 = MAIN_SWITCH1 / MAIN_BUTTON1 (Eingänge)
Power_EXP.write(POWER_EXP_RUN);  Power_EXP.setup(false);
```

Danach die Power-Freigaben als Einzelfunktionen:

| Funktion | Bit (IC8) | Polarität |
|---|---|---|
| `enableVMOT()` | `VMOT_EN` (1) | High aktiv |
| `enableVDRIB()` | `VDRIB_EN` (0) | High aktiv |
| `enableLINE()` | `LINE_EN` (3) | High aktiv |
| `enableLIGHTBARRIER()` | `LIGHT_BARRIER_EN` (2) | **low aktiv** |
| `enableI2C()` | `I2C_INTERCON_3V3_EN` (5) | **low aktiv** |

`POWER_EXP_RUN = (1<<VDRIB_EN) | (1<<VMOT_EN) | (1<<LIGHT_BARRIER_EN) | (1<<LINE_EN)` — die Startkonfiguration des Power-Expanders.

## Schalter, Taster, Start/RCJ (SwitchBoard + fancyBTN)

### Pin-Belegung

Am SwitchBoard hängen zwei TCA9534 (reine Eingänge, Power-Up-Default):

| IC1 = `SW_EXP` (0x26) | | IC2 = `Button_EXP` (0x27) | |
|---|---|---|---|
| P0…P4 | SW5…SW1 (`swPin(4…0)` → `SWI[0…4]`) | P0…P4 | BTN1…BTN5 (`btnPin(0…4)`, je ein `fancyBTN`) |
| P5 | **Start** (`startSwitch = !swPin(5)` — low aktiv) | P5 | **RCJ** (`RCJ = btnPin(5)`) |
| P6 | RCJ-Disable (`RCJ_Disable = swPin(6)`) | P6 | RCJ-Out2 |
| P7 | RCJ erkannt (`RCJ_present = swPin(7)`) | P7 | PX2_DIO |

Dazu am Main-Board: `MAIN_SWITCH1` (Bit 14) und `MAIN_BUTTON1` (Bit 15) am IC7.

### Lesen: `readExpanders()`

- Die I2C-Lesezugriffe werden auf **`EXP_READ_PERIOD_MS` = 50 ms** gedrosselt (Schalter/Taster ändern sich nur durch Menschenhand); die Rohtableben liegen im Cache (`swByte`, `btnByte`).
- Der Block ist mit `gExp` (SensorGuard, Budget 2500 µs) bewacht; wenn er nicht darf, bleiben die letzten Bytes stehen.
- **`fancyBTN.update(...)` läuft dagegen in jedem Zyklus** — sonst bliebe z. B. `fancy_CLICKED` 50 ms stehen und würde in vielen Loop-Durchläufen als neuer Klick fehlinterpretiert.
- `swValid` zeigt an, ob die Schalterdaten belastbar sind (bei `SYS_SWITCHBOARD_ON_ESP` zusätzlich: `datasync.isConnected()`).

### fancyBTN: Entprellen und Klicks

`lib/fancyBTN/fancyBTN.h` ist ein winziger Taster-Parser: `update(bool pressed)` pro Zyklus, `getStatusCode()` liefert den Zustand. Die Instanzierung in `systemlib.cpp` leitet die Schwellen aus der 50-ms-Leseperiode ab:

| Parameter | Wert im Code | Bedeutung |
|---|---|---|
| `sensitivity` | `BTN_DOUBLE_WINDOW_MS / 2` = 200 | Einheit 2 ms → Doppelklick-Fenster `BTN_DOUBLE_WINDOW_MS` = 400 ms |
| `longPressTime` | `BTN_LONG_PRESS_MS / 500` = 2 | Einheit 0,5 s → langer Druck `BTN_LONG_PRESS_MS` = 1000 ms |
| `debounceTime` | `BTN_DEBOUNCE_MS` = 40 | Entprellung, knapp unter einer Leseperiode (50 ms) |

Statuscodes (`fancyBTNStatusCode`): 0 `NOT_PRESSED`, 1 `NEW_PRESSED`, 2 `PRESSED`, 3 `NEW_RELEASED`, 4 `fancy_CLICKED`, 5 `fancy_DOUBLE_CLICK`, 6 `fancy_LONG_PRESS`. Die Werte aller fünf Taster stehen in `fancyBTNstates[5]`.

### Start-Logik: `giveStart()`

```
RCJ_present  →  Start = RCJ && !RCJ_Disable     (RCJ-Jury-Start, abschaltbar)
sonst       →  Start = startSwitch              (physischer Schalter, low aktiv)
```

### Kill-Schalter und Failsafe

- `updateMotors()` liest den Kill-Schalter aus dem `readExpanders()`-Cache (`giveExpander(0, 3)`) — kein zusätzlicher I2C-Zugriff im Motoren-Zyklus.
- `SW_FAILSAFE_KILL = 1`: solange `swValid == false` (ESP-Link weg oder SwitchBoard nicht lesbar), werden **alle Motoren gestoppt** (`Enable = false`, `Break = true`). Das ist der unabhängige Schutz neben dem SensorGuard.

### Auf dem ESP32 (optional)

`readSwitchboard()` kann die beiden Expander am ESP-Bus lesen (`SW_READ_PERIOD_MS`-Drossel, `gSW`-Guard, Fehlerzähler bis `SW_FAIL_LIMIT`) und verpackt das Ergebnis in ein `DataSync`-Feld:

```
SW_Bits = swByte | (btnByte << 8) | (valid << 16)
```

Der Teensy entpackt genau diese Bytes, wenn `SYS_SWITCHBOARD_ON_ESP = 1`. **Default ist aber `SYS_EN_SWITCHBOARD = 0` auf dem ESP32** und `SYS_SWITCHBOARD_ON_ESP = 0` auf dem Teensy — das SwitchBoard wird also standardmäßig direkt vom Teensy gelesen.

## INA219 (`lib/INA219`) — Strom/Spannung

- Bibliothek von Rob Tillaart (v0.3.1), `begin(Wire1)` am TNS-Bus
- **Main 0x40:** Akku, `setMaxCurrentShunt(25, 0.005)` (25 A, 5 mΩ)
- **Motor 0x41:** VMOT, `setMaxCurrentShunt(20, 0.005)`
- **Dribbler 0x45:** vorhanden, wird aber noch nicht ausgelesen
- `giveMotorCurrent()` glättet über **6 Messungen** (`INA_filter[6]`); außerdem `giveMainVoltage()/giveMainCurrent()/giveMotorVoltage()`
- `Energy` akkumuliert den Verbrauch in Wh, Rücksetzbar über `Energy_reset`
- Guard `gIna`, Budget 4000 µs; die Werte werden im Test-Modus auf 10 Hz gedrosselt (`timer.power`), im Spiel läuft der Akkuwert mit 10 Hz

## SRF08 (`lib/SRF08`) — Ultraschall (derzeit deaktiviert)

Der Treiber ist ausgereift, aber **`readUS()` ist in `systemlib` auskommentiert — alle `giveUS_*()` liefern 0**:

- **Nicht-blockierende Zustandsmaschine** (`UNINITIALIZED`/`IDLE`/`RANGING` + `elapsedMillis`): Messung anstoßen, Ergebnis später abholen — kein Warten im Zyklus
- **Filterpipeline:** Bereichsvalidierung (3–600 cm) → Jump-Guard (40 cm) → Median (Fenster 5) → EMA (α = 0.30)
- `SRF08_ADDR`-Makro: Aufdruck 0xE0 (8-bit) → 0x70 (7-bit)
- Range-Presets 1M…6M (Register 24…139, 43 mm·reg + 43 mm), Gain-Presets 0…31, `BUSY = 0xFF`
- `changeI2CAddress()` nur, wenn **genau ein** Sensor am Bus hängt

## Cam (`lib/Cam`) — OpenMV-Kameras

- Zwei Instanzen: **Cam1** an `UART_CAM1` (Serial2, Teensy 7/8), **Cam2** an `UART_CAM2` (Serial7, Teensy 28/29); `init(HardwareSerial&, 115200)`
- Liest Zeilen der OpenMV (Puffer `LINE_BUF` = 96 Zeichen)
- Liefert das **Tor-Bearing im Feld-Koordinatensystem** (±180°): `angle_field = cam + imu` bzw. `imu − cam` je nach `setSign()`; im `systemlib`-Init steht `Cam1.setSign(false); Cam2.setSign(false)`
- `Update(headingDeg)` wird in `readSensors()` mit dem BNO-Heading aufgerufen (`Cam1.Update(BNO_OrbitDir)`, < 1 µs)
- API: `give_Angle()` (Feldwinkel), `give_Angle_Cam()` (Kamerawinkel), `give_BlobH()`, `isValid(maxAgeMs = 200)`; in der Taktik als `giveCam1Angle()/giveCam2Angle()`

## PMW3389 (`lib/PMW3389`) — optische Flow-Maus (nicht verdrahtet)

- Treiber (Sunjun Kim, LGPL) für die optische-Flow-Maus über SPI mit CS; `PMW3389(spi, csPin)`, `begin()`, `setCPI()` (Default 800)
- `readBurst()` (Motion-Burst-Register 0x50) liefert `PMW3389_DATA { isMotion, isOnSurface, dx, dy, SQUAL, rawDataSum, max/minRawData, shutter }` — `dx/dy` in Counts (CPI · Count = Inch)
- **Achtung:** Die Bibliothek liegt im Repo und laut `enum.h`-Kommentar hängt die Maus an Decoder-Adresse 6 — **aber `systemlib.h` bindet sie nicht ein**. Sie ist aktuell nicht in die Sensorverkabelung integriert.

## BNO055 (`lib/BNO055` auf dem ESP32)

### Hardware und Modus

- Instanz `BNO055 BNO(BNO_ADDRESS = 0x28, &I2C_BNO = Wire)`, Bus mit 1 MHz (`I2C_BUS_HZ`)
- `DEFAULT_OPR_MODE = OPR_MODE_IMU` — bewusst **nicht** NDOF: der ESP32 rechnet die Position selbst, der BNO liefert Heading (Sensor-Fusion-Algorithmus 5)
- Kalibrierdaten: `EEPROM_BNO_CALIB` (22 Bytes, nur mit `#ifdef CALIBRATION_ENABLED`)
- API: `init/reset`, `calibStatus`, `systemStatus` (`e_bnoSysStatus`), Quaternionen (`quaData*`), `acc/mag/gyr*`, `eulHeading/Roll/Pitch`

### Lesen: `readBNO()`

- Bewacht durch `gBNO`; wenn der Guard abgeschaltet hat, bleibt der Sensor unberührt (`_bnoReady = false`)
- Der BNO055 kann später bereit sein als der ESP32: alle **500 ms** wird geprüft (Chip-ID über `REG_CHIP_ID`), bei Antwort `BNO.init()` (~50 ms)
- Die interne Fusion läuft mit 100 Hz — häufigeres Lesen liefert denselben Wert und blockiert den Bus (Clock-Stretching). Deshalb wird **höchstens alle `BNO_MIN_PERIOD_US` = 5000 µs** gelesen: `BNO_eulerZ = BNO.eulHeading()`
- `BNO_OrbitDir = AMap(BNO_eulerZ − BNO_calibration)`; `calibBNO()` setzt die Kalibrierung auf den aktuellen Heading — ausgelöst, wenn der Teensy das `BNO_Calib`-Flag in der `DataSync` setzt (wird nach 200 ms zurückgesetzt)

## RadarArray + XM125 (`lib/RadarArray`, `lib/XM125` auf dem ESP32)

### Vier Sensoren, eine Messrunde

| Index | Position | Adresse |
|---|---|---|
| `RadarVo` = 0 | vorne | 0x55 |
| `RadarRe` = 1 | rechts | 0x54 |
| `RadarHi` = 2 | hinten | 0x53 |
| `RadarLi` = 3 | links | 0x52 |

- `Radar.begin()` blockiert beim Start (pro Sensor bis ~2 s), `Radar.calib()` ~1 s je Sensor — `Radar.update()` **blockiert nie**
- Alle Sensoren messen **gleichzeitig**; die Messdauer fällt also einmal an, nicht pro Sensor
- Datensatz: `RadarData { Dist, DistRaw, Strenght, Peaks, isCon, Time }` — `Dist` ist der **alpha-beta-gefilterte Wert in Counts**, `DistRaw` der ungefilterte (für die Fusion), `Strenght` die Signalqualität des Peaks, `Time` der Zeitstempel (Alters-/Certainty-Abfall)
- Je Sensor ein eigener SensorGuard (`SB_ESP_RADAR0…3`); nach `RADAR_MAX_CONSEC_FAILURES` = 5 Fehlversuchen wird der Sensor als tot markiert, Wiederanlauf gedrosselt auf alle `RADAR_REINIT_INTERVAL_MS` = 500 ms
- API: `giveCon/giveAge/giveCount/giveSensor`, Index-Operator `Radar[RadarVo].Dist`

### XM125-Treiber: nicht-blockierende 3-Kommando-Maschine

`XM125Distance.h` steuert jeden Sensor mit drei Aufrufen durch:

1. `startMeasurement()` — 1 Schreibzugriff
2. `isMeasuring()` — treibt die Zustandsmaschine weiter (IDLE/RUNNING/SETTLING/READY/FAILED), max. 1 Lesezugriff
3. `getLastResult()` — liefert das zwischengespeicherte Ergebnis

Wichtige Konstanten: `XM125D_BUSY_SETTLE_US` 2000, `XM125D_PEAK_SETTLE_US` 5000, max. 10 Peaks (`setMaxPeaksToFetch`, systemlib: `RADAR_PEAKS_TO_FETCH = 1`), Register 0x0010 (Result) / 0x0011 (Peak-Distanz) / 0x001B (Strength), Config 0x0040–0x004C, Kommandos ab 0x0100 (1 = `APPLY_CONFIG_AND_CALIBRATE`, 2 = `MEASURE_DISTANCE`).

!!! danger "Counts, nicht Millimeter"
    Die angepasste XM125-Firmware kodiert die Peak-Distanz in **1 Byte „Counts" (0–255)**, **nicht** in mm — ein sauberer Umrechnungsfaktor ist nicht bekannt, es braucht eine Kalibriermessung. `getPeakDistanceReg()` liefert das ungekürzte 32-bit-Wort (dafür gibt es `XM125_WallCalibration.cpp`).

- `hardCalibration()` (blockierend, ~1–3 s: Neustart + Config + Kalibrierung)
- Kalibrier-Sketches im Repo: `XM125_Calib_Sensitivity`, `XM125_Calib_Alignment`, `XM125_Calib_Module`, `XM125_Calib_Crosstalk`, `XM125_WallCalibration`

### Tuning (params.h, esp32_code)

`START` 150 mm, `END` 2700 mm, `SIGNAL_QUALITY` 30000, `THRESHOLD_SENSITIVITY` 0, `MEASURE_TIMEOUT` 3000 ms, Profil 5, `RADAR_PEAKS_TO_FETCH` 1.

## Wo die Sensordaten landen: Positionsfusion auf dem ESP32

Die Position wird auf dem ESP32 aus **Odometrie + Radar** fusioniert und per `DataSync` an den Teensy gemeldet. Ablauf in `readSensors()`:

1. `datasync.update()` → eigene Position/Heading/Sensor_Mask; bei `BNO_Calib`-Flag `calibBNO()`
2. `readBNO()` → `readSwitchboard()` → `Radar.update()`
3. `Motor_SpeedVL/VR/HL/HR` aus der DataSync sind die **gemessenen Drehzahlen** (`Speed_real`) vom Teensy → `calculateFieldVelocityFromMotorRpm()` → Feldgeschwindigkeit
4. `calculatePosition(millis(), vx_field, vy_field, use_radar = true, use_odometry = true)`

`calculatePosition()` führt pro Achse einen **1D-Kalman-Filter**: Die Odometrie **führt** (Vorhersage `x += v·dt`), das Radar **korrigiert**. Eckpunkte:

- **Prozessrauschen** `Q = FUS_Q_BASE + (FUS_Q_SPEED·speed)² + (FUS_Q_ROT·omega)²` — bei schnellen Bewegungen/Drehungen traut der Filter der Odometrie weniger zu
- **Radar als Messung:** `R = (FUS_SIGMA_RADAR_CM / certainty)² · tiltFactor` (Neigung bis `FUS_MAX_TILT_DEG` = 25° macht die Messung bis Faktor 2,7 unschärfer); die Radar-Paarprüfung (`radarAxisMeasurements`, Summe muss der Feldspanne entsprechen, Blindbereich an der Wand, Torkorrektur) liefert 0–2 Messungen je Achse
- **Gate:** Abweichungen über `FUS_GATE_SIGMA` = 3σ werden ignoriert (Ausreißer/Mehrwegecho); stabil abweichende Werte über `FUS_REACQ_MS` = 300 ms (Hindernis-artig 1500 ms) setzen die Position neu (`FUS_REACQ_TOL_CM` = 4)
- **Latenzkompensation:** Ringpuffer `FUS_HIST_N` = 128 der Filterzustände; Radar-Korrekturen werden um `FUS_RADAR_LATENCY_MS` = 30 ms in die Historie nachgetragen; Motor-Lag `FUS_MOTOR_LAG_MS` = 20 ms plus Messalter
- **Totzeit:** `motorSampleUs` wird auf dem ESP **nirgends gesetzt** — die Totzeitkompensation ist im Code bewusst inaktiv (Kommentar im Code)
- **Validität:** σ ≤ `FUS_VALID_SIGMA` (5) → Achse gültig; σ > `FUS_LOST_SIGMA` (40) → `Position = −1` (verloren); `Certainty = 1/(1 + 0.3·max(σx, σy))`
- Sonstiges: `ODO_SCALE_X/Y` 0.860, Sprungbegrenzung `MAX_JUMP_CM` 20 (Certainty × 0.2), Startposition 90/120 cm, `Sensor_Mask` bekommt zusätzlich das BNO-Bit, wenn der BNO nicht bereit ist

## SensorGuard-Budgets

Siehe [Architektur](architektur.md#sensorguard-zeitbudgets-statt-blockaden) für den Mechanismus. Die Budgets je Sensor (µs):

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
