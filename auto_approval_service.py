"""
Auto-Approval Service
Processes and approves high-confidence suggestions based on thresholds.
Supports both in-memory suggestion lists and Neo4j-stored suggestion edges.
"""

from typing import List, Dict, Any, Optional
from enhanced_neo4j_manager import EnhancedNeo4jManager


class AutoApprovalService:
    def __init__(self, neo4j_manager: EnhancedNeo4jManager, default_threshold: float = 0.85):
        self.neo4j = neo4j_manager
        self.default_threshold = default_threshold

    def get_candidates(self, threshold: Optional[float] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Return auto-approval candidate edges from Neo4j."""
        t = float(threshold) if threshold is not None else self.default_threshold
        if not (self.neo4j and self.neo4j.driver):
            return []

        query = """
        MATCH (c1:Conversation)-[r:SIMILAR_TO {status:'suggested'}]->(c2:Conversation)
        WHERE coalesce(r.score, r.similarity, 0.0) >= $threshold
        RETURN c1.id AS from_id, c1.title AS from_title,
               c2.id AS to_id, c2.title AS to_title,
               coalesce(r.score, r.similarity, 0.0) AS score,
               r.algorithm AS algorithm
        ORDER BY score DESC
        LIMIT $limit
        """
        return self.neo4j.execute_query(query, threshold=t, limit=limit)

    def process_auto_approvals(self, suggestions: Optional[List[Dict[str, Any]]] = None, threshold: Optional[float] = None) -> List[Dict[str, Any]]:
        """Approve suggestions meeting the threshold.

        - If `suggestions` are provided, only approve those pairs in the list.
        - Otherwise, approve all DB candidates above threshold.
        Returns the list of approved items (from_id/to_id ...).
        """
        t = float(threshold) if threshold is not None else self.default_threshold

        approved: List[Dict[str, Any]] = []

        if not (self.neo4j and self.neo4j.driver):
            # No DB: still return which would be approved based on input list
            if suggestions:
                for s in suggestions:
                    score = float(s.get('confidence', s.get('similarity', 0.0)))
                    if score >= t:
                        approved.append(s)
            return approved

        if suggestions is not None:
            # Approve only provided suggestions if they meet threshold
            for s in suggestions:
                from_id = s.get('from_id')
                to_id = s.get('to_id')
                score = float(s.get('confidence', s.get('similarity', 0.0)))
                if not from_id or not to_id:
                    continue
                if score < t:
                    continue
                query = """
                MATCH (a:Conversation {id:$from_id})-[r:SIMILAR_TO]->(b:Conversation {id:$to_id})
                SET r.status = 'accepted',
                    r.auto_approved = true,
                    r.auto_approved_at = datetime(),
                    r.approval_method = 'auto_threshold'
                RETURN a.id AS from_id, b.id AS to_id
                """
                res = self.neo4j.execute_single_query(query, from_id=from_id, to_id=to_id)
                if res:
                    approved.append({'from_id': res['from_id'], 'to_id': res['to_id']})
        else:
            # Approve all candidates over threshold
            query = """
            MATCH (a:Conversation)-[r:SIMILAR_TO {status:'suggested'}]->(b:Conversation)
            WHERE coalesce(r.score, r.similarity, 0.0) >= $threshold
            SET r.status = 'accepted',
                r.auto_approved = true,
                r.auto_approved_at = datetime(),
                r.approval_method = 'auto_threshold'
            RETURN a.id AS from_id, b.id AS to_id
            """
            rows = self.neo4j.execute_query(query, threshold=t)
            approved.extend(rows or [])

        return approved

