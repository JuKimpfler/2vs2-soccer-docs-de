# Teensy-Taktik im Detail

Dieses Kapitel beschreibt das eigentliche Spielprogramm des Teensy: `src/claudeTactic_Standard_NoDribbler.cpp` (875 Zeilen). Es baut direkt auf dem [Teensy-Code](teensy-code.md)-Kapitel auf und erläutert, wie die Systemlib-Bausteine (Sensoren, Movement-API, Heading-Regler) zu einem Fußball-Verhalten zusammengesetzt sind.

---

## 1. Aufbau der Datei

Die Datei ist in klar getrennte Abschnitte gegliedert:

| Abschnitt | Inhalt |
|---|---|
| Header-Kommentar | RCJ-Spielregeln, die den Code bestimmen (Feldmaße, Out-Regeln, Schussstärken) |
| `namespace cfg` | Alle einstellbaren Parameter zentral an einer Stelle |
| Hilfsfunktionen | Winkelnormierung, Grenzwerte |
| `struct World` | Alles, was der Roboter über die Welt weiß |
| `worldUpdate()` | Aktualisiert die Welt aus Sensordaten |
| Kicker / Dribbler | Ballbearbeitung |
| Drive-Layer | Soft-Guard, Pfadfahren |
| Line-Guard | Harte Liniengrenze über 48 Sensoren |
| Ballannäherung | approach, orbit |
| `attack()` | Torschuss-Logik |
| `search()` | Ballverlust-Verhalten |
| `setup()` / `loop()` | Zustandsautomat |

---

## 2. Regelwerk im Header

Der Dateikopf hält die Spielregeln fest, die direkt im Code umgesetzt sind:

- **Feld:** 182 × 243 cm, Spiellinie 12 cm von der Wand entfernt.
- **Out of bounds:** Wandberührung oder Roboter vollständig in dem Strafraum → 1 Minute Rausstellung.
- **Tor:** 60 cm Breite.
- **Fangzone:** maximal 1,5 cm Ballabstand beim Halten.
- **Backspin** ist erlaubt.
- **Schussstärken-Check** (Anhang A): `KICK_PULSE_MS` muss eingestellt und überprüfbar sein.

Diese Regeln fließen in `cfg`-Parameter ein: das Spielfeld-Rechteck in `clampToSafe()`, das Tor in `attack()`, die Fangzone in die Orbit-Parameter.

---

## 3. Der `cfg`-Namespace

Alle Justierungswerte stehen in `namespace cfg` – vor dem Spiel wird genau diese Liste durchgegangen (Checkliste im Header):

| Parameter | Bedeutung | Standard |
|---|---|---|
| `IR_ANGLE_SIGN` | Drehsinn des IR-Rings (±1) | −1 |
| `IR_DIST_TO_CM` | Umrechnung IR-Rohdistanz → cm | 0.1 (mm→cm) |
| `LINE_SENSOR_SIGN` | Drehsinn der 48 Liniensensoren | −1 (im Uhrzeigersinn) |
| `LINE_SENSOR_OFFSET_DEG` | Winkel-Offset des Sensorrings | 0 |
| `HAS_BALL_DIST_CM` / `HAS_BALL_ANGLE_DEG` | Schwellwert „Ball gehalten“ | 5 cm / ±40° |
| `KICK_PULSE_MS` | Kick-Impulslänge (Regel-Check!) | 30 |
| `DRIBBLER_SPEED` | Drehzahl Dribbler | 0 (kein Dribbler) |
| `TACTIC_DEBUG` | Debug-Ausgabe über Serial | 0 |

Weiter unten im Code definiert jede Verhaltensstufe eigene Konstanten direkt über der Funktion, die sie benutzt (z. B. `ORBIT_RADIUS`, `PATH_BALL_ENTER_CM`, `APPROACH_MAX_DEG`). Das hält die Abhängigkeiten lokal.

---

## 4. Das Weltbild: `struct World`

```cpp
struct World {
  float px, py;          // Position auf dem Feld (cm)
  bool  posOk;           // Position plausibel?
  float heading;         // Heading vom ESP32 (BNO055), Grad
  bool  ballSeen, ballKnown;
  float ballRel;         // Ballwinkel relativ zum Roboter
  float ballField;       // Ballwinkel auf dem Feld
  float ballDist;        // Ballabstand (cm)
  uint32_t ballSeenMs;   // letzter Ballkontakt
  float bx, by;          // Ballposition auf dem Feld (geglättet)
  bool  hasBall;         // entprellt
  ...
};
```

