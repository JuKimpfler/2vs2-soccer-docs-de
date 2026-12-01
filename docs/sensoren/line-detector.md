# LineDetector

Der LineDetector wandelt die 48 Rohspannungen der Linien-Sensoren in ein robustes Signal um: **Winkel zur Linie, Eindringtiefe, ob eine Linie aktuell sichtbar ist**. Er ist die Grundlage der Linien-Guards in der Taktik („weg von der Linie fahren").

- **Board:** Teensy 4.0 (aber **hardwareunabhängig** und auf dem PC testbar: `tools/line_test`)
- **Treiber:** `lib/LineDetector/LineDetector.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/LineDetector/LineDetector.h), Doku im Repo als `LineDetector.md`
- **Sensorik:** 6× ADC108S102 am 74HC138-Decoder (siehe [ADC108S102](adc.md)) → 48 Werte

## Verwendung im Hauptprogramm

- **Aufruf:** `updateLine()` in jedem Zyklus (Guard `gLine`, Budget 2500 µs, gemessen ≈ 250 µs): liest die 6 Linien-ADCs, füllt `line_array[48]` und ruft `lineDet.update(line_array, nowUs)`.
- **Taktik:** `giveLineAngle()`/`giveLineDepth()`/`giveLinePresent()` speisen die Linien-Guards („weg von der Linie"); `line_bool_array` und `LineSensorSchwelle[48]` fließen ins Weltbild.
- **Startverhalten:** Bis `giveLineCalibrated()` `true` meldet, ist die Ausgabe noch nicht belastbar — in der Init-Phase (300 ms + 20 Samples) lernt der Detector den Boden.

## Grundidee: dynamische Schwellen

Statt fester Schwellen misst der Detector den **Boden**: Beim Start wird angenommen, dass keine Linie da ist. Daraus lernt er je Sensor Bodenlinie und Rauschen — und leitet daraus die Schwellen ab. Das macht ihn unempfindlich gegen wechselnden Untergrund und Alterung.

## Kalibrierung und Schwellen

| Parameter | Wert | Bedeutung |
|---|---|---|
| `LINE_INIT_MS` | 300 ms | Init-Phase **plus** mindestens 20 Samples, um Boden/Rauschen zu lernen |
| `LINE_MIN_CONTRAST_MV` | 200 mV | Mindestkontrast (untere Grenze) |
| `LINE_NOISE_K` | 6 | Mindestkontrast = 6 × gemessenes Rauschen |
| `FRAC_ON` / `FRAC_OFF` | 0.55 / 0.40 | Hysterese (ein/aus) |
| Debounce | 2/2 Zyklen | Entprellung je Sensor |

Erst wenn `giveLineCalibrated()` `true` meldet, sind die Werte belastbar.

## Untergrund-Adaption, Peak, Sonderfälle

- **Boden-Adaption:** Anheben langsam (`TAU_UP` = 2.0 s), Absenken schnell (`TAU_DOWN` = 0.2 s), verdächtige Werte nach `SUSPECT` = 8 s
- **Peak-Gedächtnis:** Attack 0.02 s, Decay 60 s — ein kurz gesehener Peak bleibt lange als Obergrenze
- **STUCK-Erkennung:** 3 s lang ein einzelner Sensor ohne Nachbarn aktiv → Boden wird neu gelernt
- **MASS-Wechsel:** ≥ `LINE_MASS_COUNT` = 36 von 48 Sensoren „aktiv" → Untergrundwechsel (z. B. Feldrand überfahren)

## Geometrie und Ausgabe

- `FRONT_CHORD` = 0.855; die vorn eingedellten Sensoren **46, 47, 0, 1, 2** sprechen erst ab Tiefe ≈ 0.07 an
- `LINE_ANGLE_TO_LINE` = 1 — der Winkel zeigt **zur Linie**, die Fluchtrichtung ist also **+180°**

Ergebnis-Struktur:

```
LineResult { angle, depth, present, count }
```

- `angle`: ±180°, 0 = vorne, im Uhrzeigersinn
- `depth`: 0 = Berührung, 0.5 = Sensor Mitte auf der Linie, 1 = hinter dem gegenüberliegenden Rand
- `present`: Linie aktuell gesehen · `count`: Anzahl aktiver Sensoren

## Anbindung in `systemlib`

```cpp
int  line_array[48];        // Spannungen der 48 Sensoren (mV)
bool line_bool_array[48];   // entprellte Ein/Aus-Werte
LineDetector lineDet;
```

Der Teensy liest die sechs Linien-ADCs (Burst, siehe [ADC108S102](adc.md)) und legt die 48 Werte in `line_array` ab. `updateLine()` (SensorGuard-Budget 2500 µs, ≈ 250 µs gemessen) ruft `lineDet.update(line_array, nowUs)`; **ohne neue ADC-Daten wird keine Linie gemeldet**.

`line_bool_array` (entprellt) und `LineSensorSchwelle[48]` dienen als Richtwerte für das Weltbild der Taktik.

## API für die Taktik

| Funktion | Bedeutung |
|---|---|
| `giveLineAngle()` | Winkel zur Linie (±180°) |
| `giveLineDepth()` | Tiefe 0…1 |
| `giveLinePresent()` | Linie aktuell gesehen |
| `giveLineCalibrated()` | Start-Kalibrierung abgeschlossen |
| `resetLineCalibration(keepPeak = true)` | Boden neu lernen (z. B. nach Untergrundwechsel) |

API des Detectors selbst (für Tests/Erweiterungen): `reset(keepPeak)`, `setGeometry(...)`, `update(v[48], nowUs)`, `result()`, `calibrated()`, `active(i)`, `floorMv(i)`, `peakMv()`, `posX/posY(i)`.
