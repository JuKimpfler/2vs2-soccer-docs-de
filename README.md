# 2vs2 Soccer Doku

Dokumentation des **2vs2 LWL Soccer-Roboters** der RoboterAG Markdorf (Bodensee Koalas).

Die Doku deckt den kompletten Code im GitLab-Projekt [koalas/2vs2_soccer](https://git.markdorf-robotics.de/koalas/2vs2_soccer) ab: Teensy-Code, ESP32-Code, Sensorfusion und Pathfinding.

Die englische Version liegt im Schwester-Repository `2vs2-soccer-docs-en`.

## Bauen

```bash
pip install -r requirements.txt
mkdocs serve    # lokal unter http://127.0.0.1:8000
mkdocs build    # statische Seite in site/
```

Die Website wird automatisch von GitHub Actions gebaut und auf GitHub Pages veröffentlicht (Workflow `.github/workflows/deploy-pages.yml`).
