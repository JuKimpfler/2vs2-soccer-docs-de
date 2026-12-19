# PDS – Einbau in dieses Repository

> Diese Seite spiegelt `lib/PDS/PDS.md` aus dem teensy_code-Repo (Branch `master`).

Die eigentliche Anleitung zur Bibliothek steht in
`lib/PDS/README.md` – die Datei wird aus dem Repository `Robotic_PDS`
mitkopiert und beschreibt die Bibliothek allgemein. Hier steht nur, was in
**diesem** Projekt anders ist.

---

## Herkunft und Aktualisierung

`lib/PDS/` ist eine Kopie von `Robotic_PDS/teensy_firmware`. Aktualisiert
wird sie nicht von Hand, sondern mit:

```bash
python tools/sync_pds.py
```

```bash
python tools/sync_pds.py --check
```

`--check` schreibt nichts und meldet nur, ob es Unterschiede gibt
(Exitcode 1 = ja). Liegt das PDS-Repository woanders, hilft `--upstream PFAD`.

---

## Die zwei Abweichungen vom Original

| Original | Hier | Warum |
|---|---|---|
| `src/params.h` | `params_PDS.h` | `lib/include/params.h` ist die `params.h` des Roboters. Zwei Dateien gleichen Namens im selben Include-Pfad würden sich gegenseitig verdecken. |
| I2C-Defines in `params.h` | entfallen | `I2C_BNO`, `BNO_ADDRESS` usw. kommen hier aus `lib/include/params.h`. |

Beides macht das Sync-Skript automatisch. `PDS.cpp` bleibt unverändert – die
Verweise auf „params.h" in seinen Kommentaren meinen also `params_PDS.h`.

`channel_config.h` wird vom Skript **nie** überschrieben: darin steht die
Belegung dieses Roboters. Wenn eine neue PDS-Version dort neue Abschnitte
mitbringt, meldet das Skript das und man zieht sie von Hand nach.

`example.cpp` ist der Beispiel-Sketch aus dem PDS-Repo. `library.json` hält
ihn per `srcFilter` aus dem Build heraus – er hat ein eigenes
`setup()`/`loop()`.

---

## Was der Roboter davon schon benutzt

* `systemlib::initialize()` ruft `PDS.init()` **und** `setupPDS()` auf.
  `setupPDS()` bindet die Systemwerte auf feste Kanäle in den Bereichen 0–138
  und die Radarwerte auf 140–155 – siehe
  `docs/PDS_Belegung.md` im teensy_code-Repo.
  Die gemessene Drehzahl auf den Kanälen 20–23 wird mit
  `PDS_MOTOR_IST_FULLSCALE` auf Prozent skaliert.
* `systemlib::readSensors()` ruft `PDS.update()` – **bedingungslos**, in
  jedem Zyklus. Das muss so sein: erst `update()` liest die RX-Leitung aus.
  Hinge der Aufruf an `PDS.linkOk()`, käme die Verbindung nach dem ersten
  Aussetzer nie wieder zustande.
* Die Kanäle 156–167 zeigen Motor-Diagnosewerte; eigene Sketch-Werte kommen
  danach mit `PDS.plot()` / `PDS.track()` hinzu. Der erste freie Sketch-Kanal
  ist 168 (`PDS_CH_SKETCH_ERSTER`); der Build-Flag
  `PDS_AUTO_CHANNEL_BASE=168` muss dazu passen.

### Radar-Kanäle

Die vier XM125-Sensoren liefern ihre Werte vom ESP32 per SerialSync an den
Teensy (IDs 34–49). Je Messwert gibt es einen Viererblock in der Reihenfolge
Vo (vorne), Re (rechts), Hi (hinten), Li (links):

| Kanäle | Messwert | Einheit / Bedeutung |
|---|---|---|
| 140–143 | `Radar_Dist` | alpha-beta-gefilterte Counts von Peak 0, kein mm |
| 144–147 | `Radar_Staerke` | Signalstärke von Peak 0 [mdB] |
| 148–151 | `Radar_Peaks` | erkannte Peaks, 0 = nichts gesehen |
| 152–155 | `Radar_OK` | Sensor antwortet und ist konfiguriert |

Die Radar-Tabelle erscheint in der Main-Ansicht der PDS-GUI.

### Motor-Diagnose

| Kanäle | Messwert | Einheit / Bedeutung |
|---|---|---|
| 156–159 | `Motor_AO_Drehz_VL` … `Motor_AO_Drehz_HR` | ESCON AO2-Rohspannung [mV], Stillstand etwa 1650 mV |
| 160–163 | `Motor_AO_Strom_VL` … `Motor_AO_Strom_HR` | ESCON AO1-Rohspannung [mV] |
| 164–167 | `Motor_Richtung_VL` … `Motor_Richtung_HR` | Ist-Drehrichtung −1/0/+1, 0 = Stillstand |

Die Fahrmotoren melden Rohspannungen außerhalb von 100–3200 mV als ungültig.
Ungültige Drehzahl-Rückmeldungen ergeben `Speed_real = 0`, damit ein
unbeschalteter oder am Anschlag stehender ESCON-Ausgang nicht als volle
Rückwärtsdrehzahl in der Odometrie landet. Statusmeldungen erscheinen in der
PDS-Diagnosebox; fehlende Radarsensoren und der ESP-Link werden ebenfalls dort
angezeigt. Der Radarstatus wird bei Änderungen und bei bestehendem ESP-Link
alle fünf Sekunden erneut gemeldet.

---

## Was bewusst *nicht* eingeschaltet ist

| Funktion | Warum nicht |
|---|---|
| `PDS.enableWatchdog(ms)` | Der Teensy startet neu, wenn `update()` länger ausbleibt. `calibRadar()` blockiert pro Sensor bis ~2 s – das würde einen Reset auslösen. Wer den Watchdog will, muss in den blockierenden Stellen `PDS.feedWatchdog()` aufrufen. |
| `if (!PDS.linkOk()) motorenStopp();` | Sinnvoll beim Testen am Kabel, aber im Spiel läuft der Roboter ohne GUI. Ein Not-Aus an `linkOk()` würde ihn dann sofort stilllegen. |
| `PDS.enableSelfDiagnostics()` | Belegt die Kanäle 194–199. Bei Bedarf einfach in `setup()` aufrufen. |
