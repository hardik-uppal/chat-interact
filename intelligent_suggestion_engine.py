"""
Intelligent Suggestion Engine
Generates multi-algorithm suggestions (similarity, temporal, keyword, entity, hybrid)
and optionally persists/updates suggestion edges in Neo4j.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any, Tuple, Optional, Set
from datetime import datetime, timedelta

from conversation_analyzer import ConversationAnalyzer, ConversationNode
from enhanced_neo4j_manager import EnhancedNeo4jManager


@dataclass
class Suggestion:
    from_id: str
    to_id: str
    from_title: str
    to_title: str
    reason: str
    algorithm: str
    confidence: float
    similarity: Optional[float] = None
    common_topics: Optional[List[str]] = None
    common_entities: Optional[List[str]] = None
    time_gap_minutes: Optional[int] = None
    status: Optional[str] = None
    auto_approved: Optional[bool] = None

    def to_dict(self) -> Dict[str, Any]:
        # Keep backward compatibility with existing UI (expects `similarity`)
        payload = {
            'from_id': self.from_id,
            'to_id': self.to_id,
            'from_title': self.from_title,
            'to_title': self.to_title,
            'reason': self.reason,
            'algorithm': self.algorithm,
            'confidence': float(self.confidence),
            'similarity': float(self.similarity if self.similarity is not None else self.confidence),
        }
        if self.common_topics is not None:
            payload['common_topics'] = self.common_topics
        if self.common_entities is not None:
            payload['common_entities'] = self.common_entities
        if self.time_gap_minutes is not None:
            payload['time_gap_minutes'] = self.time_gap_minutes
        if self.status is not None:
            payload['status'] = self.status
        if self.auto_approved is not None:
            payload['auto_approved'] = self.auto_approved
        return payload


class IntelligentSuggestionEngine:
    """Enhanced suggestion engine with multiple algorithms.

    - similarity: embedding similarity via ConversationAnalyzer
    - temporal: time proximity suggestions within a configurable time window
    - keyword: overlap of extracted topics
    - entity: overlap of extracted entities
    - hybrid: weighted combination of all above
    """

    def __init__(
        self,
        analyzer: Optional[ConversationAnalyzer] = None,
        neo4j_manager: Optional[EnhancedNeo4jManager] = None,
        auto_approval_threshold: float = 0.85,
    ):
        self.analyzer = analyzer or ConversationAnalyzer()
        self.neo4j = neo4j_manager
        self.auto_approval_threshold = auto_approval_threshold

        # Weights for hybrid combination (aligns with design.md hints)
        self.hybrid_weights = {
            'similarity': 0.4,
            'temporal': 0.2,
            'keyword': 0.2,
            'entity': 0.2,
        }

    # ------------------------- Public API -------------------------
    def generate_suggestions(
        self,
        algorithm: str = 'hybrid',
        threshold: float = 0.3,
        time_window: int = 7,
        limit: int = 50,
        offset: int = 0,
        persist: bool = True,
    ) -> List[Dict[str, Any]]:
        """Generate suggestions using specified algorithm.

        Args:
            algorithm: one of {'similarity','temporal','keyword','entity','hybrid'}
            threshold: minimum confidence to include a suggestion
            time_window: days for temporal proximity
            limit: max results to return
            offset: offset into ranked suggestions
            persist: if True and Neo4j available, persist/update edges

        Returns a list of suggestion dicts compatible with existing frontend.
        """
        alg = algorithm.lower()
        conversations = self.analyzer.conversations
        if not conversations:
            return []

        if alg == 'similarity':
            suggestions = self._suggest_similarity(threshold)
        elif alg == 'temporal':
            suggestions = self._suggest_temporal(time_window_days=time_window, threshold=threshold)
        elif alg == 'keyword':
            suggestions = self._suggest_keyword(threshold)
        elif alg == 'entity':
            suggestions = self._suggest_entity(threshold)
        elif alg == 'hybrid':
            suggestions = self._suggest_hybrid(time_window_days=time_window, threshold=threshold)
        else:
            # Default to hybrid
            suggestions = self._suggest_hybrid(time_window_days=time_window, threshold=threshold)

        # Sort by confidence desc, then apply pagination
        suggestions.sort(key=lambda s: s.confidence, reverse=True)
        suggestions_page = suggestions[offset: offset + limit]

        # Persist and then filter out pairs already accepted/rejected
        if persist and self.neo4j and self.neo4j.driver:
            self._persist_suggestions(suggestions_page)
            suggestions_page = self._filter_already_reviewed(suggestions_page)

        return [s.to_dict() for s in suggestions_page]

    # ------------------------- Algorithms -------------------------
    def _suggest_similarity(self, threshold: float) -> List[Suggestion]:
        # Use existing analyzer suggestions for efficient top-k candidates
        raw = self.analyzer.suggest_links(min_similarity=threshold)
        suggestions: List[Suggestion] = []
        for s in raw:
            conf = float(s['similarity'])
            suggestions.append(Suggestion(
                from_id=s['from_id'],
                to_id=s['to_id'],
                from_title=s['from_title'],
                to_title=s['to_title'],
                reason=s.get('reason', 'Content similarity'),
                algorithm='similarity',
                confidence=conf,
                similarity=conf,
                common_topics=s.get('common_topics', []),
                common_entities=s.get('common_entities', []),
                status='suggested',
                auto_approved=conf >= self.auto_approval_threshold,
            ))
        return self._dedupe_pairs(suggestions)

    def _suggest_temporal(self, time_window_days: int, threshold: float) -> List[Suggestion]:
        window_seconds = time_window_days * 86400
        convs = self.analyzer.conversations
        convs_sorted = sorted([c for c in convs if c.create_time], key=lambda c: c.create_time)
        suggestions: List[Suggestion] = []

        # For each conversation, look forward/backward within the window
        for i, a in enumerate(convs_sorted):
            for j in range(i + 1, len(convs_sorted)):
                b = convs_sorted[j]
                gap = abs(b.create_time - a.create_time)
                if gap > window_seconds:
                    break  # further items will be even further away
                # Confidence decays with time gap within the window
                confidence = 1.0 - (gap / window_seconds)
                if confidence < threshold:
                    continue
                suggestions.append(Suggestion(
                    from_id=a.id,
                    to_id=b.id,
                    from_title=a.title,
                    to_title=b.title,
                    reason=f"Temporal proximity within {time_window_days}d",
                    algorithm='temporal',
                    confidence=float(confidence),
                    similarity=float(confidence),
                    time_gap_minutes=int(gap // 60),
                    status='suggested',
                    auto_approved=confidence >= self.auto_approval_threshold,
                ))

        return self._dedupe_pairs(suggestions)

    def _suggest_keyword(self, threshold: float) -> List[Suggestion]:
        # Build inverted index for topics
        from collections import defaultdict
        topic_to_ids: Dict[str, Set[str]] = defaultdict(set)
        id_to_conv: Dict[str, ConversationNode] = {}
        for c in self.analyzer.conversations:
            id_to_conv[c.id] = c
            for t in c.topics:
                topic_to_ids[t].add(c.id)

        # Candidate pairs from shared topics
        pairs: Dict[Tuple[str, str], Set[str]] = {}
        for topic, ids in topic_to_ids.items():
            ids_list = list(ids)
            for i in range(len(ids_list)):
                for j in range(i + 1, len(ids_list)):
                    a, b = sorted((ids_list[i], ids_list[j]))
                    key = (a, b)
                    if key not in pairs:
                        pairs[key] = set()
                    pairs[key].add(topic)

        suggestions: List[Suggestion] = []
        for (a_id, b_id), topics in pairs.items():
            a = id_to_conv[a_id]
            b = id_to_conv[b_id]
            # Jaccard-like score based on topic overlap
            union = set(a.topics) | set(b.topics)
            if not union:
                continue
            score = len(topics) / len(union)
            if score < threshold:
                continue
            suggestions.append(Suggestion(
                from_id=a.id,
                to_id=b.id,
                from_title=a.title,
                to_title=b.title,
                reason=f"Shared topics: {', '.join(list(topics)[:3])}",
                algorithm='keyword',
                confidence=float(score),
                similarity=float(score),
                common_topics=sorted(list(topics))[:10],
                status='suggested',
                auto_approved=score >= self.auto_approval_threshold,
            ))

        return self._dedupe_pairs(suggestions)

    def _suggest_entity(self, threshold: float) -> List[Suggestion]:
        from collections import defaultdict
        entity_to_ids: Dict[str, Set[str]] = defaultdict(set)
        id_to_conv: Dict[str, ConversationNode] = {}
        for c in self.analyzer.conversations:
            id_to_conv[c.id] = c
            for e in c.entities:
                entity_to_ids[str(e)].add(c.id)

        pairs: Dict[Tuple[str, str], Set[str]] = {}
        for entity, ids in entity_to_ids.items():
            ids_list = list(ids)
            for i in range(len(ids_list)):
                for j in range(i + 1, len(ids_list)):
                    a, b = sorted((ids_list[i], ids_list[j]))
                    key = (a, b)
                    if key not in pairs:
                        pairs[key] = set()
                    pairs[key].add(entity)

        suggestions: List[Suggestion] = []
        for (a_id, b_id), entities in pairs.items():
            a = id_to_conv[a_id]
            b = id_to_conv[b_id]
            union = set(map(str, a.entities)) | set(map(str, b.entities))
            if not union:
                continue
            score = len(entities) / len(union)
            if score < threshold:
                continue
            suggestions.append(Suggestion(
                from_id=a.id,
                to_id=b.id,
                from_title=a.title,
                to_title=b.title,
                reason=f"Shared entities: {', '.join(list(entities)[:2])}",
                algorithm='entity',
                confidence=float(score),
                similarity=float(score),
                common_entities=sorted(list(entities))[:10],
                status='suggested',
                auto_approved=score >= self.auto_approval_threshold,
            ))

        return self._dedupe_pairs(suggestions)

    def _suggest_hybrid(self, time_window_days: int, threshold: float) -> List[Suggestion]:
        # Precompute maps for quick lookup
        sim_sugs = {self._pair_key(s.from_id, s.to_id): s for s in self._suggest_similarity(0.0)}
        tmp_sugs = {self._pair_key(s.from_id, s.to_id): s for s in self._suggest_temporal(time_window_days, 0.0)}
        key_sugs = {self._pair_key(s.from_id, s.to_id): s for s in self._suggest_keyword(0.0)}
        ent_sugs = {self._pair_key(s.from_id, s.to_id): s for s in self._suggest_entity(0.0)}

        # Union of pairs
        keys = set(sim_sugs.keys()) | set(tmp_sugs.keys()) | set(key_sugs.keys()) | set(ent_sugs.keys())

        suggestions: List[Suggestion] = []
        for key in keys:
            sim = sim_sugs.get(key)
            tmp = tmp_sugs.get(key)
            kyw = key_sugs.get(key)
            ent = ent_sugs.get(key)

            # Any representative to pull titles/ids from
            rep = sim or tmp or kyw or ent
            if not rep:
                continue

            sim_score = sim.confidence if sim else 0.0
            tmp_score = tmp.confidence if tmp else 0.0
            key_score = kyw.confidence if kyw else 0.0
            ent_score = ent.confidence if ent else 0.0

            combined = (
                self.hybrid_weights['similarity'] * sim_score +
                self.hybrid_weights['temporal'] * tmp_score +
                self.hybrid_weights['keyword'] * key_score +
                self.hybrid_weights['entity'] * ent_score
            )

            if combined < threshold:
                continue

            reason_parts = []
            if sim and sim.reason:
                reason_parts.append('similarity')
            if tmp and tmp.reason:
                reason_parts.append('temporal')
            if kyw and kyw.reason:
                reason_parts.append('keyword')
            if ent and ent.reason:
                reason_parts.append('entity')

            suggestions.append(Suggestion(
                from_id=rep.from_id,
                to_id=rep.to_id,
                from_title=rep.from_title,
                to_title=rep.to_title,
                reason=f"Hybrid evidence: {', '.join(reason_parts)}",
                algorithm='hybrid',
                confidence=float(combined),
                similarity=float(combined),
                common_topics=(sim.common_topics if sim else kyw.common_topics if kyw else None),
                common_entities=(sim.common_entities if sim else ent.common_entities if ent else None),
                time_gap_minutes=(tmp.time_gap_minutes if tmp else None),
                status='suggested',
                auto_approved=combined >= self.auto_approval_threshold,
            ))

        return self._dedupe_pairs(suggestions)

    # ------------------------- Persistence -------------------------
    def _persist_suggestions(self, suggestions: List[Suggestion]) -> None:
        # Store/merge SIMILAR_TO edges with algorithm/score metadata
        for s in suggestions:
            try:
                query = """
                MATCH (a:Conversation {id: $from_id})
                MATCH (b:Conversation {id: $to_id})
                MERGE (a)-[r:SIMILAR_TO]->(b)
                SET r.score = $score,
                    r.similarity = coalesce(r.similarity, $similarity),
                    r.algorithm = $algorithm,
                    r.reason = $reason,
                    r.status = coalesce(r.status, 'suggested'),
                    r.updated_at = datetime(),
                    r.auto_approved = coalesce(r.auto_approved, $auto_approved)
                RETURN r.status AS status
                """
                result = self.neo4j.execute_single_query(
                    query,
                    from_id=s.from_id,
                    to_id=s.to_id,
                    score=float(s.confidence),
                    similarity=float(s.similarity if s.similarity is not None else s.confidence),
                    reason=s.reason,
                    algorithm=s.algorithm,
                    auto_approved=bool(s.auto_approved),
                ) if self.neo4j and self.neo4j.driver else None

                if result and 'status' in result:
                    s.status = result['status']
            except Exception:
                # Fail-safe: keep returning suggestions even if DB write fails
                pass

    def _filter_already_reviewed(self, suggestions: List[Suggestion]) -> List[Suggestion]:
        """Remove suggestions that already have accepted/rejected status in DB."""
        if not suggestions:
            return suggestions
        try:
            pairs = [{'from_id': s.from_id, 'to_id': s.to_id} for s in suggestions]
            query = """
            UNWIND $pairs AS p
            MATCH (a:Conversation {id:p.from_id}), (b:Conversation {id:p.to_id})
            OPTIONAL MATCH (a)-[r:SIMILAR_TO]-(b)
            WITH p, collect(r.status) AS statuses
            RETURN p.from_id AS from_id, p.to_id AS to_id,
                   any(x IN statuses WHERE x = 'accepted') AS has_accepted,
                   any(x IN statuses WHERE x = 'rejected') AS has_rejected
            """
            rows = self.neo4j.execute_query(query, pairs=pairs)
            blocked = set()
            for row in rows or []:
                if row.get('has_accepted') or row.get('has_rejected'):
                    blocked.add((row['from_id'], row['to_id']))
                    blocked.add((row['to_id'], row['from_id']))
            return [s for s in suggestions if (s.from_id, s.to_id) not in blocked]
        except Exception:
            return suggestions

    # ------------------------- Utilities -------------------------
    @staticmethod
    def _pair_key(a: str, b: str) -> Tuple[str, str]:
        return tuple(sorted((a, b)))

    @staticmethod
    def _dedupe_pairs(suggestions: List[Suggestion]) -> List[Suggestion]:
        seen: Set[Tuple[str, str]] = set()
        out: List[Suggestion] = []
        for s in suggestions:
            key = IntelligentSuggestionEngine._pair_key(s.from_id, s.to_id)
            if key in seen:
                continue
            seen.add(key)
            out.append(s)
        return out
