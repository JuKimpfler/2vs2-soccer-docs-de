# I/O-Expander (TCA9534DW)

Der TCA9534DW ist ein 8-Bit-I/O-Expander über I2C. Auf dem Teensy-Board hängen **fünf Stück** am TNS-Bus (`Wire1`): zwei für die Motor-ESCON-Leitungen, einer für Versorgungs-Freigaben und zwei auf dem SwitchBoard für Schalter/Taster.

- **Board:** Teensy 4.0 · **Bus:** `Wire1` · **Treiber:** `lib/TCA9534DW/TCA9534DW.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/TCA9534DW/TCA9534DW.h)

## Verwendung im Hauptprogramm

- **Schreiben (jeder Zyklus):** `updateMotors()` setzt die ESCON-Leitungen der vier Motoren neu (`Motor12_EXP.write(out & 0xFF)`, `Motor34_EXP.write(out >> 8)`).
- **Lesen (50 ms):** `readExpanders()` liest SwitchBoard + `MAIN_SWITCH1`/`MAIN_BUTTON1` gedrosselt; der Kill-Schalter kommt aus diesem Cache (`giveExpander(0, 3)`).
- **Einmalig (Init):** `Power_EXP` wird nur beim Start konfiguriert (`POWER_EXP_RUN` + `enableVMOT()`/`enableVDRIB()`/`disableLIGHTBARRIER()`/`enableLINE()`/`enableI2C()`).

## Treiber-API

Der Treiber ist bewusst minimal:

| Funktion | Zweck |
|---|---|
| `TCA9534DW(TwoWire*, address)` | Konstruktor (Bus + Adresse) |
| `setup(...)` | Richtung je Pin setzen (Eingang/Ausgang, auch 8 Pins auf einmal) |
| `write(byte)` / `writePin(pin, value)` | Ausgänge schreiben |
| `read()` / `readPin(pin)` | Eingänge lesen |
| `getPinState(pin)` | zuletzt geschriebener/zugelesener Zustand |

## Die fünf Instanzen

| Instanz | IC | Adresse | Belegung |
|---|---|---|---|
| `Motor12_EXP` | IC9 | 0x22 | Bits 0–7: ESCON-Leitungen VL/HL/DR (siehe `updateMotors()`) |
| `Motor34_EXP` | IC7 | 0x20 | Bits 8–15: ESCON VR/HR, dazu `MAIN_SWITCH1` (Bit 14) und `MAIN_BUTTON1` (Bit 15) |
| `Power_EXP` | IC8 | 0x23 | Versorgungs-Freigaben (siehe unten) |
| `SW_EXP` | IC1 (SwitchBoard) | 0x26 | Schalter + Start + RCJ (siehe [Buttons/Schalter](buttons.md)) |
| `Button_EXP` | IC2 (SwitchBoard) | 0x27 | Taster + RCJ-Out |

## Init-Reihenfolge: Ausgang VOR Richtung

!!! danger "Kritisch — sonst laufen die ESCON-Regler an"
    Nach dem Einschalten liest das Ausgangsregister `0xFF`. **Zuerst `write(0x00)`, dann `setup(false)`** — sonst zöge ein `setup()` zuerst alle ESCON-Freigaben HIGH und die Motorregler würden sofort freigegeben.

```cpp
Motor12_EXP.write(0x00);   Motor12_EXP.setup(false);
Motor34_EXP.write(0x00);   Motor34_EXP.setup(false,false,false,false,false,false,true,true);
                           // P6/P7 = MAIN_SWITCH1 / MAIN_BUTTON1 (Eingänge)
Power_EXP.write(POWER_EXP_RUN);  Power_EXP.setup(false);
```

`enum.h` ordnet die ESCON-Module den Rädern zu: MO1 = VL, MO2 = HL, MO3 = VR, MO4 = HR. Die Motor-Bits sind `MotorVL` EN/DIR/STOP = 0/1/2, `MotorHL` = 3/4/5, `MotorDR` EN/DIR = 6/7, `MotorVR` = 8/9/10, `MotorHR` = 11/12/13; `MAIN_SWITCH1` = 14, `MAIN_BUTTON1` = 15. `updateMotors()` schreibt die Motor-Expander **jeden Zyklus** neu (`Motor12_EXP.write(out & 0xFF)`, `Motor34_EXP.write(out >> 8)`) — Bit 0–7 → IC9, Bit 8–15 → IC7.

## Power-Expander (IC8) — Versorgungs-Freigaben

| Funktion | Bit (IC8) | Polarität |
|---|---|---|
| `enableVMOT()` | `VMOT_EN` (1) | High aktiv |
| `enableVDRIB()` | `VDRIB_EN` (0) | High aktiv |
| `enableLINE()` | `LINE_EN` (3) | High aktiv |
| `enableLIGHTBARRIER()` | `LIGHT_BARRIER_EN` (2) | **low aktiv** |
| `enableI2C()` | `I2C_INTERCON_3V3_EN` (5) | **low aktiv** |

`POWER_EXP_RUN = (1<<VDRIB_EN) | (1<<VMOT_EN) | (1<<LIGHT_BARRIER_EN) | (1<<LINE_EN)` — die Startkonfiguration des Power-Expanders. Nach dem `setup(false)` ruft die `systemlib`-Init `enableVMOT()`, `enableVDRIB()`, `disableLIGHTBARRIER()`, `enableLINE()` und `enableI2C()` auf.

## Lese-Drosselung

Die SwitchBoard-Expander (IC1/IC2) werden nur alle `EXP_READ_PERIOD_MS` = 50 ms gelesen (siehe [Buttons/Schalter](buttons.md)); die Motor-Expander werden wie beschrieben jeden Zyklus geschrieben.
