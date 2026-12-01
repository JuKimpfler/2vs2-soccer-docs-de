# ESP32-Sensoren

Die Sensoren auf dem **ESP32-S3** und wie `systemlib` sie liest. Bus-/Adress-Übersicht: [Sensor-Übersicht](index.md). Was mit den Werten passiert: [Positionsfusion](fusion.md).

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


