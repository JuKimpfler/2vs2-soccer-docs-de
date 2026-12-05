# ADC108S102

Der ADC108S102 ist ein **8-Kanal-SPI-ADC** (10 Bit, 0–3300 mV). Auf dem Teensy-Board gibt es **sieben Instanzen**: sechs Linien-ADCs am 74HC138-Decoder und einen Motor-ADC (IC10) direkt am CS-Pin.

- **Board:** Teensy 4.0 · **Bus:** SPI (MOSI 11 / MISO 12 / SCK 13)
- **Treiber:** `lib/ADC108S102/ADC108S102.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/ADC108S102/ADC108S102.h)

## Verwendung im Hauptprogramm

- **Motor-ADC (IC10):** wird in `updateMotors()` in **jedem Zyklus** gelesen; `scaleMotorRpm()`/`scaleMotorCur()` füllen `MoData*.Speed_real` und `MoData*.Current` — die **gemessenen** Radwerte.
- **Linien-ADCs:** werden in `updateLine()` im Burst gelesen (`SYS_LINE_ADC_BURST = 1`) und füllen `line_array[48]` für den [LineDetector](line-detector.md).
- **Weitergabe:** `Motor_SpeedVL/VR/HL/HR` gehen per `DataSync` an den ESP32 und sind dort die Odometrie-Eingabe der [Positionsfusion](fusion.md); die Ströme dienen der Motorüberwachung.

## Zwei Anschluss-Varianten (Konstruktoren)

| Variante | Parameter | Verwendung |
|---|---|---|
| **einfach** | nur ein CS-Pin | Motor-ADC IC10 an Pin 30 (`ADC108S102_Motor_CS`) |
| **mit Decoder** | 3 Decoder-Pins + Port | 6 Linien-ADCs am **74HC138** (Decoder-Pins 31/32/33) |

Decoder-Adressen 0–5 schalten die Linien-ADCs 1–6 an, Adresse 6 die Flow-Maus (PMW3389, siehe [PMW3389](pmw3389.md)), Adresse 7 keinen Baustein.

## Pipelining — der wichtigste Stolperstein

!!! danger "Ergebnis-Frame ≠ Kommando-Frame"
    Der ADC ist **gepipelined**: Das Ergebnis von Frame *k* gehört zum Kanal, der in Frame *k−1* kommandiert wurde (`comandlist` 2048…16384). Ein Einzelzugriff „Kanal 3 lesen" liefert also nicht direkt Kanal 3.

`readBurst()` löst das sauber: Er liest die Kanäle 0–7 in **fester Reihenfolge** (8 Frames) und legt die Spannungen als `raw_mV[k]` (0–3300 mV) ab. Einzelzugriffe in Kanalreihenfolge passen nur „zufällig" zur Zuordnung — der Codekommentar in `updateMotors()` warnt explizit davor.

| Build-Flag | Default | Bedeutung |
|---|---|---|
| `SYS_LINE_ADC_BURST` | 1 | Linien-ADCs werden im Burst gelesen |
| `SYS_MOTOR_ADC_INORDER` | 0 | Motor-ADC nutzt Einzelzugriffe; Umstellung auf Burst **erst nach Prüfung** (CheckSystems, Stufe 12 = `'m'`) |

## Motor-ADC (IC10): Kanäle und Skalierung

Die Kanäle 0–7 messen an den vier Maxon-ESCON-Reglern Strom (`*_CUR`) und Drehzahl (`*_RPM`), je Rad zwei Kanäle (AO1/AO2; AO1 = Strom, AO2 = Drehzahl — mit CheckSystems `'m'` nachzuprüfen):

| Kanal | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Bedeutung | VL_CUR | VL_RPM | HL_CUR | HL_RPM | VR_CUR | VR_RPM | HR_CUR | HR_RPM |

- `scaleMotorRpm()` / `scaleMotorCur()` (statisch) rechnen mV in Drehzahl bzw. Strom
- **Verkabelung:** MO1 = VL, MO2 = HL, MO3 = VR, MO4 = HR (gegen Main-Schaltplan V2.0 geprüft, 04.12.26)

In `updateMotors()` landen die Werte in `MoData*.Speed_real` und `MoData*.Current` — **das sind die gemessenen Drehzahlen**, die der Teensy per `DataSync` (`Motor_SpeedVL/VR/HL/HR`) an den ESP32 schickt, wo sie in die [Positionsfusion](fusion.md) eingehen. Zusätzlich liest `updateMotors()` einen Zeitstempel (`motorSampleUs = micros()`), der für den Totzeitausgleich der Fusion vorgesehen ist.

## API (Auszug)

| Funktion | Zweck |
|---|---|
| `read(channel, …)` | Einzelzugriff auf einen Kanal |
| `readBurst(adc[8])` | alle 8 Kanäle in fester Reihenfolge (pipelining-korrekt) |
| `scaleMotorRpm(mV)` / `scaleMotorCur(mV)` | statische Umrechnung mV → Drehzahl/Strom |
