> This is an example convention shipped with vault-mcp. Copy it to
> `$WISSENSVAULT/conventions/capture-format.md` and adapt to your vault.
> The `read_capture_convention()` tool reads from that path at runtime,
> not from this example.

---
title: Capture-Format Convention
version: 1.0
status: active
date: 2026-04-19
type: convention
---

# Capture-Format Convention (v1.0)

> **Single Source of Truth** für alle Claude-generierten Captures im `notizen`-Vault.
> Jedes Tool, das Captures schreibt (Skill `/notiz`, MCP-Tool `capture_to_vault`), **MUSS** diese Spec einhalten. Drift zwischen Tools bricht das System.

## Was ist ein Capture?

Ein **Capture** ist ein von Claude destilliertes Konzentrat aus einer Session (Claude Code, Claude.ai Web, Mobile), klar gelabelt als maschinen-generiert. Captures sind **Bedeutungs-Träger**, keine Session-Mitschriften: wenn nichts Bedeutsames geschah, entsteht kein Capture.

Captures leben in `~/Vaults/notizen/inbox/captures/`. Sie sind **nicht** atomare first-person Notizen (diese leben in `notes/` und sind die Domäne des Autors, nie Claude-generiert).

## Pflicht-Frontmatter

```yaml
---
created: YYYY-MM-DD              # Datum der Capture-Erstellung
type: capture                    # fest, immer
source: claude-code              # einer der Werte aus "Source-Werte" unten
session_date: YYYY-MM-DD         # Datum der ursprünglichen Session (kann != created sein)
topic: kebab-case-topic          # 2 bis 4 Wörter, zentrales Thema
---
```

## Optional-Frontmatter

```yaml
project: kebab-case-name         # auto-derived wenn möglich, siehe "Project-Ableitung" unten
tags: [thema-a, thema-b]         # flach, kebab-case, thematisch
status: raw                      # raw (default) | reviewed | promoted
session_ref: <id-oder-leer>      # Claude Code: Session-ID falls verfügbar; sonst leer
```

Bewusst weggelassen: `author` (ist immer Claude, redundant), `priority`, `linked` (via Wikilinks im Body).

## Project-Ableitung (Priorität für Verbindungen)

Das `project`-Feld wird **wo möglich automatisch** vom schreibenden Tool gesetzt. Ableitungs-Priorität:

1. **Git-Root** (primär, für `claude-code`): wenn `pwd` innerhalb eines git-repo liegt, nimm den Basename des Repo-Roots, normalisiere zu kebab-case.
   - Beispiel: `pwd=~/Dev/personal/meme-trading-bot/src/strategies/` ergibt git-root `meme-trading-bot` und damit `project: meme-trading-bot`
2. **Pfad-Fallback** (wenn kein git-repo): letzter Ordner unter `~/Dev/` ausschliesslich technischer Ordner (`docs`, `src`, `lib`, `tests`, `_archive`, `build`, `dist`), normalisiert.
3. **Kein Match** (z.B. `pwd=~/Dev`, `pwd=~`): Feld leer lassen.
4. **Meta-Session-Override:** wenn `pwd` innerhalb `$WISSENSVAULT` liegt (also Session handelt über den Vault selbst): `project: wissenssystem`. Der Vault ist semantisch nicht das "Projekt", sondern das System (diese Ausnahme hält das Feld ehrlich).

**Source-spezifische Overrides:**

| Source | Override |
|---|---|
| `claude-ai-web` | Claude.ai Project-Name falls verfügbar, sonst leer |
| `claude-ai-mobile` | Claude fragt nach oder leer |
| `manual` | Claude fragt einmal |

Wenn `project` gesetzt ist: "Verbindungen"-Section (Body) **muss** automatisch alle anderen Captures mit gleichem `project` listen (bis zu 3 zeitlich nächste).

## Source-Werte

| Wert | Bedeutung |
|---|---|
| `claude-code` | CLI-Session, Skill `/notiz` |
| `claude-ai-web` | Web/Cowork-Session, MCP-Tool `capture_to_vault` |
| `claude-ai-mobile` | Mobile-App, indirekter Weg (Voice/Email zu Sync) |
| `manual` | Text wurde direkt reingeschrieben, Claude hat nur Frontmatter und Struktur ergänzt |

## Filename-Pattern

```
YYYY-MM-DD-{topic-kebab}.md
```

Bei Kollision am gleichen Tag: `YYYY-MM-DD-{topic-kebab}-{HHMM}.md`.

