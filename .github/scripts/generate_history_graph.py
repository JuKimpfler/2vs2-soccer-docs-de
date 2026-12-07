#!/usr/bin/env python3
"""Generiert die Aenderungshistorie (Mermaid gitGraph + Changelog-Tabelle) aus der
GitLab-Commit-History der Roboter-Projekte.

Das Tool ist die alleinige Quelle fuer `docs/diagramme/aenderungshistorie.mmd` und die
Tabelle in `docs/aenderungen.md` - nicht von Hand schreiben, sondern neu generieren:

    # Im CI (mit GITLAB_TOKEN) - holt selbst von GitLab:
    python3 generate_history_graph.py --write

    # Offline - Commits aus JSON-Datei im Format:
    # {"teensy_code": [{"short_id": "...", "title": "...", "committed_date": "..."}], "esp32_code": [...]}
    python3 generate_history_graph.py --input commits.json --write

Ausgabe (bei --write): aktualisiert docs/diagramme/aenderungshistorie.mmd und
druckt die Tabellenzeilen fuer docs/aenderungen.md nach stdout.
"""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

GITLAB_HOST = os.environ.get("GITLAB_HOST", "https://git.markdorf-robotics.de")
PROJECTS = {
    "teensy_code": "koalas/2vs2_soccer/teensy_code",
    "esp32_code": "koalas/2vs2_soccer/esp32_code",
}
MAIN_BRANCH_NAME = "teensy_code"          # Lane 1 (= GitLab master von teensy_code)
SIDE_BRANCH_NAME = "esp32_code"           # Lane 2
MAX_COMMITS = int(os.environ.get("HISTORY_MAX_COMMITS", "32"))
TABLE_ROWS = int(os.environ.get("HISTORY_TABLE_ROWS", "15"))
LABEL_MAX = 60

# Bekannte kryptische Commit-Titel -> klare Kurzbeschreibung (Deutsch).
# Alles, was hier nicht drinsteht, wird 1:1 aus dem Commit-Titel uebernommen.
TITLE_MAP = {
    "sim": "Sim-Tools aktualisiert",
    "radar addr": "Radar-Adressen angepasst",
    "display": "Display-Implementierung",
    "schuss": "Schuss-Funktion im MainProgramm",
    "doc": "Doku aktualisiert",
    "debugging": "Debugging Lowlevel-Kommunikation",
    "testing": "Tests nach Lowlevel-Migration",
    "checking": "Code-Review-Anpassungen",
    "pds checkup": "PDS-Konfiguration ueberprueft",
    "motorne": "Motor-Zuordnung angepasst (motorne)",
    "button invert": "Button-Logik invertiert",
    "main": "main.c ueberarbeitet",
    "setup": "Setup aktualisiert",
    "test modus aktiviert zum testen": "Testmodus aktiviert",
    "energy meassurement": "Energiemessung ergaenzt",
    "teensy zu teensy sync": "Teensy-zu-Teensy-Sync",
}


def normalize_commit(c):
    """Akzeptiert GitLab-REST- und GraphQL-Feldnamen."""
    return {
        "short_id": c.get("short_id") or c.get("shortId") or (c.get("id") or c.get("sha") or "")[:8],
        "title": (c.get("title") or "").strip(),
        "committed_date": c.get("committed_date") or c.get("committedDate") or c.get("created_at") or "",
    }


def clean_label(title):
    """Commit-Titel -> klares, kurzes, mermaid-sicheres Label."""
    t = " ".join(title.split())
    key = t.lower().rstrip(".")
    t = TITLE_MAP.get(key, t)
    t = t.replace('"', "'").replace(";", ",")
    # Merge-Commits klar benennen: "Merge branch 'X' into 'Y'" -> "Merge: X -> Y"
    m = re.match(r"Merge (?:branch|remote-tracking branch) '([^']+)'(?: into '([^']+)')?", t, re.I)
    if m:
        src = m.group(1)
        dst = m.group(2) or "master"
        if src in ("master", "origin/master"):
            t = f"Merge: {dst} synchronisiert"
        else:
            t = f"Merge: {src} -> {dst}"
    if len(t) > LABEL_MAX:
        t = t[: LABEL_MAX - 1].rstrip() + "…"
    return t


