# 2vs2 Soccer Doku

Dokumentation des **2vs2 LWL Soccer-Roboters** der RoboterAG Markdorf (Bodensee Koalas).

Diese Doku beschreibt ausschließlich die beiden Code-Repos aus der GitLab-Gruppe [koalas/2vs2_soccer](https://git.markdorf-robotics.de/koalas/2vs2_soccer):

- [teensy_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code) — Teensy 4.0: Taktik, Sensorik, Antriebe
- [esp32_code](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code) — ESP32-S3: Position aus Radar/BNO055, ESP-NOW zum Partnerroboter

Die englische Version liegt im Schwester-Repository `2vs2-soccer-docs-en`.

## Bauen

```bash
pip install -r requirements.txt
mkdocs serve    # lokal unter http://127.0.0.1:8000
mkdocs build    # statische Seite in site/
```

Die Website wird automatisch von GitHub Actions gebaut und auf GitHub Pages veröffentlicht (Workflow `.github/workflows/deploy-pages.yml`).
