# SRF08

Der SRF08 ist ein I2C-Ultraschall-Entfernungsmesser. Der Treiber im Repo ist ausgereift (nicht-blockierend, mit Filterpipeline) — **aber `readUS()` ist in `systemlib` auskommentiert, alle `giveUS_*()` liefern daher 0.** Die Bibliothek bleibt für eine spätere Nutzung erhalten.

- **Board:** Teensy 4.0 (historisch) · **Bus:** I2C · **Treiber:** `lib/SRF08/SRF08.h` im [teensy_code-Repo](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/SRF08/SRF08.h)

## Verwendung im Hauptprogramm

- **Aktuell keiner:** `readUS()` ist in `systemlib` auskommentiert; alle `giveUS_*()` liefern 0.
- **Wiedereinbinden:** Der Aufrufort wäre die Sensorlese-Kette (non-blocking: anstoßen, später abholen); der Treiber selbst ist zyklustauglich.

## Nicht-blockierende Zustandsmaschine

Ultraschall braucht ~65 ms pro Messung — im Zyklus wäre Warten fatal. Der Treiber arbeitet deshalb mit einer State-Maschine (`UNINITIALIZED` / `IDLE` / `RANGING` + `elapsedMillis`):

1. Messung **anstößen** (Schreibzugriff)
2. Später im Zyklus nachsehen, ob das Ergebnis bereit ist (`BUSY = 0xFF` bedeutet: läuft noch)
3. Ergebnis **abholen** und filtern — kein Warten im Zyklus

## Filterpipeline

Das rohe Echo wird in mehreren Stufen beruhigt:

| Stufe | Einstellung |
|---|---|
| Bereichsvalidierung | 3–600 cm (alles andere fliegt raus) |
| Jump-Guard | 40 cm — kein Sprung zwischen zwei Zyklen größer als das |
| Median-Filter | Fenster 5 |
| EMA-Glättung | α = 0.30 (`SRF08_EMA_ALPHA_DEF`) |

## Adressierung und Konfiguration

- `SRF08_ADDR`-Makro: Aufdruck auf dem Modul ist der 8-bit-Wert (z. B. 0xE0) → im Code 7-bit (0x70)
- **Range-Presets** 1M…6M: Register 24…139, Reichweite = 43 mm × Register + 43 mm
- **Gain-Presets** 0…31 (Verstärkung des Empfängers)
- `changeI2CAddress()` — **nur ausführen, wenn genau ein SRF08 am Bus hängt** (alle mit gleicher Adresse würden umprogrammiert)