Topic-Extraktion: Claude leitet das Topic aus dem Session-Inhalt ab (2 bis 4 Wörter, kebab-case, deutsch oder englisch konsistent). Falls unklar, fragt Claude vor dem Schreiben nach.

## Body-Struktur (Pflicht, alle 5 Sections)

```markdown
## Kontext
Ein bis zwei Sätze: in welcher Situation entstand diese Erkenntnis?
(z.B. "Während wir das Capture-Schema diskutiert haben")

## Inhalt
Die Erkenntnis, destilliert, 50 bis 300 Wörter.

Perspektive zwingend sauber halten:
- **Dritte Person** wenn aus Session destilliert: "Der Autor hat festgestellt...", "Wir sind zum Schluss gekommen..."
- **First-person** nur wenn der Autor explizit seine Worte gab und Claude sie unverändert übernimmt: "Ich finde..."
- Die beiden Stile nicht mischen in einem Capture.

## Verbindungen
**Dreistufig, in dieser Reihenfolge:**
- **Projekt-Bezug (auto):** wenn `project` gesetzt ist, bis zu 3 zeitlich nächste Captures mit gleichem `project` als `[[...]]` verlinken
- **Semantische Wikilinks (konservativ):** zusätzlich `[[name-der-bestehenden-notiz]]`, nur wenn Claude den Bezug sicher erkennt
- **Leerer Rest:** lieber nichts als Rate-Verlinkungen

## Offene Fragen
- Was wurde in der Session nicht geklärt?
- (leer lassen wenn alles sauber abgeschlossen war)

## Quelle
- Session: YYYY-MM-DD HH:MM
- Plattform: {source}
- (optional: ein-Zeilen-Kontext zum Rest der Session, wenn Session mehrere Themen hatte)
```

## Regeln für das schreibende Tool

### Claude DARF
- Captures in `inbox/captures/` schreiben
- Topic aus Inhalt extrahieren (2 bis 4 Wörter kebab-case)
- Wikilinks setzen, **nur wenn semantisch sicher**
- Tags vorschlagen, bevorzugt aus bereits im Vault existierenden Tags
- Bei multi-topic Sessions: in mehrere Captures splitten, wenn Themen >30% getrennt
- Fragen, wenn Topic oder Kontext unklar
- Fragen, wenn Session nicht capture-würdig erscheint (siehe "Wann KEIN Capture")

### Claude DARF NICHT
- In `notes/` schreiben (first-person-Bereich des Autors)
- In `journal/` schreiben (reserviert für Aggregations-Prozess)
- Eigene Meinung einfügen, die nicht in der Conversation war
- Fakten erfinden oder aus Training-Wissen ergänzen
- Die Body-Struktur abkürzen (alle 5 Sections müssen da sein, auch wenn leer)

### Wann KEIN Capture schreiben?
Eine Session produziert kein Capture, wenn gilt:
- Rein operational (Bug-Debug ohne Erkenntnis, Code-Ausgabe, kurze Faktenfrage)
- Keine destillierbare Kernerkenntnis, kein neuer Gedanke, keine Reflexion
- <50 Wörter Destillat möglich

In diesem Fall muss Claude explizit sagen:
> "Diese Session enthält kein capture-würdiges Destillat (keine Kernerkenntnis, keine neue Reflexion). Soll ich trotzdem schreiben, oder überspringen wir?"

Der Autor entscheidet. Default bei Ausbleiben: überspringen.

## Längen-Richtlinien

| Ebene | Minimum | Maximum |
|---|---|---|
| Section "Inhalt" | ~50 Wörter | ~300 Wörter |
| Gesamt-File | (offen) | ~500 Wörter Inhalt insgesamt |

Wenn Destillat länger werden muss: in mehrere Captures splitten.

## Validierung (Pflicht vor Write)

Ein Tool, das einen Capture schreibt, validiert vor dem Schreiben:

1. Frontmatter: alle Pflichtfelder vorhanden?
2. `type: capture` gesetzt?
3. `source` ist einer der erlaubten Werte?
4. Body: alle 5 Sections vorhanden (auch wenn leer)?
5. Filename: matched das Pattern?

Bei Validierungs-Fehler: nicht schreiben, Fehlermeldung an User (nicht silently korrigieren).

## Evolution

Diese Convention ist v1.0. Änderungen:
- **Non-breaking** (neues optionales Feld, klarere Formulierung): minor bump (1.1), kein Migrations-Akt
- **Breaking** (Pflichtfeld ändert Name, Struktur ändert): major bump (2.0), Migrations-Skript für bestehende Captures
