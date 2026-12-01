# Copilot-Instruktionen für dieses Repo

- MkDocs-Material-Doku für den 2vs2-Soccer-Roboter der RoboterAG Markdorf (Bodensee Koalas), Sprache: Deutsch.
- Inhalte liegen unter `docs/`, Navigation in `mkdocs.yml`. Bestehenden Stil, Seitenstruktur und Material-Features beibehalten.
- Die Doku muss den echten Code beschreiben (Quelle: GitLab `koalas/2vs2_soccer/teensy_code` und `esp32_code` auf git.markdorf-robotics.de). Nichts erfinden, keine geplanten Features dokumentieren.
- Für automatische Doku-Updates (Label `docs-sync`): PR-Branch `copilot/docs-sync-...`, PR-Titel mit `[docs-sync] ` beginnend, den `DOCS_SYNC_META`-Block aus dem Issue unverändert ans Ende des PR-Bodys übernehmen.
- Niemals ändern: `.doc-sync/state.json`, `.github/`, `workflow/`. Keine Geheimnisse in Commits oder Antworten.
