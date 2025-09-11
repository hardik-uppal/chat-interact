# Conflicts To Ratify

This document lists areas where current implementation choices deviate from, or potentially conflict with, the specifications. Please review and ratify before proceeding to the next phases.

## 1) Auto-Approval Endpoint Duplication

- Spec indicates: `/api/v2/suggestions/auto-approve` (under Enhanced Suggestions).
- Existing code already had: `/api/v2/edges/auto-approve` via `MinimalEdgeManager`.
- Current change keeps both endpoints for backward compatibility.

Proposed resolution:
- Standardize on `/api/v2/suggestions/auto-approve` for suggestion approval workflows.
- Keep `/api/v2/edges/auto-approve` as an alias (deprecated) for now; document deprecation and migrate clients.

## 2) Entities Data Shape Mismatch

- `conversation_analyzer.ConversationNode.entities` is currently a list of strings (URLs, emails, proper nouns).
- `EnhancedNeo4jManager.create_entity_nodes_and_relationships` expects entities as objects with `{text,label}` or `{name,type}`.

Impact:
- This mismatch can limit entity graph richness (types, confidence) and cause inconsistent edge metadata.

Proposed resolution:
- Normalize entities in `ConversationAnalyzer` to a structured form (e.g., `{name, type, confidence}`) to align with the Neo4j manager expectations, or adjust the Neo4j manager to accept strings as simple entities with inferred types.

## 3) "View Similar" Redundancy Clarification

- T206 requests removing redundant "View Similar" from suggestion items.
- Current `index_new.html`/UI did not display a "View Similar" button inside suggestion items; only conversation list and search results include it, where it is useful.

Proposed resolution:
- Consider T206 completed (no-op for suggestions). Keep conversation-level "View Similar" links.

## 4) Suggestion Persistence Semantics

- Intelligent Suggestion Engine persists suggestions to Neo4j as `SIMILAR_TO` with `algorithm`, `score/confidence`, and `status` (default `suggested`).
- This ensures feedback endpoints can update edges, but increases write volume.

Proposed resolution:
- Keep persistence-on-generate default for Phase 2 to support feedback workflows.
- Add a feature flag later (Phase 2.5/3) to generate suggestions without persistence when exploring or previewing.

## 5) Confidence vs Similarity Naming

- UI now shows confidence for all algorithms. The backend also includes a `similarity` field for backward compatibility, mapped to confidence for non-similarity algorithms.

Proposed resolution:
- Standardize on `confidence` in v2. Keep `similarity` as a legacy alias in API responses for this release.

