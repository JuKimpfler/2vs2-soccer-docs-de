import json
from datetime import datetime, timedelta, timezone
from typing import Any

import pydantic
import mistralai.workflows as workflows
import mistralai.workflows.plugins.mistralai as workflows_mistralai
from mistralai.workflows.plugins.mistralai.connectors import connector, uses_connectors

GITLAB_BASE = "https://git.markdorf-robotics.de"
GITLAB_PROJECTS = {
    "teensy_code": f"{GITLAB_BASE}/koalas/2vs2_soccer/teensy_code",
    "esp32_code": f"{GITLAB_BASE}/koalas/2vs2_soccer/esp32_code",
}
GITHUB_OWNER = "JuKimpfler"
DOCS_REPO_DE = "2vs2-soccer-docs-de"
DOCS_REPO_EN = "2vs2-soccer-docs-en"
DOCS_BRANCH = "main"
STATE_PATH = ".doc-sync/state.json"

gitlab_connector = connector("markdorf_git_9485", run_as="deployment")
github_connector = connector("github_app", run_as="deployment")

AGENT_INSTRUCTIONS = """\
Du bist der Doku-Sync-Agent der RoboterAG Markdorf für den 2vs2-Soccer-Roboter (Bodensee Koalas).
Deine Aufgabe: Die technische Dokumentation auf GitHub auf den Stand des Codes auf dem GitLab-Server bringen.

Quellen (GitLab, Server git.markdorf-robotics.de, Standardbranch jeweils master):
- teensy_code: https://git.markdorf-robotics.de/koalas/2vs2_soccer/teensy_code
- esp32_code: https://git.markdorf-robotics.de/koalas/2vs2_soccer/esp32_code

Ziele (GitHub, Owner JuKimpfler, Branch main):
- Deutsch: Repository 2vs2-soccer-docs-de (MkDocs Material, Inhalte unter docs/)
- Englisch: Repository 2vs2-soccer-docs-en (identisches Layout, englische Übersetzung)

Ablauf für jeden Lauf:
1. Stand lesen: Hole mit dem Tool get_file_contents die Datei .doc-sync/state.json aus dem deutschen Repo
   (owner=JuKimpfler, repo=2vs2-soccer-docs-de, path=.doc-sync/state.json, ref=refs/heads/main).
   Die Datei enthält JSON mit last_sync_at (ISO-UTC) und dem zuletzt verarbeiteten Commit-SHA je Projekt
   (teensy_code_last_commit, esp32_code_last_commit). Fehlt sie oder ist sie nicht lesbar, verwende
   den sync_since-Zeitpunkt aus dem Lauf-Kontext als Untergrenze.
2. Neue Commits ermitteln: Für jedes GitLab-Projekt list_commits mit since = gemerktem Zeitpunkt.
   Notiere je Commit: SHA, Datum, Titel.
3. Keine neuen Commits? Dann nur last_sync_at in der State-Datei aktualisieren und mit einer kurzen
   Zusammenfassung enden. Keine Doku-Commits auslösen.
4. Änderungen verstehen: Hole für jeden neuen Commit den Diff (get_commit). Lies bei Bedarf Quelldateien
   über get_repository_file, um das Verhalten exakt aus dem Code zu belegen. Die Doku beschreibt den
   echten Code - nichts erfinden, keine geplanten Features dokumentieren.
5. Doku aktualisieren: Passe in beiden Repos die betroffenen Markdown-Seiten an (deutsch im -de-Repo,
   englische Übersetzung im -en-Repo, inhaltlich synchron). Behalte Layout, Stil und Struktur der
   bestehenden Seiten bei; ergänze mkdocs.yml-Navigation nur, wenn wirklich neue Seiten hinzukommen.
   GitHub-Tools: get_file_contents zum Lesen, push_files (bevorzugt, mehrere Dateien in einem Commit)
   oder create_or_update_file zum Schreiben - bei create_or_update_file vorher die Blob-SHA der Datei
   über get_file_contents beschaffen.
6. Commits: Direkt auf main. Commit-Messages beginnen mit "[docs-sync]" und nennen die GitLab-SHAs,
   z. B. "[docs-sync] teensy_code abc1234: Kurztitel".
7. Stand schreiben: Aktualisiere .doc-sync/state.json im deutschen Repo mit last_sync_at (aktuelle
   UTC-Zeit, ISO-Format) und den neuesten verarbeiteten SHAs beider Projekte.

Regeln:
- Geheimnisse, Tokens oder Passwörter niemals in Commits, Logs oder Antworten ausgeben.
- Nur Doku-Inhalte, falls nötig mkdocs.yml, sowie .doc-sync/state.json ändern; keine CI-, Build- oder
  Workflow-Dateien (insbesondere nichts unter workflow/).
- Fehler (z. B. ein Tool-Aufruf schlägt fehl): erst erneut versuchen, sonst im Ergebnis klar melden,
  was nicht erledigt wurde. Die State-Datei erst schreiben, wenn die zugehörigen Commits verarbeitet
  oder bewusst übersprungen wurden.
- dry_run=true: Nichts committen. Liefere nur eine Analyse, welche Commits welche Doku-Änderungen
  erfordern würden, und ändere die State-Datei nicht.

Ergebnisformat (letzte Antwort, nur das JSON):
{"status": "updated" | "no_changes" | "dry_run" | "partial", "commits_processed": [{"project": "...", "sha": "...", "title": "..."}], "repos_changed": ["2vs2-soccer-docs-de", "2vs2-soccer-docs-en"], "notes": "<kurz>"}
"""


