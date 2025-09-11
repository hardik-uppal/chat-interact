from neo4j import GraphDatabase
from typing import Dict, List, Any, Optional
import json
from datetime import datetime
import logging

class EnhancedNeo4jManager:
    """Enhanced Neo4j manager with new functionality for edge types and analytics"""
    
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="password123"):
        self.driver = None
        self.uri = uri
        self.user = user
        self.password = password
        self.logger = logging.getLogger(__name__)
        
    def connect(self):
        """Connect to Neo4j database"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Test connection
            with self.driver.session() as session:
                result = session.run("RETURN 1")
                result.single()
            self.logger.info("Connected to Neo4j successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to Neo4j: {e}")
            return False
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
    
    def execute_query(self, query: str, **params):
        """Execute Cypher query with parameters"""
        with self.driver.session() as session:
            result = session.run(query, **params)
            return [record.data() for record in result]
    
    def execute_single_query(self, query: str, **params):
        """Execute query and return single result"""
        with self.driver.session() as session:
            result = session.run(query, **params)
            record = result.single()
            return record.data() if record else None
    
    def create_standardized_timestamp_index(self):
        """Create standardized timestamp field for all conversations"""
        query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NULL AND c.create_time IS NOT NULL
        SET c.timestamp = datetime({epochSeconds: toInteger(c.create_time)})
        """
        self.execute_query(query)
        
        # Create index
        index_query = "CREATE INDEX conversation_timestamp_idx IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp)"
        try:
            self.execute_query(index_query)
            self.logger.info("Created timestamp index")
        except Exception as e:
            self.logger.warning(f"Index may already exist: {e}")
    
    def create_performance_indexes(self):
        """Create performance indexes for common queries"""
        indexes = [
            "CREATE INDEX conversation_id_idx IF NOT EXISTS FOR (c:Conversation) ON (c.id)",
            "CREATE INDEX conversation_title_idx IF NOT EXISTS FOR (c:Conversation) ON (c.title)",
            "CREATE INDEX conversation_word_count_idx IF NOT EXISTS FOR (c:Conversation) ON (c.word_count)",
            "CREATE INDEX topic_name_idx IF NOT EXISTS FOR (t:Topic) ON (t.name)",
            "CREATE INDEX entity_name_idx IF NOT EXISTS FOR (e:Entity) ON (e.name)",
            "CREATE INDEX similarity_score_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.similarity)",
            "CREATE INDEX similarity_status_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.status)"
        ]
        
        for index_query in indexes:
            try:
                self.execute_query(index_query)
                self.logger.info(f"Created index: {index_query.split('FOR')[1].split('ON')[0].strip()}")
            except Exception as e:
                self.logger.warning(f"Index creation failed or already exists: {e}")

    def create_near_indexes(self):
        """Create helpful indexes for NEAR relationships"""
        indexes = [
            "CREATE INDEX near_window_idx IF NOT EXISTS FOR ()-[r:NEAR]-() ON (r.window)",
            "CREATE INDEX near_gap_idx IF NOT EXISTS FOR ()-[r:NEAR]-() ON (r.gap_minutes)"
        ]
        for index_query in indexes:
            try:
                self.execute_query(index_query)
                self.logger.info("Created NEAR relationship index")
            except Exception as e:
                self.logger.warning(f"NEAR index may already exist: {e}")
    
    def get_conversation_count(self) -> int:
        """Get total number of conversations"""
        result = self.execute_single_query("MATCH (c:Conversation) RETURN count(c) as count")
        return result['count'] if result else 0
    
    def get_edge_count(self, edge_type: str = None) -> int:
        """Get count of edges, optionally filtered by type"""
        if edge_type:
            query = f"MATCH ()-[r:{edge_type}]-() RETURN count(r) as count"
        else:
            query = "MATCH ()-[r]-() RETURN count(r) as count"
        
        result = self.execute_single_query(query)
        return result['count'] if result else 0
    
    def get_analytics_data(self) -> Dict[str, Any]:
        """Get comprehensive analytics data"""
        analytics = {}
        
        # Basic counts
        analytics['conversation_count'] = self.get_conversation_count()
        analytics['total_edges'] = self.get_edge_count()
        analytics['similarity_edges'] = self.get_edge_count('SIMILAR_TO')
        # Alias for UI compatibility
        analytics['similarity_relationships'] = analytics['similarity_edges']
        
        # Topic and entity counts
        topic_result = self.execute_single_query("MATCH (t:Topic) RETURN count(t) as count")
        analytics['topic_count'] = topic_result['count'] if topic_result else 0
        
        entity_result = self.execute_single_query("MATCH (e:Entity) RETURN count(e) as count")
        analytics['entity_count'] = entity_result['count'] if entity_result else 0
        
        # Feedback statistics
        feedback_stats = self.get_feedback_statistics()
        analytics['feedback_stats'] = feedback_stats
        
        # Date range
        date_range = self.get_date_range()
        analytics['date_range'] = date_range
        
        return analytics
    
    def get_feedback_statistics(self) -> Dict[str, int]:
        """Get feedback statistics for similarity relationships"""
        query = """
        MATCH ()-[r:SIMILAR_TO]->()
        RETURN r.status as status, count(r) as count
        """
        
        results = self.execute_query(query)
        stats = {'accepted': 0, 'rejected': 0, 'pending': 0}
        
        for result in results:
            status = result.get('status', 'pending')
            count = result.get('count', 0)
            if status in stats:
                stats[status] = count
            else:
                stats['pending'] += count
        
        return stats
    
    def get_date_range(self) -> Dict[str, str]:
        """Get the date range of conversations"""
        query = """
        MATCH (c:Conversation)
        WITH CASE 
                WHEN c.timestamp IS NOT NULL THEN c.timestamp
                WHEN c.create_time IS NOT NULL THEN datetime({epochSeconds: toInteger(c.create_time)})
                WHEN c.update_time IS NOT NULL THEN datetime({epochSeconds: toInteger(c.update_time)})
                ELSE NULL
             END AS ts
        WHERE ts IS NOT NULL
        RETURN min(ts) as earliest, max(ts) as latest
        """
        
        result = self.execute_single_query(query)
        if result and result['earliest'] and result['latest']:
            return {
                'earliest': result['earliest'].strftime('%Y-%m-%d'),
                'latest': result['latest'].strftime('%Y-%m-%d')
            }
        return {'earliest': 'Unknown', 'latest': 'Unknown'}
    
    def get_top_topics(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top topics by frequency"""
        query = """
        MATCH (t:Topic)<-[:DISCUSSES]-(c:Conversation)
        RETURN t.name as topic, count(c) as frequency
        ORDER BY frequency DESC
        LIMIT $limit
        """
        
        return self.execute_query(query, limit=limit)
    
    def backup_database(self, backup_path: str = None) -> bool:
        """Create a backup of the database"""
        if not backup_path:
            backup_path = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            # Export all nodes and relationships
            nodes_query = """
            MATCH (n)
            RETURN labels(n) as labels, properties(n) as properties
            """
            
            relationships_query = """
            MATCH (a)-[r]->(b)
            RETURN labels(a) as from_labels, properties(a) as from_props,
                   type(r) as rel_type, properties(r) as rel_props,
                   labels(b) as to_labels, properties(b) as to_props
            """
            
            nodes = self.execute_query(nodes_query)
            relationships = self.execute_query(relationships_query)
            
            backup_data = {
                'timestamp': datetime.now().isoformat(),
                'nodes': nodes,
                'relationships': relationships
            }
            
            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            self.logger.info(f"Database backup created: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Backup failed: {e}")
            return False
    
    def clear_database(self):
        """Clear all nodes and relationships (for fresh start)"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            self.logger.info("Database cleared")
    
    def create_conversation_nodes(self, conversations: List[Any]):
        """Create conversation nodes in Neo4j"""
        with self.driver.session() as session:
            for conv in conversations:
                query = """
                CREATE (c:Conversation {
                    id: $id,
                    title: $title,
                    content: $content,
                    create_time: $create_time,
                    update_time: $update_time,
                    word_count: $word_count,
                    timestamp: datetime({epochSeconds: toInteger($create_time)})
                })
                """
                
                session.run(query,
                    id=conv.id,
                    title=conv.title,
                    content=conv.content,
                    create_time=int(conv.create_time) if conv.create_time else 0,
                    update_time=int(conv.update_time) if conv.update_time else 0,
                    word_count=conv.word_count
                )
        
        self.logger.info(f"Created {len(conversations)} conversation nodes")
    
    def create_topic_nodes_and_relationships(self, conversations: List[Any]):
        """Create topic nodes and DISCUSSES relationships"""
        with self.driver.session() as session:
            # Create topic nodes
            topics = set()
            for conv in conversations:
                topics.update(conv.topics)
            
            for topic in topics:
                query = "MERGE (t:Topic {name: $name})"
                session.run(query, name=topic)
            
            # Create relationships
            for conv in conversations:
                for topic in conv.topics:
                    query = """
                    MATCH (c:Conversation {id: $conv_id})
                    MATCH (t:Topic {name: $topic})
                    MERGE (c)-[:DISCUSSES]->(t)
                    """
                    session.run(query, conv_id=conv.id, topic=topic)
        
        self.logger.info(f"Created topic nodes and relationships")
    
    def create_entity_nodes_and_relationships(self, conversations: List[Any]):
        """Create entity nodes and MENTIONS relationships"""
        with self.driver.session() as session:
            # Create entity nodes
            entities = {}
            for conv in conversations:
                for entity in conv.entities:
                    entities[entity['text']] = entity['label']
            
            for entity_text, entity_type in entities.items():
                query = "MERGE (e:Entity {name: $name, type: $type})"
                session.run(query, name=entity_text, type=entity_type)
            
            # Create relationships
            for conv in conversations:
                for entity in conv.entities:
                    query = """
                    MATCH (c:Conversation {id: $conv_id})
                    MATCH (e:Entity {name: $entity_name})
                    MERGE (c)-[:MENTIONS]->(e)
                    """
                    session.run(query, conv_id=conv.id, entity_name=entity['text'])
        
        self.logger.info(f"Created entity nodes and relationships")
    
    def create_similarity_relationships(self, suggestions: List[Dict[str, Any]]):
        """Create SIMILAR_TO relationships from suggestions"""
        with self.driver.session() as session:
            for suggestion in suggestions:
                query = """
                MATCH (c1:Conversation {id: $from_id})
                MATCH (c2:Conversation {id: $to_id})
                MERGE (c1)-[r:SIMILAR_TO]->(c2)
                SET r.similarity = $similarity,
                    r.reason = $reason,
                    r.status = 'suggested',
                    r.created_at = datetime(),
                    r.common_topics = $common_topics
                """
                
                session.run(query,
                    from_id=suggestion['from_id'],
                    to_id=suggestion['to_id'],
                    similarity=suggestion['similarity'],
                    reason=suggestion['reason'],
                    common_topics=suggestion.get('common_topics', [])
                )
        
        self.logger.info(f"Created {len(suggestions)} similarity relationships")
    
    def update_similarity_status(self, from_id: str, to_id: str, status: str, feedback_reason: str = None):
        """Update the status of a similarity relationship"""
        query = """
        MATCH (c1:Conversation {id: $from_id})-[r:SIMILAR_TO]->(c2:Conversation {id: $to_id})
        SET r.status = $status,
            r.feedback_time = datetime(),
            r.feedback_reason = $feedback_reason
        RETURN r
        """
        
        result = self.execute_query(query, 
            from_id=from_id, 
            to_id=to_id, 
            status=status, 
            feedback_reason=feedback_reason
        )
        
        return len(result) > 0
