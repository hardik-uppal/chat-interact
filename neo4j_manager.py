from neo4j import GraphDatabase
from typing import Dict, List, Any
import json
from datetime import datetime


class Neo4jManager:
    """Manages Neo4j database operations for conversation graphs"""
    
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="password123"):
        self.driver = None
        self.uri = uri
        self.user = user
        self.password = password
        
    def connect(self):
        """Connect to Neo4j database"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Test connection
            with self.driver.session() as session:
                result = session.run("RETURN 1")
                result.single()
            print("Connected to Neo4j successfully")
            return True
        except Exception as e:
            print(f"Failed to connect to Neo4j: {e}")
            print("Make sure Neo4j is running and credentials are correct")
            return False
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
    
    def clear_database(self):
        """Clear all nodes and relationships (for fresh start)"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared")
    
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
                    created_date: $created_date
                })
                """
                
                session.run(query, 
                    id=conv.id,
                    title=conv.title,
                    content=conv.content[:1000],  # Limit content size for Neo4j
                    create_time=conv.create_time,
                    update_time=conv.update_time,
                    word_count=conv.word_count,
                    created_date=datetime.fromtimestamp(conv.create_time).strftime('%Y-%m-%d') if conv.create_time > 0 else 'Unknown'
                )
            
            print(f"Created {len(conversations)} conversation nodes")
    
    def create_topic_nodes_and_relationships(self, conversations: List[Any]):
        """Create topic nodes and link them to conversations"""
        with self.driver.session() as session:
            for conv in conversations:
                for topic in conv.topics:
                    # Create or merge topic node
                    session.run("""
                        MERGE (t:Topic {name: $topic})
                    """, topic=topic)
                    
                    # Create relationship
                    session.run("""
                        MATCH (c:Conversation {id: $conv_id})
                        MATCH (t:Topic {name: $topic})
                        MERGE (c)-[:DISCUSSES]->(t)
                    """, conv_id=conv.id, topic=topic)
            
            print("Created topic nodes and relationships")
    
    def create_entity_nodes_and_relationships(self, conversations: List[Any]):
        """Create entity nodes and link them to conversations"""
        with self.driver.session() as session:
            for conv in conversations:
                for entity in conv.entities[:5]:  # Limit entities to avoid clutter
                    # Determine entity type
                    entity_type = "Entity"
                    if "@" in entity:
                        entity_type = "Email"
                    elif entity.startswith("http"):
                        entity_type = "URL"
                    elif entity[0].isupper():
                        entity_type = "ProperNoun"
                    
                    # Create or merge entity node
                    session.run("""
                        MERGE (e:Entity {name: $entity, type: $entity_type})
                    """, entity=entity, entity_type=entity_type)
                    
                    # Create relationship
                    session.run("""
                        MATCH (c:Conversation {id: $conv_id})
                        MATCH (e:Entity {name: $entity})
                        MERGE (c)-[:MENTIONS]->(e)
                    """, conv_id=conv.id, entity=entity)
            
            print("Created entity nodes and relationships")
    
    def create_similarity_relationships(self, suggestions: List[Dict]):
        """Create similarity relationships between conversations"""
        with self.driver.session() as session:
            for suggestion in suggestions:
                if suggestion['similarity'] > 0.3:  # Only create for significant similarities
                    session.run("""
                        MATCH (c1:Conversation {id: $from_id})
                        MATCH (c2:Conversation {id: $to_id})
                        MERGE (c1)-[s:SIMILAR_TO {
                            similarity: $similarity,
                            reason: $reason,
                            status: 'suggested'
                        }]->(c2)
                    """, 
                        from_id=suggestion['from_id'],
                        to_id=suggestion['to_id'],
                        similarity=suggestion['similarity'],
                        reason=suggestion['reason']
                    )
            
            print(f"Created {len([s for s in suggestions if s['similarity'] > 0.3])} similarity relationships")
    
    def get_conversation_neighbors(self, conversation_id: str) -> Dict:
        """Get neighboring conversations and relationships"""
        with self.driver.session() as session:
            # Get similar conversations
            similar_query = """
            MATCH (c:Conversation {id: $conv_id})-[s:SIMILAR_TO]-(other:Conversation)
            RETURN other.id as id, other.title as title, s.similarity as similarity, 
                   s.reason as reason, s.status as status
            ORDER BY s.similarity DESC
            LIMIT 10
            """
            
            similar_result = session.run(similar_query, conv_id=conversation_id)
            similar_conversations = [dict(record) for record in similar_result]
            
            # Get shared topics
            topics_query = """
            MATCH (c:Conversation {id: $conv_id})-[:DISCUSSES]->(t:Topic)<-[:DISCUSSES]-(other:Conversation)
            WHERE c.id <> other.id
            RETURN other.id as id, other.title as title, t.name as shared_topic
            """
            
            topics_result = session.run(topics_query, conv_id=conversation_id)
            topic_connections = [dict(record) for record in topics_result]
            
            # Get shared entities
            entities_query = """
            MATCH (c:Conversation {id: $conv_id})-[:MENTIONS]->(e:Entity)<-[:MENTIONS]-(other:Conversation)
            WHERE c.id <> other.id
            RETURN other.id as id, other.title as title, e.name as shared_entity, e.type as entity_type
            """
            
            entities_result = session.run(entities_query, conv_id=conversation_id)
            entity_connections = [dict(record) for record in entities_result]
            
            return {
                'similar_conversations': similar_conversations,
                'topic_connections': topic_connections,
                'entity_connections': entity_connections
            }
    
    def update_relationship_feedback(self, from_id: str, to_id: str, feedback: str):
        """Update relationship based on user feedback"""
        from datetime import datetime
        timestamp = datetime.now().isoformat()
        
        with self.driver.session() as session:
            if feedback == 'accept':
                session.run("""
                    MATCH (c1:Conversation {id: $from_id})-[s:SIMILAR_TO]-(c2:Conversation {id: $to_id})
                    SET s.status = 'accepted',
                        s.feedback_timestamp = $timestamp,
                        s.feedback_count = COALESCE(s.feedback_count, 0) + 1
                """, from_id=from_id, to_id=to_id, timestamp=timestamp)
                
            elif feedback == 'reject':
                session.run("""
                    MATCH (c1:Conversation {id: $from_id})-[s:SIMILAR_TO]-(c2:Conversation {id: $to_id})
                    SET s.status = 'rejected',
                        s.feedback_timestamp = $timestamp,
                        s.feedback_count = COALESCE(s.feedback_count, 0) + 1
                """, from_id=from_id, to_id=to_id, timestamp=timestamp)
            
            print(f"Updated relationship feedback: {from_id} -> {to_id}: {feedback} at {timestamp}")
    
    def get_graph_statistics(self) -> Dict:
        """Get statistics about the graph"""
        with self.driver.session() as session:
            stats = {}
            
            # Count nodes
            result = session.run("MATCH (c:Conversation) RETURN count(c) as count")
            stats['conversation_count'] = result.single()['count']
            
            result = session.run("MATCH (t:Topic) RETURN count(t) as count")
            stats['topic_count'] = result.single()['count']
            
            result = session.run("MATCH (e:Entity) RETURN count(e) as count")
            stats['entity_count'] = result.single()['count']
            
            # Count relationships
            result = session.run("MATCH ()-[s:SIMILAR_TO]->() RETURN count(s) as count")
            stats['similarity_relationships'] = result.single()['count']
            
            result = session.run("MATCH ()-[d:DISCUSSES]->() RETURN count(d) as count")
            stats['discusses_relationships'] = result.single()['count']
            
            result = session.run("MATCH ()-[m:MENTIONS]->() RETURN count(m) as count")
            stats['mentions_relationships'] = result.single()['count']
            
            # Get feedback statistics
            result = session.run("""
                MATCH ()-[s:SIMILAR_TO]->()
                WHERE s.status IS NOT NULL
                RETURN s.status as status, count(*) as count
            """)
            feedback_stats = {record['status']: record['count'] for record in result}
            stats['feedback_stats'] = feedback_stats
            
            return stats
    
    def get_top_topics_and_entities(self) -> Dict:
        """Get most connected topics and entities"""
        with self.driver.session() as session:
            # Top topics by connection count
            topics_result = session.run("""
                MATCH (t:Topic)<-[:DISCUSSES]-(c:Conversation)
                RETURN t.name as topic, count(c) as conversation_count
                ORDER BY conversation_count DESC
                LIMIT 10
            """)
            top_topics = [dict(record) for record in topics_result]
            
            # Top entities by connection count
            entities_result = session.run("""
                MATCH (e:Entity)<-[:MENTIONS]-(c:Conversation)
                RETURN e.name as entity, e.type as type, count(c) as conversation_count
                ORDER BY conversation_count DESC
                LIMIT 10
            """)
            top_entities = [dict(record) for record in entities_result]
            
            return {
                'top_topics': top_topics,
                'top_entities': top_entities
            }
    
    def get_detailed_feedback_analytics(self) -> Dict:
        """Get detailed feedback analytics"""
        with self.driver.session() as session:
            # Get feedback over time
            feedback_timeline = session.run("""
                MATCH ()-[s:SIMILAR_TO]->()
                WHERE s.status IS NOT NULL AND s.feedback_timestamp IS NOT NULL
                RETURN s.status as status, s.feedback_timestamp as timestamp, s.similarity as similarity
                ORDER BY s.feedback_timestamp DESC
                LIMIT 50
            """)
            
            # Get most accepted/rejected similarity ranges
            similarity_ranges = session.run("""
                MATCH ()-[s:SIMILAR_TO]->()
                WHERE s.status IS NOT NULL
                WITH s.status as status, 
                     CASE 
                         WHEN s.similarity >= 0.8 THEN '80-100%'
                         WHEN s.similarity >= 0.6 THEN '60-80%'
                         WHEN s.similarity >= 0.4 THEN '40-60%'
                         WHEN s.similarity >= 0.2 THEN '20-40%'
                         ELSE '0-20%'
                     END as similarity_range
                RETURN similarity_range, status, count(*) as count
                ORDER BY similarity_range, status
            """)
            
            # Get conversations with most feedback
            most_feedback_conversations = session.run("""
                MATCH (c:Conversation)-[s:SIMILAR_TO]-()
                WHERE s.status IS NOT NULL
                RETURN c.id as conv_id, c.title as title, count(s) as feedback_count
                ORDER BY feedback_count DESC
                LIMIT 10
            """)
            
            return {
                'feedback_timeline': [dict(record) for record in feedback_timeline],
                'similarity_ranges': [dict(record) for record in similarity_ranges],
                'most_feedback_conversations': [dict(record) for record in most_feedback_conversations]
            }


class ZKNeo4jManager:
    """Helper methods for the Zettelkasten build pipeline."""

    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def ensure_constraints(self) -> None:
        with self.driver.session() as session:
            session.run(
                "CREATE CONSTRAINT conversation_id IF NOT EXISTS FOR (c:Conversation) REQUIRE c.id IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT tag_name IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE"
            )

    def reset_database(self) -> None:
        """Remove prior conversation graph artifacts before rebuilding."""
        with self.driver.session() as session:
            session.run("MATCH (c:Conversation) DETACH DELETE c")
            session.run("MATCH (m:MOC) DETACH DELETE m")
            session.run("MATCH (t:Tag) WHERE NOT (t)--() DELETE t")
        print("Cleared existing Zettelkasten graph data from Neo4j")

    def upsert_conversations(self, nodes: List[Dict[str, Any]]) -> None:
        query = (
            "UNWIND $rows AS row "
            "MERGE (c:Conversation {id: row.id}) "
            "SET c.title=row.title, c.text=row.text, c.created=row.created"
        )
        rows = [
            {
                "id": n["id"],
                "title": n.get("title"),
                "text": n.get("text"),
                "created": n.get("created"),
            }
            for n in nodes
        ]
        with self.driver.session() as session:
            session.run(query, rows=rows)

    def upsert_similarity_edges(self, edges: List[Dict[str, Any]]) -> None:
        query = (
            "UNWIND $rows AS row "
            "MATCH (a:Conversation {id: row.source}) "
            "MATCH (b:Conversation {id: row.target}) "
            "MERGE (a)-[r:SIMILAR_TO]->(b) "
            "SET r.score=row.score, r.cost=row.cost"
        )
        rows = []
        for e in edges:
            score = max(0.0, min(1.0, float(e["score"])))
            rows.append({
                "source": e["source"],
                "target": e["target"],
                "score": score,
                "cost": 1.0 - score + 1e-6,
            })
        with self.driver.session() as session:
            session.run(query, rows=rows)

    def run_gds(self) -> None:
        """Run Louvain, PageRank and Betweenness using GDS and write back results."""
        with self.driver.session() as session:
            session.run("CALL gds.graph.drop('zk', false) YIELD graphName")
            session.run(
                """
                CALL gds.graph.project(
                    'zk',
                    'Conversation',
                    {SIMILAR_TO: {orientation:'UNDIRECTED', properties:{cost:{property:'cost'}}}}
                )
                """
            )
            session.run(
                "CALL gds.louvain.write('zk',{relationshipWeightProperty:'cost',writeProperty:'community'}) YIELD communityCount"
            )
            session.run(
                "CALL gds.pageRank.write('zk',{relationshipWeightProperty:'cost',writeProperty:'pr'}) YIELD nodePropertiesWritten"
            )
            session.run(
                "CALL gds.betweenness.write('zk',{relationshipWeightProperty:'cost',writeProperty:'btw'}) YIELD nodePropertiesWritten"
            )
            session.run("CALL gds.graph.drop('zk') YIELD graphName")

    def fetch_nodes(self) -> List[Dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (c:Conversation) RETURN c.id as id, c.title as title, c.community as community, c.pr as pr, c.btw as btw"
            )
            return [dict(r) for r in result]

    def fetch_suggestions(self, min_score: float = 0.5) -> List[Dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (a:Conversation)-[r:SIMILAR_TO]->(b:Conversation) "
                "WHERE r.score >= $min RETURN a.id as source, b.id as target, r.score as score",
                min=min_score,
            )
            return [dict(r) for r in result]

    def fetch_orphans(self) -> List[Dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (c:Conversation) WHERE NOT (c)--() RETURN c.id as id, c.title as title"
            )
            return [dict(r) for r in result]
