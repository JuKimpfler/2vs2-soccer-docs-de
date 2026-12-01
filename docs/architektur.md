# Architektur

## Grundprinzip

Der Roboter nutzt eine **zweistufige Rechnerarchitektur**:

```
                 Sensorik                     SPI (8 MHz, Handshake)
   Radar (4x) ──┐
   IR-Ring ─────┤  Teensy 4.0  ═════════════▶  ESP32-S3 (Dual-Core)
   Kamera ──────┘  Sensorfusion                  Pathfinding & Taktik
   (UART)          EKF @ 100 Hz                  FreeRTOS-Tasks
                   │
                   └── Motorregler, Antriebe
```

- Der **Teensy 4.0** läuft mit festem 100-Hz-Takt und macht aus allen Sensorrohdaten eine geglättete Position (x, y, θ) und Geschwindigkeit.
- Der **ESP32-S3** empfängt dieses `NavPack` über SPI und berechnet darauf die Wegfindung und Taktik — zeitkritischer Empfang und Planung sind auf die beiden Kerne verteilt.

## Datenaustausch Teensy ↔ ESP32

- Teensy ist **SPI-Master**, ESP32-S3 ist Slave.
- Übertragen wird ein festes, gepacktes C++-Struct `NavPack` mit `msg_id`, Systemphase, Position, Geschwindigkeit, den globalen Koordinaten von bis zu 3 beweglichen Objekten und einer CRC16-Prüfung.
- Ein GPIO-Handshake (`TEENSY_READY` / `ESP_ACK`) sorgt dafür, dass der Teensy nicht blind sendet; ein voller Handshake dauert rund 60 µs.
- Details: [Sensorfusion & Navigation](sensorfusion.md).

## Sensorik-Übersicht

| Sensor | Interface | Bibliothek |
|---|---|---|
| 4x Radar (XM125) | I2C | `RadarArray` / `XM125` |
| IR-Ring (Ballrichtung) | ADC | `IR` / `ADC108S102` |
| Linien-Erkennung | ADC | `LineDetector` |
| Ultraschall | I2C | `SRF08` |
| Optische Flow-Maus | SPI | `PMW3389` |
| IMU | I2C | `BNO055` (ESP32) |
| Kamera | UART (DMA) | `Cam` |
| Spannung/Strom | I2C | `INA219` |
| GPIO-Expander | I2C | `TCA9534DW` |

## Datenfluss im Spiel

1. Teensy sammelt Sensorrohdaten (Kamera über UART-DMA, Radar zyklisch über I2C).
2. EKF glättet die Position im 10-ms-Takt; Kamera-Messungen werden per Latenz-Puffer rückwirkend eingerechnet.
3. Objekte, die die Radarsicht blockieren, werden als globale Koordinaten ins `NavPack` gepackt.
4. ESP32 aktualisiert damit seine digitale Karte (2,5 × 2 m) und plant den Weg neu.
5. Fahrkommandos gehen über `comProtokoll` an die Antriebe.

!!! warning "Offene Punkte"
    - Blockschaltbild mit Pinbelegung ergänzen (Quelle: PCB-Repos `Drachen-2vs2-Lightweight`).
    - Komplettprogramm des Teensy dokumentieren (aktuell ein Taktik-Programm in `src/`).
