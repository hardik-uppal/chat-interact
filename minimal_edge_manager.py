from datetime import datetime, timedelta
import logging
from typing import List, Dict, Any, Optional
from enhanced_neo4j_manager import EnhancedNeo4jManager

class MinimalEdgeManager:
    """Implements the minimal starter set of edges for immediate value"""
    
    def __init__(self, neo4j_manager: EnhancedNeo4jManager):
        self.neo4j = neo4j_manager
        self.version = "starter_v1.0"
        self.logger = logging.getLogger(__name__)
    
    def initialize_minimal_edges(self, conversations=None):
        """Initialize the minimal but powerful edge set"""
        self.logger.info("Starting minimal edge creation...")
        
        try:
            # Step 1: Ensure timestamp standardization
            self.neo4j.create_standardized_timestamp_index()
            self.neo4j.create_performance_indexes()
            self.neo4j.create_near_indexes()
            
            # Step 2: Create core edges
            self.create_next_edges()
            self.create_near_edges_daily()
            self.create_similarity_edges_enhanced()
            self.create_keyword_mentions()
            self.create_mentions_entity_edges()
            self.create_rephrase_detection()
            
            self.logger.info("Minimal edge set created successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating minimal edges: {e}")
            return False
    
    def create_next_edges(self):
        """Create chronological NEXT edges"""
        self.logger.info("Creating NEXT edges...")
        
        query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NOT NULL
        WITH c ORDER BY c.timestamp
        WITH collect(c) AS conversations
        UNWIND range(0, size(conversations)-2) AS i
        WITH conversations[i] AS current, conversations[i+1] AS next
        MERGE (current)-[r:NEXT]->(next)
        SET r.gap_minutes = duration.between(current.timestamp, next.timestamp).minutes,
            r.day_bucket = date(current.timestamp),
            r.source = 'system',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} NEXT edges")
        return count
    
    def create_near_edges_daily(self):
        """Create NEAR edges (undirected) within the same day with window property"""
        self.logger.info("Creating NEAR edges (daily window)...")
        
        query = """
        MATCH (c1:Conversation), (c2:Conversation)
        WHERE c1.timestamp IS NOT NULL 
          AND c2.timestamp IS NOT NULL
          AND c1 <> c2
          AND date(c1.timestamp) = date(c2.timestamp)
          AND duration.between(c1.timestamp, c2.timestamp).minutes <= 1440
        WITH c1, c2, duration.between(c1.timestamp, c2.timestamp).minutes AS gap_minutes
        WHERE gap_minutes > 0
        MERGE (c1)-[r:NEAR {window: 'day'}]-(c2)
        SET r.gap_minutes = gap_minutes,
            r.day_bucket = date(c1.timestamp),
            r.source = 'system',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} NEAR edges (daily)")
        return count
    
    def create_similarity_edges_enhanced(self):
        """Enhance existing SIMILAR_TO edges with additional metadata"""
        self.logger.info("Enhancing SIMILAR_TO edges...")
        
        # Add version and metadata to existing similarity edges
        query = """
        MATCH (c1:Conversation)-[r:SIMILAR_TO]->(c2:Conversation)
        WHERE r.version IS NULL
        SET r.version = $version,
            r.enhanced_at = datetime(),
            r.confidence_level = CASE 
                WHEN r.similarity >= 0.8 THEN 'high'
                WHEN r.similarity >= 0.6 THEN 'medium'
                ELSE 'low'
            END,
            r.auto_approved = CASE 
                WHEN r.similarity >= 0.85 AND r.status = 'suggested' THEN true
                ELSE false
            END
        RETURN count(r) AS edges_enhanced
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_enhanced'] if result else 0
        self.logger.info(f"Enhanced {count} SIMILAR_TO edges")
        
        # Auto-approve high confidence suggestions
        auto_approve_query = """
        MATCH (c1:Conversation)-[r:SIMILAR_TO]->(c2:Conversation)
        WHERE r.auto_approved = true AND r.status = 'suggested'
        SET r.status = 'accepted',
            r.auto_approved_at = datetime(),
            r.approval_method = 'auto_threshold'
        RETURN count(r) AS auto_approved
        """
        
        auto_result = self.neo4j.execute_query(auto_approve_query)
        auto_count = auto_result[0]['auto_approved'] if auto_result else 0
        self.logger.info(f"Auto-approved {auto_count} high confidence suggestions")
        
        return count
    
    def create_keyword_mentions(self):
        """Create MENTIONS edges for important keywords"""
        self.logger.info("Creating keyword MENTIONS edges...")
        
        # Extract important keywords from conversation content
        query = """
        MATCH (c:Conversation)
        WHERE c.content IS NOT NULL
        WITH c, 
             [word IN split(toLower(c.content), ' ') 
              WHERE size(word) > 4 
              AND NOT word IN ['that', 'this', 'with', 'from', 'they', 'were', 'been', 'have', 'will', 'would', 'could', 'should']
             ] AS keywords
        UNWIND keywords AS keyword
        WITH keyword, collect(DISTINCT c) AS conversations
        WHERE size(conversations) >= 2 AND size(conversations) <= 20
        MERGE (k:Keyword {name: keyword})
        SET k.frequency = size(conversations),
            k.created_at = datetime(),
            k.version = $version
        WITH k, conversations
        UNWIND conversations AS c
        MERGE (c)-[r:MENTIONS]->(k)
        SET r.source = 'system',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(DISTINCT k) AS keywords_created, count(r) AS mentions_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        if result:
            keywords = result[0]['keywords_created']
            mentions = result[0]['mentions_created']
            self.logger.info(f"Created {keywords} keywords with {mentions} MENTIONS edges")
            return mentions
        return 0

    def create_mentions_entity_edges(self) -> int:
        """Create MENTIONS_ENTITY edges from existing MENTIONS->Entity links"""
        self.logger.info("Creating MENTIONS_ENTITY edges from existing Entity mentions...")
        query = """
        MATCH (c:Conversation)-[:MENTIONS]->(e:Entity)
        MERGE (c)-[r:MENTIONS_ENTITY]->(e)
        SET r.weight = coalesce(r.weight, 1.0),
            r.confidence = coalesce(r.confidence, 0.8),
            r.source = 'system',
            r.version = $version,
            r.created_at = coalesce(r.created_at, datetime())
        RETURN count(r) AS created
        """
        result = self.neo4j.execute_query(query, version=self.version)
        created = result[0]['created'] if result else 0
        self.logger.info(f"Created {created} MENTIONS_ENTITY edges")
        return created
    
    def create_rephrase_detection(self):
        """Create REPHRASE_OF edges for similar conversations with high overlap"""
        self.logger.info("Creating REPHRASE_OF edges...")
        
        query = """
        MATCH (c1:Conversation)-[s:SIMILAR_TO]->(c2:Conversation)
        WHERE s.similarity >= 0.9 
          AND abs(c1.word_count - c2.word_count) <= 100
          AND duration.between(c1.timestamp, c2.timestamp).hours <= 24
        MERGE (c1)-[r:REPHRASE_OF]->(c2)
        SET r.similarity_score = s.similarity,
            r.word_count_diff = abs(c1.word_count - c2.word_count),
            r.time_gap_hours = duration.between(c1.timestamp, c2.timestamp).hours,
            r.confidence = CASE 
                WHEN s.similarity >= 0.95 THEN 'very_high'
                WHEN s.similarity >= 0.92 THEN 'high'
                ELSE 'medium'
            END,
            r.source = 'system',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS rephrases_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['rephrases_created'] if result else 0
        self.logger.info(f"Created {count} REPHRASE_OF edges")
        return count
    
    def get_edge_statistics(self) -> Dict[str, int]:
        """Get statistics for all edge types created by this manager"""
        edge_types = ['NEXT', 'NEAR', 'SIMILAR_TO', 'MENTIONS', 'REPHRASE_OF']
        stats = {}
        
        for edge_type in edge_types:
            count = self.neo4j.get_edge_count(edge_type)
            stats[edge_type] = count
        
        # Get keyword count
        keyword_result = self.neo4j.execute_single_query("MATCH (k:Keyword) RETURN count(k) as count")
        stats['keywords'] = keyword_result['count'] if keyword_result else 0
        
        return stats
    
    def get_auto_approval_candidates(self, threshold: float = 0.85) -> List[Dict[str, Any]]:
        """Get similarity relationships that are candidates for auto-approval"""
        query = """
        MATCH (c1:Conversation)-[r:SIMILAR_TO]->(c2:Conversation)
        WHERE r.similarity >= $threshold 
          AND r.status = 'suggested'
          AND r.auto_approved IS NULL
        RETURN c1.id as from_id, c1.title as from_title,
               c2.id as to_id, c2.title as to_title,
               r.similarity as similarity, r.reason as reason
        ORDER BY r.similarity DESC
        LIMIT 50
        """
        
        return self.neo4j.execute_query(query, threshold=threshold)
    
    def auto_approve_suggestions(self, threshold: float = 0.85) -> int:
        """Auto-approve high confidence suggestions"""
        query = """
        MATCH (c1:Conversation)-[r:SIMILAR_TO]->(c2:Conversation)
        WHERE r.similarity >= $threshold 
          AND r.status = 'suggested'
        SET r.status = 'accepted',
            r.auto_approved = true,
            r.auto_approved_at = datetime(),
            r.approval_method = 'auto_threshold'
        RETURN count(r) as approved_count
        """
        
        result = self.neo4j.execute_single_query(query, threshold=threshold)
        count = result['approved_count'] if result else 0
        self.logger.info(f"Auto-approved {count} suggestions with similarity >= {threshold}")
        return count
    
    def cleanup_low_quality_edges(self):
        """Remove low-quality edges that don't provide value"""
        self.logger.info("Cleaning up low-quality edges...")
        
        # Remove NEAR edges with very large gaps (likely not meaningful)
        cleanup_queries = [
            """
            MATCH ()-[r:NEAR]->()
            WHERE r.gap_minutes > 720  // More than 12 hours
            DELETE r
            """,
            """
            MATCH ()-[r:MENTIONS]->(k:Keyword)
            WHERE k.frequency < 2  // Keywords mentioned in only 1 conversation
            DELETE r, k
            """,
            """
            MATCH (c1)-[r:REPHRASES]->(c2)
            WHERE r.similarity_score < 0.9  // Lower than expected for rephrases
            DELETE r
            """
        ]
        
        total_deleted = 0
        for query in cleanup_queries:
            result = self.neo4j.execute_query(query)
            # Note: DELETE queries don't return counts in the same way
            
        self.logger.info("Completed edge cleanup")
        return total_deleted
