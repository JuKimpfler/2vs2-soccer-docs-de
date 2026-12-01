# Sensorfusion & Navigation

Quelle: Planungsrepo [koalas/2vs2_soccer/lwl-2v2](https://git.markdorf-robotics.de/koalas/2vs2_soccer/lwl-2v2) („Allgemein“)

Ziel: Den Roboter bei bis zu **2 m/s** in einem **2,5 × 2 m** großen Feld auf **3–4 cm genau** zu lokalisieren — während bis zu 3 bewegliche Objekte (Ball, Gegner) die Sensorik stören.

Das System arbeitet zweiphasig: Ein **Partikelfilter** findet beim Start global die Position, danach übernimmt ein **Extended Kalman Filter (EKF)** das stetige Tracking.

## Phase 1: Systemstart & globale Lokalisierung (Partikelfilter)

- Beim Einschalten streut der Teensy N = 500–1000 Partikel $p_i = [x, y, \theta]$ gleichmäßig im Raum (θ ist vom Sensor bekannt).
- **Prädiktion:** Jedes Partikel bekommt bei Bewegung leichtes Rauschen, um den Suchraum aufzuweiten.
- **Kamera-Update:** Für jedes Partikel wird der Soll-Winkel zu den Fixpunkten berechnet; je näher am Messwert (±10°), desto höher das Gewicht (Gauß-Glocke).
- **Radar-Update:** Jedes Partikel simuliert die 4 Radarstrahlen gegen die Feldwände. Fehlmessungen durch bewegliche Objekte mitteln sich statistisch über die Partikelmasse weg.
- **Resampling:** Partikel mit geringem Gewicht sterben ab, erfolgreiche werden dupliziert.

### Umschalt-Logik zu Phase 2

Der Teensy überwacht die Varianz $\sigma^2_x, \sigma^2_y$ der Partikelwolke. Sinkt sie **5 Zyklen lang (50 ms)** unter **0,02** (Wolkenradius ≈ 2 cm), gilt die Position als gefunden:

1. Mittelwert $[\bar{x}, \bar{y}, \bar{\theta}]$ der Wolke berechnen
2. Damit die Kovarianzmatrix des EKF initialisieren
3. Partikelfilter dauerhaft deaktivieren

## Phase 2: Tracking mit dem EKF (100 Hz)

Festes 10-ms-Taktraster (IntervalTimer-Interrupt), Rechenzeit < 0,2 ms.

### 1. Sensor-Daten-Injektion (asynchron)

- **Kamera** (UART, ~70 FPS): Empfang per DMA im Hintergrund, jedes Paket erhält einen Hardware-Zeitstempel (`micros()`).
- **Radar** (I2C, 50–100 Hz): 4 Sensoren werden zyklisch über den schnellen I2C-Bus getriggert.

### 2. EKF-Prädiktion

Constant-Acceleration-Modell (Trägheit), z. B.:

$$x_k = x_{k-1} + v_{x,k-1} \cdot \Delta t + \tfrac{1}{2} a_{x,k-1} \cdot \Delta t^2$$

mit $\Delta t = 0{,}01$ s. Die Kovarianz P wächst — die Unsicherheit ohne Messung nimmt zu.

### 3. Radar-Gating (dynamische Objekt-Filterung)

Vor dem Radar-Update filtert der Teensy die 3 beweglichen Objekte heraus:

1. Aus der Prädiktion den erwarteten Wandabstand $d_{wand}$ je Radarstrahl berechnen
2. $\Delta d = |d_{mess} - d_{wand}|$
3. Entscheidung:
   - $\Delta d \le 5$ cm → Strahl trifft die Wand, Messung für das EKF-Update freigeben
   - $\Delta d > 5$ cm → bewegliches Objekt blockiert; Messung für die Eigenposition sperren, globale Objektkoordinate $(Obj_x, Obj_y)$ berechnen und für den ESP32 bereitstellen

### 4. EKF-Update & Kamera-Latenzkompensation

Die Kamera braucht 14–25 ms Bildverarbeitung — bei 2 m/s ein Fehler von bis zu 5 cm:

- **Latenz-Puffer:** Die EKF-Zustände der letzten 10 Zyklen (100 ms) liegen in einem Ringpuffer im RAM.
- **Zeitreise:** Trifft ein Kamerawert ein, wird das Update rückwirkend auf dem passenden alten Zustand ausgeführt. Das hohe Messrauschen ($R_{cam} = 10{,}0$) dämpft den ungenauen ±10°-Winkel.
- Danach wird mit den gespeicherten Radardaten (< 0,1 ms) wieder bis zur Gegenwart hochgerechnet.
- **Innovation-Gating:** Physikalisch unmögliche Sprünge (z. B. Spiegelungen) werden über die Mahalanobis-Distanz verworfen; das System läuft dann rein auf dem Bewegungsmodell weiter.

**Ergebnis:** sprungfreie, glatte Position — die Motoren ruckeln nie, und ein kurzer Kameraausfall wird über Radar + Trägheitsmodell überbrückt.

## Phase 3: SPI-Datentransfer (Teensy → ESP32-S3)

Übertragung des Positionspakets im 10-ms-Takt mit Hardware-Handshake. Teensy = Master, ESP32 = Slave.

### Datenprotokoll

```cpp
struct __attribute__((packed)) NavPack {
    uint32_t msg_id;        // fortlaufende ID (Paketverlust-Erkennung)
    uint8_t system_phase;   // 1 = Partikelfilter (Suche), 2 = EKF (stabil)
    float robot_x;          // gefilterte X-Position (m)
    float robot_y;          // gefilterte Y-Position (m)
    float robot_theta;      // absoluter Z-Winkel (rad)
    float speed_x;          // Geschwindigkeit X (m/s)
    float speed_y;          // Geschwindigkeit Y (m/s)
    // globale Koordinaten der beweglichen Objekte (0.0 = nicht erkannt)
    float obj1_x, obj1_y;
    float obj2_x, obj2_y;
    float obj3_x, obj3_y;
    uint16_t checksum;      // CRC16
};
```

### Handshake (ca. 60 µs)

1. Teensy setzt `PIN_TEENSY_READY = HIGH`
2. ESP32 erkennt das per GPIO-Interrupt, bereitet seinen SPI-Buffer vor und antwortet mit `PIN_ESP_ACK = HIGH`
3. Teensy sendet das `NavPack` mit 8 MHz SPI-Takt
4. Beide Pins zurück auf LOW

## Phase 4: ESP32-S3 — Multithreading & Pathfinding

Aufteilung auf die beiden FreeRTOS-Kerne:

```
┌──────────────────────────────────────────────┐
│   KERN 0: Kommunikations- & Sicherheits-Task │
│  • SPI-Handshake im Hardware-Interrupt       │
│  • NavPack einlesen, CRC prüfen              │
│  • Notstopp: Objekt < 10 cm → Motoren aus    │
│  • Valide Daten in Mutex-Speicher schreiben  │
└──────────────────────┬───────────────────────┘
                       │ Mutex
┌──────────────────────▼───────────────────────┐
│   KERN 1: Dynamischer Pathfinding-Task       │
│  • Mutex < 1 µs sperren, Daten kopieren      │
│  • Digitale Karte (2,5 × 2 m) aktualisieren  │
│  • Optimalen Weg berechnen                   │
│  • Fahrbefehle für die Motoren generieren    │
└──────────────────────────────────────────────┘
```

## Warum das robust ist

1. **Determinismus:** Der Fusions-Loop braucht in Phase 2 nur ~2 % der Teensy-Rechenleistung.
2. **Regelungs-Stetigkeit:** EKF + hohes Kamera-Rauschen + Innovation-Gating liefern eine glatte, differenzierbare Position.
3. **Ausfallsicherheit:** Fällt die Kamera aus oder wird verdeckt, navigiert das System über mehrere Sekunden allein mit Radar + Trägheitsmodell weiter.
