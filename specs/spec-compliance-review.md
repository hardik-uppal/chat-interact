# Spec Compliance Review (Phase 2 and Adjacent)

This document tracks discrepancies between the current implementation and the specifications, with proposed resolutions and planned actions.

## Summary

- Status: Core Phase 2 implemented. Several spec gaps remain (API coverage, schema naming, preferences API).
- Priority fixes: Schema normalization (NEAR undirected, REPHRASE_OF, MENTIONS_ENTITY), v2 API coverage, preferences + analytics wiring.

## Gaps & Resolutions

### API Coverage
- Missing: `GET /api/v2/conversations` (paginated/filterable)
  - Added: yes (basic pagination, `q` filter) in `app_enhanced.py`.
- Missing: `GET /api/v2/analytics/realtime`
  - Added: yes, wired to `AnalyticsEngine.get_real_time_metrics()`.
- Missing: `GET/POST /api/v2/preferences`
  - Added: yes, wired to `UserPreferencesManager` with default user.
- Missing: `GET /api/v2/edges/types`
  - Added: yes, returns metadata for edge types.
- Missing: `POST /api/v2/edges/create`
  - Status: pending (next action). Will support batch creation for SIMILAR_TO, NEAR (window), MENTIONS, MENTIONS_ENTITY, REPHRASE_OF.
- Optional: `/ws/updates`
  - Status: pending (out of Phase 2 scope; plan for Phase 3).

### Graph Schema & Edges
- NEAR edges should be undirected with `window`
  - Fixed: `MinimalEdgeManager.create_near_edges_daily()` now uses undirected `NEAR {window:'day'}` and `gap_minutes`.
- REPHRASE relationship name
  - Fixed: renamed `REPHRASES` -> `REPHRASE_OF` in creation and stats.
- MENTIONS_ENTITY edges
  - Added: `MinimalEdgeManager.create_mentions_entity_edges()` creates `MENTIONS_ENTITY` from existing `MENTIONS` to `:Entity`.
- Indexes
  - Added: `EnhancedNeo4jManager.create_near_indexes()` creates `near_window_idx` and `near_gap_idx`.

### Analytics
- Date/time robustness:
  - Fixed: Date casting uses `toInteger()` for epochSeconds.
  - Alias: `similarity_relationships` returned (alias of `similarity_edges`).
- Real-time endpoint:
  - Added minimal route wired to existing `analytics_engine`.

### Preferences & Config
- Preferences API:
  - Added `/api/v2/preferences`; persists via Neo4j.
- Configuration thresholds:
  - Status: pending; integrate `ConfigurationManager` (phase 2.5) to drive defaults for thresholds (e.g., auto-approve).

### Frontend
- Sidebar collapse behavior:
  - Fixed: collapsed sidebar remains visible and toggleable.
- Suggestions display:
  - Implemented: algorithm badge, confidence, auto-approved badge; server filtering.
- Status semantics (pending vs suggested):
  - Decision: retain DB `suggested` but report `pending` in analytics and UI. Implementation partially complete.

## Decisions To Ratify
1) Terminology: Treat `suggested` (DB) as `pending` (UI/analytics)
   - Recommend: Yes; no migration needed, add mapping at analytics layer.
2) MENTIONS vs MENTIONS_ENTITY
   - Keep both; `MENTIONS_ENTITY` expresses typed entities. `MENTIONS` remains for keywords.
3) Batch edge creation endpoint shape
   - Accept: `{ edge_type, relationships: [{from_id, to_id, ...}] }` with optional `window` for NEAR. Aligns with spec.
4) Strategy classes for engine
   - Defer refactor; current single-class is acceptable for Phase 2; revisit in Phase 3.

## Next Actions (Plan)
1) Implement `POST /api/v2/edges/create` with validation + batch execution.
2) Normalize analytics “pending” counts (map from `suggested`).
3) Integrate `ConfigurationManager` for thresholds (auto-approve, filters); expose via preferences.
4) Add keyword/entity enrichment pass (optional: TF-IDF weights, entity type heuristics).
5) Optional (Phase 3): WebSocket `/ws/updates` for live updates.

## File References (Key Changes)
- `app_enhanced.py` – v2 endpoints added; engine, prefs, analytics wiring.
- `minimal_edge_manager.py` – NEAR undirected with window; REPHRASE_OF; MENTIONS_ENTITY.
- `enhanced_neo4j_manager.py` – indexes for NEAR; datetime robustness; analytics alias.
- `intelligent_suggestion_engine.py` – filters out already-reviewed suggestions post-persist.
- `static/js/components/App.js`, `static/css/main.css` – UI fixes and robust analytics rendering.