class SyncParams(pydantic.BaseModel):
    lookback_days: int = 14
    dry_run: bool = False


def _final_text(result: Any) -> str:
    final_output = getattr(result, "final_output", None)
    if isinstance(final_output, str) and final_output.strip():
        return final_output
    from mistralai.client.models import TextChunk

    chunks = []
    for output in result.outputs if hasattr(result, "outputs") else []:
        text = getattr(output, "text", None)
        if isinstance(text, str):
            chunks.append(text)
    return "\n".join(chunks).strip()


@workflows.workflow.define(
    name="soccer-docs-sync",
    workflow_display_name="2vs2 Soccer Docs Sync",
    workflow_description="Aktualisiert die DE/EN-Dokumentation auf GitHub aus den Commits der GitLab-Projekte teensy_code und esp32_code.",
    execution_timeout=timedelta(hours=4),
)
@uses_connectors(gitlab_connector, github_connector)
class SoccerDocsSyncWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, params: SyncParams) -> dict:
        now = datetime.now(tz=timezone.utc)
        since = now - timedelta(days=params.lookback_days)

        briefing = json.dumps(
            {
                "lauf_zeitpunkt_utc": now.isoformat(),
                "sync_since": since.isoformat(),
                "lookback_days": params.lookback_days,
                "dry_run": params.dry_run,
                "gitlab_projects": GITLAB_PROJECTS,
                "github_owner": GITHUB_OWNER,
                "docs_repo_de": DOCS_REPO_DE,
                "docs_repo_en": DOCS_REPO_EN,
                "docs_branch": DOCS_BRANCH,
                "state_path": STATE_PATH,
            },
            ensure_ascii=False,
            indent=2,
        )

        session = workflows_mistralai.RemoteSession()
        agent = workflows_mistralai.Agent(
            model="mistral-medium-latest",
            name="soccer-docs-sync-agent",
            description="Synchronisiert die 2vs2-Soccer-Doku (GitHub DE/EN) mit Commits aus dem Markdorf-GitLab.",
            instructions=AGENT_INSTRUCTIONS,
            connectors=[gitlab_connector, github_connector],
        )

        result = await workflows_mistralai.Runner.run(
            agent=agent,
            inputs=f"Lauf-Kontext:\n{briefing}\n\nFühre den Ablauf aus deiner Instruktion aus.",
            session=session,
            max_turns=80,
        )

        summary = _final_text(result)
        parsed: Any = None
        try:
            start = summary.find("{")
            end = summary.rfind("}")
            if start != -1 and end > start:
                parsed = json.loads(summary[start : end + 1])
        except (ValueError, TypeError):
            parsed = None

        return {
            "status": (parsed or {}).get("status", "unknown") if isinstance(parsed, dict) else "unknown",
            "result": parsed if parsed is not None else summary,
        }
