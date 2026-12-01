# SensorGuard

Der SensorGuard ist das **Zeitbudget- und Ausfallsystem** für alle Sensoren. Idee: Ein blockierender oder defekter Sensor darf niemals den ganzen Zyklus oder andere Sensoren lahmlegen. Jeder Sensor bekommt ein Mikrosekunden-Budget; überschreitet er es wiederholt, wird **nur er** abgeschaltet.

- Board: beide (Teensy *und* ESP32, gleiche Bibliothek)
- Treiber: [lib/SensorGuard](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code/-/tree/HEAD/lib/SensorGuard) im esp32_code-Repo (identisch im teensy_code)

## Verwendung im Hauptprogramm

- **Ort im Zyklus:** Jeder Sensorlese-Block ist in `begin()/end()/endCycle()` eingeschlossen; am Ende jedes Zyklus bewertet der Hub den Gesamtverbrauch gegen `CYCLE_WARN_US` (10 ms).
- **Wirkung:** Nach 3 Fehlzügen verschwindet der Sensor aus der Maske; die Taktik sieht das über `sensorMask` (PDS-Kanal 27) bzw. `sensorMaskEsp` (Kanal 28).
- **Spielbetrieb:** Mit `setSensorProbes(false)` bleibt ein Ausfall im Spiel endgültig — keine Retry-Versuche mehr auf dem Bus.

## Mechanismus

Ein Sensorentreiber umschließt seinen Leseblock:

```cpp
gIR.begin();            // Budget-Uhr startet
... lesen ...
gIR.end(allow);         // Zeit verbrauchen? Alles gut?
gIR.endCycle();         // Zyklusende: Auswertung
```

| Baustein | Bedeutung |
|---|---|
| `begin()` / `end(allow)` | stoppt die Budget-Uhr; `allow` = „durfte gelesen werden" |
| `endCycle()` | wertet den Zyklus aus: Verbrauch, Fehler, Retry-Timer |
| `CYCLE_WARN_US` | **10 000 µs** — Warnschwelle für den **gesamten** Zyklus (Hub) |

### Abschaltung und Wiederanlauf

- **3 Fehlzyklen in Folge** → der Verursacher wird aus der Sensor-Maske genommen (nur er, nicht der ganze Bus).
- Der Wiederanlauf geschieht nach `SG_RETRY_MS` = **2000 ms**, verdoppelt sich bei jedem weiteren Fehlschlag bis `SG_RETRY_MAX_MS` = **30 000 ms** (exponentiell).
- Im Spiel kann die Suche nach toten Sensoren **ganz gesperrt** werden: `setSensorProbes(false)` bzw. `setProbesAllowed(false)` — damit verursacht ein kaputter Sensor auch keinen Retry-Verkehr auf dem Bus mehr.
- Die letzten gültigen Daten bleiben stehen (Cache), bis der Sensor wieder hochkommt.

## Zeitbudgets

Budgets je Sensor in Mikrosekunden:

| Board | Sensor | Budget | Guard | Status-Bit |
|---|---|---|---|---|
| Teensy | IR-Ring | 2500 | `gIR` | `SB_T_IR` = 0 |
| Teensy | Linien-ADC/LineDetector | 2500 | `gLine` | `SB_T_LINE` = 1 |
| Teensy | I/O-Expander | 2500 | `gExp` | `SB_T_EXP` = 2 |
| Teensy | INA219 | 4000 | `gIna` | `SB_T_INA` = 3 |
| ESP32 | Radar (je Sensor) | 3000 | je XM125 | `SB_ESP_RADAR0…3` = 0…3 |
| ESP32 | BNO055 | 3000 | `gBNO` | `SB_ESP_BNO` = 4 |
| ESP32 | SwitchBoard | 3000 | `gSW` | `SB_ESP_SWITCH` = 5 |
| ESP32 | ESP-NOW-Link | 4000 | `gLink` | `SB_ESP_LINK` = 6 |

## Masken in der DataSync

Die aktuellen Ausfälle werden an den jeweils anderen Controller gemeldet:

| Maske | Kanal | Quelle |
|---|---|---|
| `sensorMask` | PDS-Kanal **27** | Teensy → ESP32 (Bit 0–3 = Teensy-Sensoren) |
| `sensorMaskEsp` | PDS-Kanal **28** | ESP32 → Teensy (Bit 0–6 = ESP-Sensoren + Link) |

Der Teensy blendet damit z. B. eine verlorene Radar-Achse in der [Positionsfusion](fusion.md) aus — der ESP32 sieht die Teensy-Maske und weiß, welche Radar-Sensoren überhaupt noch leben.

## Stolperfallen

- **Budgets sind kein Timeout-Mechanismus** — ein blockierender I2C-Call wird nicht unterbrochen, sondern *danach* bewertet. Die Busse sind deshalb zusätzlich über Lib-Timeouts geschützt.
- **Cache-Verhalten:** Nach der Abschaltung liefert der Treiber die **letzten gültigen** Werte weiter — die Taktik sieht keinen Sprung auf 0. Deshalb zusätzlich die Masken beachten.
- Der 74HC138-Decoder-Port 7 schaltet **keinen** Baustein an — er wird benutzt, um die Maus NICHT anzusprechen (siehe [PMW3389](pmw3389.md)).

## Weiterlesen

- Mechanische Wirkung im Zyklus: [Architektur — SensorGuard](../architektur.md#sensorguard-zeitbudgets-statt-blockaden)
- Einzelne Sensoren mit ihren Guards: [BNO055](bno055.md), [Radar](radar.md), [IR-Ring](ir-ring.md), [ADC + Linien](adc.md), [LineDetector](line-detector.md)
