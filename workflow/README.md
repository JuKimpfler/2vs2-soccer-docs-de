# 2vs2 Soccer Docs Sync (Mistral Workflow)

Mistral-Workflow, der alle 2 Tage die Dokumentation in
[jukimpfler/2vs2-soccer-docs-de](https://github.com/JuKimpfler/2vs2-soccer-docs-de) und
[jukimpfler/2vs2-soccer-docs-en](https://github.com/JuKimpfler/2vs2-soccer-docs-en)
auf den Stand der Commits in den GitLab-Projekten
[`koalas/2vs2_soccer/teensy_code`](https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code)
und [`koalas/2vs2_soccer/esp32_code`](https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code)
bringt.

## Aufbau

```
workflow/
├── deploy/docker/Dockerfile.worker   # Image für die verwaltete Bereitstellung (Mistral Cloud)
├── pyproject.toml                    # Abhängigkeiten: mistralai-workflows[mistralai] >= 3.10
└── src/worker/
    ├── entrypoints/worker.py         # Worker-Start, findet alle Workflows unter worker.workflows
    └── workflows/soccer_docs_sync.py # Workflow soccer-docs-sync
```

## Funktionsweise

- Der Workflow `soccer-docs-sync` startet einen Durable Agent mit zwei Connector-Slots:
  - `markdorf_git_9485` (GitLab der RoboterAG Markdorf) als Quelle,
  - `github_app` (GitHub) für die Doku-Repos.
  Beide laufen unter der Identity der Bereitstellung (`run_as="deployment"`).
- Fortschritt wird in `.doc-sync/state.json` im deutschen Doku-Repo festgehalten
  (`last_sync_at` + letzte verarbeitete Commit-SHAs je Projekt), damit jeder Lauf
  nur neue Commits verarbeitet.
- Der Agent liest Commits und Diffs aus GitLab, aktualisiert die Markdown-Seiten in
  beiden Repos und committet direkt auf `main` (Präfix `[docs-sync]`). GitHub Pages
  baut danach automatisch neu.
- `dry_run=true` analysiert, ohne zu committen; `lookback_days` setzt die
  Fallback-Untergrenze, falls die State-Datei fehlt (Standard 14).

## Betrieb

- Bereitstellung: verwaltetes Deployment `2vs2-docs-sync` (Mistral Cloud),
  Build aus diesem Repo, Dockerfile `workflow/deploy/docker/Dockerfile.worker`.
- Zeitplan: alle 2 Tage, 06:00 Europe/Berlin (Kalender: `day_of_month` Schritt 2).
- Voraussetzung: Die Connectors `markdorf_git_9485` und `github_app` brauchen gültige
  Credentials für die Service-Identity der Bereitstellung (Studio → Context →
  Connectors → Credentials), da geplante Läufe ohne auslösenden Nutzer laufen.

Manueller Lauf (JSON-Input):

```json
{"lookback_days": 14, "dry_run": false}
```