Zentrale Punkte der `worldUpdate()`:

- **dt-Clamp:** Der Zeitschritt wird auf 0,0002–0,05 s begrenzt, damit Verzögerungen (z. B. das `delay(5)` in `readSensors()`) den Verhalten nicht verrücken.
- **Ball-Sichtbarkeit über Rohdistanz:** Sichtbar ist der Ball nur, wenn die **unverarbeitete** IR-Distanz unter `IR_RAW_MIN` (25) liegt. Ein alter/verrauschter Wert zählt nicht als „gesehen“.
- **Ball auf dem Feld:** Aus eigener Position, Heading und Relativwinkel wird `bx/by` berechnet und auf das Feld (−2 cm Rand) begrenzt.
- **Glättung:** `bx/by` läuft durch einen Tiefpass mit τ = 0,05 s. Das mäßigt Zittern des IR-Rings, ohne der Verfolgung zeitliche Verzögerung zu geben.
- **hasBall-Entprellung:** Halten wird bei 30 ms angenommen und erst nach 150 ms Verlust wieder abgegeben (Hysterese, optional über Lichtschranke `USE_LIGHT_BARRIER`).

---

## 5. Kicker und Dribbler

### Kicker

```cpp
void kick()          // Impuls KICK_PULSE_MS via digitalWrite KICKER_PORT
void kickerUpdate()  // läuft in JEDEM Loop-Zyklus
```

- Der Kicker ist ein gepulstes Ausgabepin: `kick()` setzt das Signal für `KICK_PULSE_MS` (30 ms), danach übernimmt `kickerUpdate()` das zuverlässige Zurücksetzen – **auch wenn der Ball vorher weg ist**. Diese „Stopp in jedem Zyklus“-Logik ist der Sicherheitsmechanismus, damit kein Dauersignal am Kicker hängt.
- Nach dem Schuss gilt eine Abklingzeit von 1200 ms, in der nicht erneut geschossen wird.

### Dribbler

`setDribbler()` schreibt die Drehzahl über `MotorDR_ID`. In dieser Variante ist `TACTIC_USE_DRIBBLER = 0` (daher der Dateiname „NoDribbler“); der Wert ist über `cfg.DRIBBLER_SPEED` aktivierbar.

---

## 6. Weiche Feldgrenze (Positionsbasiert)

Diese Schicht verhindert Out-of-Bounds **bevor** der Roboter die Linie berührt – sie nutzt die vom ESP32 gerechnete Position.

### 6.1 Grenzen

- `X_MIN/X_MAX/Y_MIN/Y_MAX` = Spiellinie + 10 cm Sicherheitsrand.
- Strafraum-Sperrzone: `PEN_KEEPOUT = 12` cm vor dem eigenen Strafraum; Eindringen in den gegnerischen Strafraum ist mit `PEN_ENTER_OPP_CM = 0` komplett verboten.

### 6.2 `guardAxis`

Für eine Achse mit Abstand `d` zum Limit:

- `d ≤ 0` (bereits drüber): aktives Zurückdrängen mit `GUARD_PUSH_MIN..MAX` (10–45 % Geschwindigkeit).
- sonst: Zusatzgeschwindigkeit gegen die Grenze, begrenzt auf `d × GUARD_KV` (= 4). Je näher, desto stärker bremst der Guard.

### 6.3 `fieldGuard` und `nearestLine`

`fieldGuard()` wendet `guardAxis` auf vx und vy an und addiert die Strafraum-Sperrlogik. `nearestLine()` berechnet Abstand **und Einwärtsrichtung** zur nächsten Feldlinie (inkl. Strafraumlinien) – dieser Vektor dient als Gegenprobe für den harten Line-Guard.

---

## 7. Harte Feldgrenze (Liniensensoren)

`lineGuardUpdate()` ist die zweite Verteidigungslinie: hat der Roboter die Linie trotzdem berührt (Position falsch, gerutscht, gestoßen worden), reagiert er innerhalb eines Zyklus – die Positionsberechnung ist dafür zu langsam.

### 7.1 Algorithmus

