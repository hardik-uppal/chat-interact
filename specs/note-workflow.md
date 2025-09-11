# Notes Workflow Plan (Capture → Connect → Distill → MOC → Review → Ship)

This document specifies how the app supports the full note-taking loop using the existing graph foundation and new endpoints/UI.

## Goals
- Make “two links + one why” the default habit for each new note.
- Promote high‑quality notes to Permanent with a light template.
- Curate clusters into MOCs as themes grow.
- Encourage daily/weekly/monthly review rituals and convert clusters into outputs.

## Data Model

- Node `:Conversation` (aka Note)
  - Properties: `id`, `title`, `content`, `create_time`, `update_time`, `word_count`, `timestamp`
  - New properties:
    - `note_type`: enum [`atomic` (default), `permanent`, `question`, `hypothesis`, `moc`]
    - `status`: enum [`draft`, `active`, `promoted`]
    - `tags`: list<string>
    - `distilled_summary`: string (for Permanent Notes)
    - `next_step`: string (for hypothesis/question)

- Node `:MOC` (Map of Content)
  - Properties: `id`, `title`, `description`, `created_at`, `updated_at`.

- Relationships
  - `SIMILAR_TO`: existing
  - `NEAR {window}`: existing (undirected)
  - `MENTIONS` (to `:Keyword`), `MENTIONS_ENTITY` (to `:Entity`): existing
  - `REPHRASE_OF`: existing
  - New generic linking relationship (typed):
    - `RELATES { relation: enum, why: string, created_at }`
    - `relation` enum values (maps to heuristics):
      - `same_concept`, `contrasts_with`, `causes`, `effect_of`, `example_of`, `generalizes`, `prerequisite_of`, `follow_up`, `shares_method`, `shares_dataset`, `shares_metric`, `answers`, `asks`
  - MOC curation:
    - `CURATES` from `:MOC` -> `:Conversation`

## Backend Endpoints (v2)

- Notes
  - `POST /api/v2/notes` – create a note; returns two smart link suggestions with suggested `relation` and `why` (editable).
  - `GET /api/v2/notes/:id` – fetch note details (with existing links summary).
  - `POST /api/v2/notes/:id/links` – create `RELATES` links; payload includes `to_id`, `relation`, `why`.
  - `POST /api/v2/notes/:id/promote` – convert to `permanent`; requires `distilled_summary`.

- Suggestions (extend existing)
  - `GET /api/v2/suggestions/intelligent` – add optional `context_id` to bias suggestions for a specific note.

- MOC
  - `POST /api/v2/moc` – create a MOC for a theme/topic/cluster.
  - `POST /api/v2/moc/:id/curate` – add curated notes (5–10 best).
  - `GET /api/v2/moc/:id` – fetch MOC with curated edges and outline.
  - `GET /api/v2/moc/candidates` – auto-detected cluster candidates (>= ~10 notes) using keywords/Louvain.

- Questions & Hypotheses
  - `POST /api/v2/notes/question` – create Question note (type = `question`).
  - `POST /api/v2/notes/hypothesis` – create Hypothesis note (type = `hypothesis`).

- Review Rituals
  - `GET /api/v2/review/daily` – orphans (0 links), yesterday’s captures, promotion candidates.
  - `GET /api/v2/review/weekly` – MOC updates due, cluster synthesis candidates.
  - `GET /api/v2/review/monthly` – insight harvest + suggested projects.

- Ship / Exports
  - `GET /api/v2/export/moc/:id.md` – export MOC as Markdown memo.
  - `GET /api/v2/export/note/:id.md` – export Permanent Note.

## Service Logic

- Two links + one why (Connect)
  - On note create, call intelligent engine with `context_id` to produce 3–5 candidates.
  - Pre-fill two `RELATES` rows with `(to_id, relation, why)` picking different heuristics.
  - Enforce minimum two links to finalize (allow “skip once”).

- Distill (Promote)
  - Promotion requires `distilled_summary` (3–6 sentences, thesis→because→evidence→implication).
  - On promote: set `note_type='permanent'`, `status='promoted'`, persist.
  - Suggest tags (2–5) via keywords.

- MOC (Map of Content)
  - Candidate detection when topic ≥ 10 notes (by keyword or cluster).
  - MOC node curates 5–10 “best” notes; includes `core_questions`, `outline`, `open_problems`, `next_experiments` in MOC description JSON.

- Questions & Hypotheses
  - Provide templates (fields: question/hypothesis, dataset, metrics, next_step).
  - Link with `RELATES {relation:'answers'|'asks'}` to bind answers to questions.

- Review Rituals
  - Daily queue: notes with `note_type='atomic'` from last 48h missing ≥ 2 links; orphans; promotion candidates (high centrality or accepted links ≥ N).
  - Weekly queue: MOC update suggestions (clusters changed); prompt to write a 5–10 line synthesis.
  - Monthly: generate top 5 insights + 1 concrete project (based on clusters + recency).

## Frontend Flows

- New Note Modal (Capture → Connect)
  - Step 1: Title + content
  - Step 2: “Add two links + why” (editable, with suggested reasons and relation types)
  - Step 3: Save

- Note View
  - Shows existing links grouped by `relation`, with edit/add inline.
  - “Promote to Permanent” button with template.

- MOC View
  - Curated list, outline, open questions, next experiments; quick add/remove.

- Review Dashboard
  - Daily/Weekly/Monthly tabs; shows queues with one-click actions.

## Implementation Plan (MVP first)

1) Schema
- Add `note_type`, `status`, `tags`, `distilled_summary`, `next_step` to `:Conversation`.
- Add `RELATES` relationship with `relation` + `why`.
- Add `:MOC` node + `CURATES` edges.

2) Backend MVP
- `POST /api/v2/notes` – create and return link candidates (use existing engine).
- `POST /api/v2/notes/:id/links` – create `RELATES` edges.
- `POST /api/v2/notes/:id/promote` – promote to permanent.
- `GET /api/v2/review/daily` – orphans + missing-links + promotion candidates.

3) Frontend MVP
- New Note wizard (2 links + why enforced).
- Note view: link management and promote action.
- Review Daily tab.

4) Later
- MOC endpoints + UI, exports.
- Weekly/Monthly queues.
- Question/Hypothesis templates.
- WebSockets for live updates.

## Mapping Heuristics to `relation`
- same concept/definition → `same_concept`
- contrast/opposes → `contrasts_with`
- cause → effect → `causes` / `effect_of`
- example ↔ generalization → `example_of` / `generalizes`
- prerequisite/follow-up → `prerequisite_of` / `follow_up`
- shared method/dataset/metric → `shares_method` / `shares_dataset` / `shares_metric`
- open question ↔ tentative answer → `asks` / `answers`

## Acceptance Criteria
- New notes default to two links with a “why”, editable before save.
- Promotion flow produces a `distilled_summary` and flips `note_type`.
- MOC creation suggested when topic ≥ 10 notes; curates 5–10 best.
- Daily/weekly/monthly queues return non-empty actionable items on typical data.