def fetch_commits(project_path, token, days=120):
    """Holt Commits (neueste zuerst) direkt von GitLab."""
    since = (datetime.now(tz=timezone.utc) - timedelta(days=days)).isoformat()
    url = f"{GITLAB_HOST}/api/v4/projects/{urllib.parse.quote(project_path, safe='')}/repository/commits"
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(
        {"ref_name": "master", "since": since, "per_page": 100}))
    req.add_header("PRIVATE-TOKEN", token)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def generate(commits_by_project):
    """Erzeugt (mmd_text, table_markdown) aus {projekt: [commits neueste zuerst]}."""
    items = []
    for project, commits in commits_by_project.items():
        for c in commits:
            items.append((project, normalize_commit(c)))
    items.sort(key=lambda pc: pc[1]["committed_date"], reverse=True)  # neueste zuerst
    items = items[:MAX_COMMITS]
    items.reverse()  # chronologisch (aelteste zuerst) fuer den gitGraph

    oldest = items[0][1]["committed_date"][:10] if items else ""
    lines = [
        f"%% Automatisch generiert von .github/scripts/generate_history_graph.py - nicht von Hand editieren.",
        f"%% {MAIN_BRANCH_NAME} = GitLab master (Teensy), {SIDE_BRANCH_NAME} = GitLab master (ESP32)",
        "%%{init: {'gitGraph': {'mainBranchName': '" + MAIN_BRANCH_NAME + "', 'parallelCommits': true}}}%%",
        "gitGraph",
    ]
    if len(sum(commits_by_project.values(), [])) > MAX_COMMITS:
        lines.append(f'    commit id: "Aeltere Commits bis {oldest}"')
    current = MAIN_BRANCH_NAME
    side_created = False
    for project, c in items:
        label = clean_label(c["title"])
        if len(label) > 45:  # rotierte Labels: ab ~45 Zeichen wird es unhandlich
            label = label[:44].rstrip() + "…"
        is_merge = label.lower().startswith("merge")
        hl = " type: HIGHLIGHT" if is_merge else ""
        if project != current:
            if project == SIDE_BRANCH_NAME and not side_created:
                lines.append(f"    branch {SIDE_BRANCH_NAME} order: 2")
                side_created = True
            lines.append(f"    checkout {project}")
            current = project
        lines.append(f'    commit id: "{c["short_id"]} {label}"{hl}')
    mmd = "\n".join(lines) + "\n"

    # Tabelle (neueste zuerst)
    newest_first = sorted(items, key=lambda pc: pc[1]["committed_date"], reverse=True)[:TABLE_ROWS]
    rows = []
    for project, c in newest_first:
        date = c["committed_date"][:10]
        desc = clean_label(c["title"]).replace("|", "\\|")
        rows.append(f"| {date} | {project} | `{c['short_id']}` | {desc} |")
    table = "\n".join(rows)
    return mmd, table


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="JSON-Datei {projekt: [commits]} statt GitLab-API")
    ap.add_argument("--write", action="store_true",
                    help="docs/diagramme/aenderungshistorie.mmd aktualisieren")
    ap.add_argument("--table-only", action="store_true", help="nur Tabellenzeilen ausgeben")
    args = ap.parse_args()

    if args.input:
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
    else:
        token = os.environ.get("GITLAB_TOKEN", "")
        if not token:
            sys.exit("FEHLER: GITLAB_TOKEN fehlt (oder --input verwenden).")
        data = {key: fetch_commits(path, token) for key, path in PROJECTS.items()}

    mmd, table = generate(data)
    if args.table_only:
        print(table)
        return
    if args.write:
        out = os.path.join("docs", "diagramme", "aenderungshistorie.mmd")
        with open(out, "w", encoding="utf-8") as f:
            f.write(mmd)
        print(f"# {out} aktualisiert. Tabellenzeilen fuer docs/aenderungen.md:", file=sys.stderr)
    print(mmd)
    print("<!--TABLE-->\n" + table)


if __name__ == "__main__":
    main()