1. **48 Sensoren** im 7,5°-Raster aus `sys.line_bool_array` lesen. Sensor `i` liegt bei `i × 7,5° + LINE_SENSOR_OFFSET_DEG`, Vorzeichen `LINE_SENSOR_SIGN = −1`.
2. **Stuck-Erkennung:** Ein Sensor, der länger als 3000 ms dauerhaft weiß meldet, wird ignoriert (defekter/verschmutzter Sensor).
3. **Vektorsumme:** Alle `n ≥ LINE_MIN_SENSORS` (1) weißen Sensoren werden als Einheitsvektoren summiert. Die Summe ist eindeutig, wenn ihr Betrag > 0,2 × n ist.
4. **120°-Verriegelung (`lineToDir`):** Der kritische Fall ist „Roboter steht auf der Linie, Sensoren sehen sie auf beiden Seiten“:
   - Weicht die neue Richtung **≤ 120°** ab → es ist eine *andere* Linie → der Fluchtwinkel wird weich interpoliert (0,2 × Differenz).
   - Weicht sie **> 120°** ab → es ist *dieselbe* Linie von der anderen Seite → alter Winkel bleibt erhalten (sonst würde der Roboter über die Linie hin- und herspringen).
5. **Aktivfenster:** Nach dem letzten Weißen bleibt der Guard für `LINE_CLEAR_MS` (180 ms) aktiv – auch wenn der Sensor das Weiße schon wieder verloren hat.
6. **Ausnahme:** `atOppPenaltyLine()` erlaubt dem Roboter, nahe der gegnerischen Strafraumlinie zu stehen (dort wäre ein Fluchtreflex kontraproduktiv).
7. **Positions-Gegencheck:** `lineGuardDrive()` vergleicht den Fluchtwinkel mit `nearestLine()`. Liegt die gemessene Linie näher als 25 cm und widerspricht dem Fluchtwinkel um mehr als 90°, fährt der Roboter **einwärts** statt entlang des Sensorfluchtwinkels (der Sensor lag falsch).
8. Ausgeführt wird der Escape als `drive(escape, 50, no guard)` – **ohne** fieldGuard, damit der Guard sich nicht selbst blockiert.

---

## 8. Drive-Layer

### 8.1 Pfadmodus vs. Direktantrieb — kritischer Hinweis

```cpp
void leavePathMode() {  // MUSS VOR jedem Direktantrieb aufgerufen werden
  sys.resetPathPlan();
}
```

`readSensors()` ruft intern `updateArray()` auf. Ist ein Pfad geplant, schreibt `updateArray()` in jedem Zyklus Motorbefehle – direkte `setOmniWheelDir`-Aufrufe würden sofort überschrieben. Daher gilt im Code die Konvention: **vor jedem Direktantrieb zuerst `leavePathMode()`**.

### 8.2 Direktantrieb: `drive(dirDeg, speed, guard)`

- Merkt sich `lastDriveDir`, wendet optional `fieldGuard` an und ruft `sys.setOmniWheelDir(dir, v, headingController × 100)` auf. Der Heading-Regler (ADRC oder PID, siehe [Teensy-Code](teensy-code.md)) hält die Blickrichtung, während der Roboter fährt.

### 8.3 Pfadfahren: `pathTo(x, y, avoidBall)`

1. **Clamp:** Ziel wird zuerst mit `clampToSafe` in den erlaubten Bereich gezogen.
2. **„Passing“-Modus:** Liegt der Ball auf dem Weg (eintreten < `PATH_BALL_ENTER_CM` = 32 cm, verlassen > 40 cm), wird nicht umgeplant, sondern **um den Ball herum** gefahren: Ausweichwinkel `asin`-basiert mit Freiraum `ROBOT_R + 9` cm, +10° Sicherheitszuschlag.
3. **Ziel-Hysterese:** Angekommen bei `PATH_TARGET_HYST_CM` = 6, gehalten 250 ms – verhindert Zittern am Zielpunkt.
4. **3-stufiges Tempo:** > 60 cm (+6 Hysterese) → FAST 70; sonst MID 50; < 25 cm (−4) → SLOW 35. Die Hysteresen verhindern ständiges Umschalten.
5. **Hindernisse:** `sys.setPathObstacles(...)` mit dem Ball (oder −1 = keine) – der Rest läuft über `moveToPointAvoid` mit SPattern_Constant (siehe [Bewegungsfunktionen](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/Bewegungsfunktionen.md)).

### 8.4 `aimHeading`-Ratenlimit

Der Ziel-Heading (z. B. beim Ausrichten zum Schuss) wird ratenbegrenzt auf `aimHeading` geändert – der Roboter dreht also nicht schlagartig, sondern schwenkt kontrolliert. `stopDrive()` / `haltAll()` beenden den Antrieb.

---

## 9. Ballannäherung

### 9.1 Anfahrtswinkel: `chooseApproachHeading(pref)`

Die Basisrichtung `pref` (großteils Richtung Feldmitte/Tor) wird in ±15°-Schritten bis `APPROACH_MAX_DEG` (45° ohne Dribbler) variiert. Gewählt wird der erste Winkel, bei dem der Roboter an zwei Prüfpunkten hinter dem Ball – bei `CAPTURE_DIST_CM` (11,6 cm) und `STAGE_DIST_CM` (22 cm) – noch `inSafeZone` ist. Damit wird verhindert, dass der Roboter sich beim Anfahren selbst an die Bande oder in die Sperrzone fährt.

### 9.2 Ball holen: `goForBall`

- **ballNear-Hysterese:** Nah ab 38 cm, fern erst ab 50 cm.
- **Weit + Position ok:** `pathTo()` zu einem Punkt **hinter** dem Ball (`STAGE_DIST_CM` vom Ball entfernt, Ball als Hindernis markiert).
- **Nah → Orbit-Steuerung:**

```text
e      = ballField − theta            // Winkelfehler
side   = verriegelt sobald |e| ≥ 120° (Richtung Feldmitte)
radial = (ORBIT_RADIUS 24 − d) × 4,   clamp ±50
offset = min(|e| × ORBIT_GAIN 2.5, 90 + radial)
dir    = ballField + side × offset
```

  Der Roboter fährt also auf einer Spirale um den Ball auf den hinteren Punkt zu. Die Seiten-Verriegelung bei |e| ≥ 120° verhindert das „Umkippen“ der Umkreisrichtung an der Grenze.
- **Tempo:** Im Fangkegel (±`CAPTURE_CONE` = 25°) → `SPEED_CAPTURE` 40; sonst 45 nahe / 60 weiter weg.

---

## 10. Angriff: `attack()`

- **Ohne Position** (posOk = false): blind geradeaus auf letzten Ballwinkel, nach `BLIND_KICK_MS` (600 ms) Schuss. Besser ein Versuch als Einfrieren.
- **Mit Position:** Ausrichten und schießen.
  - `shotOnGoal(halfWidth)` prüft, ob entlang des Headings das Tor getroffen wird: `xHit` wird berechnet, braucht certainty ≥ 0,3 und `dirY(heading)` (Richtung gegnerische Hälfte).
  - `aimHeading` wird auf ±`AIM_MAX_DEG` (40°) begrenzt; `BALL_KEEP_GAIN` (1,2) korrigiert seitlich auf den Ball.
  - **Schussbedingung:** ausgerichtet (±`KICK_HEADING_TOL_DEG` = 8°) **und** Distanz zum Tor < `KICK_RANGE_CM` (110) – oder gehalten > `ATTACK_TIMEOUT_MS` (3000 ms) und `shotOnGoal(+25)` (Notabschluss, damit der Roboter nicht ewig „herumhält“).

---

## 11. Ballsuche: `search()`

- Mit Position: `pathTo(HOME_X = GOAL_X, HOME_Y = 90)` – zurück zur Heimposition vor dem eigenen Tor, von wo das IR-Feld am besten greift.
- Ohne Position: Stopp (blind herumfahren macht es schlimmer).

---

## 12. Der Zustandsautomat in `loop()`

```text
1. STOP    – !giveStart: alles aus
2. LINE    – lineGuardUpdate(): Linie berührt → Fluchtfahrt (höchste Priorität
             nach Start, weil Out-of-Bounds die teuerste Verletzung ist)
3. TOR     – hasBall → attack()
4. BALL    – ballKnown → goForBall (Vorzugsrichtung Tor ±35°)
5. SUCHE   – sonst search()
```

Jeder Schritt entscheidet selbst, ob er zuständig ist; der erste „zuständige“ Schritt fährt. Durch diese Reihenfolge ist das Verhalten deterministisch: Sicherheit (Linie) schlägt Ballbesitz, Ballbesitz schlägt Ballverfolgung, sonst wird gesucht.

---

## 13. Debug-Ausgabe

Mit `cfg.TACTIC_DEBUG = 1` gibt das Programm über den Debug-Serial (auch an PDS, Kanal ab 140) Position, Ballwerte, Zustand und Guard-Status aus. Das ist der Standardweg, um Verhaltensfragen auf dem Feld nachzuvollziehen (siehe PDS-Abschnitt im [Teensy-Code](teensy-code.md)-Kapitel).

---

## 14. Bezug zu den Systemlib-Dokumentseiten

- Bewegungs-API und A*: [Bewegungsfunktionen.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/Bewegungsfunktionen.md)
- Systemlib-Übersicht: [systemlib.md](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code/-/blob/master/lib/systemlib/systemlib.md)
