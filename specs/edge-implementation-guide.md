# 🔗 Edge Types Implementation Guide

## 📋 Overview

This guide provides step-by-step implementation instructions for the comprehensive edge type system in the Conversation Analysis POC. It includes the minimal starter set for immediate deployment and the full advanced edge system for maximum insights.

---

## 🚀 Quick Start: Minimal Edge Implementation

### Phase 1: Core Infrastructure (Week 1)

#### 1. Update Neo4j Manager

```python
# Add to neo4j_manager.py
class Neo4jManager:
    # ... existing code ...
    
    def create_standardized_timestamp_index(self):
        """Create standardized timestamp field for all conversations"""
        query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NULL AND c.create_time IS NOT NULL
        SET c.timestamp = datetime({epochSeconds: c.create_time})
        """
        self.execute_query(query)
        
        # Create index
        index_query = "CREATE INDEX conversation_timestamp_idx FOR (c:Conversation) ON (c.timestamp)"
        try:
            self.execute_query(index_query)
        except Exception as e:
            print(f"Index may already exist: {e}")
    
    def execute_query(self, query, **params):
        """Execute Cypher query with parameters"""
        with self.driver.session() as session:
            result = session.run(query, **params)
            return [record.data() for record in result]
```

#### 2. Create Minimal Edge Manager

```python
# Create new file: minimal_edge_manager.py
from datetime import datetime
import logging

class MinimalEdgeManager:
    """Implements the minimal starter set of edges for immediate value"""
    
    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager
        self.version = "starter_v1.0"
        self.logger = logging.getLogger(__name__)
    
    def initialize_minimal_edges(self, conversations=None):
        """Initialize the minimal but powerful edge set"""
        self.logger.info("Starting minimal edge creation...")
        
        try:
            # Step 1: Ensure timestamp standardization
            self.neo4j.create_standardized_timestamp_index()
            
            # Step 2: Create core edges
            self.create_next_edges()
            self.create_near_edges_daily()
            self.create_similarity_edges_enhanced()
            self.create_keyword_mentions()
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
    
    def create_near_edges_daily(self):
        """Create NEAR edges for same-day conversations"""
        self.logger.info("Creating daily NEAR edges...")
        
        query = """
        MATCH (a:Conversation), (b:Conversation)
        WHERE a.timestamp IS NOT NULL AND b.timestamp IS NOT NULL
        AND date(a.timestamp) = date(b.timestamp)
        AND id(a) < id(b)  // Avoid duplicates
        AND duration.between(a.timestamp, b.timestamp).minutes <= 1440  // Same day
        MERGE (a)-[r:NEAR {window: 'day'}]-(b)
        SET r.gap_minutes = abs(duration.between(a.timestamp, b.timestamp).minutes),
            r.source = 'system',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} daily NEAR edges")
    
    def create_similarity_edges_enhanced(self):
        """Create enhanced SIMILAR_TO edges with feedback support"""
        self.logger.info("Creating enhanced SIMILAR_TO edges...")
        
        # This integrates with existing ConversationAnalyzer
        from conversation_analyzer import ConversationAnalyzer
        analyzer = ConversationAnalyzer()
        
        # Get existing suggestions but enhance them
        suggestions = analyzer.suggest_links(min_similarity=0.3)
        
        for suggestion in suggestions:
            query = """
            MERGE (a:Conversation {id: $from_id})
            MERGE (b:Conversation {id: $to_id})
            MERGE (a)-[r:SIMILAR_TO]->(b)
            SET r.score = $score,
                r.model = 'sentence_transformer_v1',
                r.status = coalesce(r.status, 'pending'),
                r.confidence = $score,  // Use similarity as confidence
                r.reason = $reason,
                r.version = $version,
                r.created_at = coalesce(r.created_at, datetime()),
                r.updated_at = datetime(),
                r.source = 'enhanced_analyzer',
                r.feedback_count = coalesce(r.feedback_count, 0)
            """
            
            self.neo4j.execute_query(query,
                                   from_id=suggestion['from_id'],
                                   to_id=suggestion['to_id'],
                                   score=suggestion['similarity'],
                                   reason=suggestion.get('reason', 'Content similarity'),
                                   version=self.version)
        
        self.logger.info(f"Enhanced {len(suggestions)} SIMILAR_TO edges")
    
    def create_keyword_mentions(self):
        """Create MENTIONS edges to keywords"""
        self.logger.info("Creating keyword MENTIONS edges...")
        
        # Get conversations with topics (existing functionality)
        from conversation_analyzer import ConversationAnalyzer
        analyzer = ConversationAnalyzer()
        
        for conv in analyzer.conversations:
            for topic in conv.topics:
                query = """
                MERGE (k:Keyword {name: $keyword})
                MERGE (c:Conversation {id: $conv_id})
                MERGE (c)-[r:MENTIONS]->(k)
                SET r.weight = 1.0,  // Default weight, can be enhanced with TF-IDF
                    r.source = 'topic_extractor',
                    r.version = $version,
                    r.created_at = datetime()
                """
                
                self.neo4j.execute_query(query,
                                       keyword=topic,
                                       conv_id=conv.id,
                                       version=self.version)
        
        self.logger.info("Created keyword MENTIONS edges")
    
    def create_rephrase_detection(self):
        """Create REPHRASE_OF edges for near-duplicates"""
        self.logger.info("Creating REPHRASE_OF edges...")
        
        query = """
        MATCH (newer:Conversation), (older:Conversation)
        WHERE newer.timestamp > older.timestamp
        AND duration.between(older.timestamp, newer.timestamp).hours <= 24
        WITH newer, older, 
             // Simple similarity check using title and content length
             CASE 
                WHEN abs(size(newer.title) - size(older.title)) < 10 
                     AND abs(newer.word_count - older.word_count) < 50
                THEN 0.8
                ELSE 0.0
             END AS similarity
        WHERE similarity >= 0.7
        MERGE (newer)-[r:REPHRASE_OF]->(older)
        SET r.confidence = similarity,
            r.reason = 'similar_length_short_time',
            r.source = 'simple_detector',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} REPHRASE_OF edges")
```

#### 3. Integration with Existing App

```python
# Add to app.py
from minimal_edge_manager import MinimalEdgeManager

# Add to initialization
def initialize_data():
    """Initialize the system with conversation data"""
    global conversations_loaded
    
    if conversations_loaded:
        return True
    
    try:
        # Existing initialization...
        conversations = analyzer.load_conversations('conversations.json')
        analyzer.compute_embeddings()
        
        neo4j_connected = neo4j_manager.connect()
        
        if neo4j_connected:
            # Existing setup...
            neo4j_manager.clear_database()
            neo4j_manager.create_conversation_nodes(conversations)
            neo4j_manager.create_topic_nodes_and_relationships(conversations)
            neo4j_manager.create_entity_nodes_and_relationships(conversations)
            
            # NEW: Create enhanced edge system
            edge_manager = MinimalEdgeManager(neo4j_manager)
            edge_manager.initialize_minimal_edges(conversations)
            
            # Create similarity relationships (existing)
            suggestions = analyzer.suggest_links()
            neo4j_manager.create_similarity_relationships(suggestions)
        
        conversations_loaded = True
        return True
        
    except Exception as e:
        print(f"Error initializing data: {e}")
        return False

# Add new API endpoints for edge insights
@app.route('/api/v2/insights/basic')
def get_basic_insights():
    """Get basic insights from minimal edge set"""
    try:
        insights = {}
        
        with neo4j_manager.driver.session() as session:
            # Session analysis
            session_query = """
            MATCH (a:Conversation)-[n:NEXT]->(b:Conversation)
            WHERE n.gap_minutes <= 30
            RETURN count(*) AS same_session_pairs
            """
            result = session.run(session_query)
            insights['session_pairs'] = result.single()['same_session_pairs']
            
            # Daily activity
            daily_query = """
            MATCH (a:Conversation)-[r:NEAR {window: 'day'}]-(b:Conversation)
            WITH date(a.timestamp) AS day, count(r) AS daily_connections
            RETURN day, daily_connections
            ORDER BY day DESC
            LIMIT 30
            """
            result = session.run(daily_query)
            insights['daily_activity'] = [dict(record) for record in result]
            
            # Top keywords
            keyword_query = """
            MATCH (c:Conversation)-[r:MENTIONS]->(k:Keyword)
            RETURN k.name AS keyword, count(r) AS mentions
            ORDER BY mentions DESC
            LIMIT 10
            """
            result = session.run(keyword_query)
            insights['top_keywords'] = [dict(record) for record in result]
            
            # Rephrase patterns
            rephrase_query = """
            MATCH (n:Conversation)-[r:REPHRASE_OF]->(o:Conversation)
            RETURN count(r) AS total_rephrases,
                   avg(r.confidence) AS avg_confidence
            """
            result = session.run(rephrase_query)
            insights['rephrase_stats'] = dict(result.single())
        
        return jsonify(insights)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
```

---

## 🔧 Advanced Implementation: Full Edge System

### Phase 2: Advanced Edge Types (Weeks 2-3)

#### 1. Enhanced Edge Manager

```python
# Create new file: enhanced_edge_manager.py
from minimal_edge_manager import MinimalEdgeManager
import numpy as np
from textblob import TextBlob  # For sentiment analysis

class EnhancedEdgeManager(MinimalEdgeManager):
    """Full-featured edge management with all edge types"""
    
    def __init__(self, neo4j_manager):
        super().__init__(neo4j_manager)
        self.version = "enhanced_v1.0"
    
    def initialize_full_edges(self, conversations=None):
        """Initialize complete edge system"""
        self.logger.info("Starting full edge system creation...")
        
        try:
            # Phase 1: Minimal edges
            super().initialize_minimal_edges(conversations)
            
            # Phase 2: Advanced edges
            self.create_session_edges()
            self.create_cluster_edges()
            self.create_entity_edges()
            self.create_evolutionary_edges()
            self.create_sentiment_edges()
            self.create_goal_edges()
            
            self.logger.info("Full edge system created successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating full edge system: {e}")
            return False
    
    def create_session_edges(self):
        """Derive SAME_SESSION edges from NEXT relationships"""
        self.logger.info("Creating SAME_SESSION edges...")
        
        query = """
        MATCH (a:Conversation)-[n:NEXT]->(b:Conversation)
        WHERE n.gap_minutes <= 30  // 30 minute session threshold
        MERGE (a)-[r:SAME_SESSION]->(b)
        SET r.from_next = true,
            r.source = 'derived_from_next',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} SAME_SESSION edges")
    
    def create_cluster_edges(self):
        """Create cluster membership using community detection"""
        self.logger.info("Creating cluster edges...")
        
        try:
            # Run Louvain community detection
            louvain_query = """
            CALL gds.graph.project(
                'conversation-similarity',
                'Conversation',
                {
                    SIMILAR_TO: {
                        type: 'SIMILAR_TO',
                        properties: 'score'
                    }
                }
            )
            """
            self.neo4j.execute_query(louvain_query)
            
            community_query = """
            CALL gds.louvain.write('conversation-similarity', {
                relationshipWeightProperty: 'score',
                writeProperty: 'community'
            })
            YIELD communityCount, modularity
            RETURN communityCount, modularity
            """
            
            result = self.neo4j.execute_query(community_query)
            
            # Create cluster nodes and membership edges
            cluster_query = """
            MATCH (c:Conversation)
            WHERE c.community IS NOT NULL
            WITH c.community AS cluster_id, collect(c) AS members, count(c) AS size
            MERGE (cl:Cluster {id: toString(cluster_id)})
            SET cl.method = 'louvain',
                cl.size = size,
                cl.created_at = datetime(),
                cl.version = $version
            WITH cl, members
            UNWIND members AS member
            MERGE (member)-[r:BELONGS_TO]->(cl)
            SET r.method = 'louvain',
                r.score = 1.0,
                r.version = $version,
                r.created_at = datetime()
            RETURN count(r) AS membership_edges
            """
            
            result = self.neo4j.execute_query(cluster_query, version=self.version)
            count = result[0]['membership_edges'] if result else 0
            self.logger.info(f"Created {count} cluster membership edges")
            
            # Clean up graph projection
            cleanup_query = "CALL gds.graph.drop('conversation-similarity')"
            self.neo4j.execute_query(cleanup_query)
            
        except Exception as e:
            self.logger.warning(f"Cluster creation failed (GDS may not be available): {e}")
    
    def create_entity_edges(self):
        """Create MENTIONS_ENTITY edges for structured entities"""
        self.logger.info("Creating entity MENTIONS_ENTITY edges...")
        
        # Get conversations with entities (from existing analyzer)
        from conversation_analyzer import ConversationAnalyzer
        analyzer = ConversationAnalyzer()
        
        for conv in analyzer.conversations:
            for entity in conv.entities:
                # Determine entity type
                entity_type = self.classify_entity(entity)
                
                query = """
                MERGE (e:Entity {name: $name, type: $type})
                MERGE (c:Conversation {id: $conv_id})
                MERGE (c)-[r:MENTIONS_ENTITY]->(e)
                SET r.weight = 1.0,
                    r.confidence = 0.8,
                    r.source = 'entity_classifier',
                    r.version = $version,
                    r.created_at = datetime()
                """
                
                self.neo4j.execute_query(query,
                                       name=entity,
                                       type=entity_type,
                                       conv_id=conv.id,
                                       version=self.version)
        
        self.logger.info("Created entity MENTIONS_ENTITY edges")
    
    def classify_entity(self, entity):
        """Simple entity classification"""
        entity_lower = entity.lower()
        
        if '@' in entity:
            return 'Email'
        elif entity.startswith('http'):
            return 'URL'
        elif any(word in entity_lower for word in ['github', 'repo', 'repository']):
            return 'Repository'
        elif any(word in entity_lower for word in ['paper', 'article', 'study']):
            return 'Paper'
        elif entity[0].isupper():
            return 'ProperNoun'
        else:
            return 'Other'
    
    def create_evolutionary_edges(self):
        """Create evolutionary relationship edges"""
        self.logger.info("Creating evolutionary edges...")
        
        # Pattern-based detection for evolutionary relationships
        patterns = {
            'REFINES': ['improve', 'refine', 'enhance', 'build on', 'extend'],
            'FOLLOWUP_TO': ['follow up', 'continuing', 'next step', 'update on'],
            'DECIDES': ['decide', 'conclude', 'resolve', 'choose', 'final'],
            'BLOCKED_BY': ['blocked', 'waiting', 'stuck', 'depends on', 'need']
        }
        
        for relationship_type, keywords in patterns.items():
            for keyword in keywords:
                query = """
                MATCH (source:Conversation), (target:Conversation)
                WHERE source.timestamp > target.timestamp
                AND duration.between(target.timestamp, source.timestamp).days <= 7
                AND toLower(source.content) CONTAINS $keyword
                WITH source, target, 
                     CASE WHEN size(source.content) > 100 THEN 0.7 ELSE 0.5 END AS confidence
                MERGE (source)-[r:{relationship_type}]->(target)
                SET r.confidence = confidence,
                    r.source = 'pattern_detector',
                    r.explain = $keyword,
                    r.version = $version,
                    r.created_at = datetime()
                """.format(relationship_type=relationship_type)
                
                try:
                    self.neo4j.execute_query(query, 
                                           keyword=keyword, 
                                           version=self.version)
                except Exception as e:
                    # Some patterns may not match, continue
                    pass
        
        self.logger.info("Created evolutionary relationship edges")
    
    def create_sentiment_edges(self):
        """Create AFFECTS edges based on sentiment changes"""
        self.logger.info("Creating sentiment AFFECTS edges...")
        
        # First, calculate sentiment scores for conversations
        self.calculate_sentiment_scores()
        
        # Then create AFFECTS edges for significant sentiment changes
        query = """
        MATCH (a:Conversation)-[:NEXT]->(b:Conversation)
        WHERE a.sentiment_score IS NOT NULL AND b.sentiment_score IS NOT NULL
        WITH a, b, (b.sentiment_score - a.sentiment_score) AS delta
        WHERE abs(delta) > 0.3  // Significant sentiment change
        MERGE (a)-[r:AFFECTS]->(b)
        SET r.sentiment_delta = delta,
            r.confidence = abs(delta),
            r.source = 'sentiment_analyzer',
            r.version = $version,
            r.created_at = datetime()
        RETURN count(r) AS edges_created
        """
        
        result = self.neo4j.execute_query(query, version=self.version)
        count = result[0]['edges_created'] if result else 0
        self.logger.info(f"Created {count} sentiment AFFECTS edges")
    
    def calculate_sentiment_scores(self):
        """Calculate and store sentiment scores for conversations"""
        query = """
        MATCH (c:Conversation)
        WHERE c.sentiment_score IS NULL
        RETURN c.id AS id, c.content AS content
        LIMIT 100  // Process in batches
        """
        
        conversations = self.neo4j.execute_query(query)
        
        for conv in conversations:
            try:
                # Simple sentiment analysis using TextBlob
                blob = TextBlob(conv['content'])
                sentiment = blob.sentiment.polarity  # -1 to 1
                
                update_query = """
                MATCH (c:Conversation {id: $conv_id})
                SET c.sentiment_score = $sentiment
                """
                
                self.neo4j.execute_query(update_query, 
                                       conv_id=conv['id'], 
                                       sentiment=sentiment)
            except Exception as e:
                self.logger.warning(f"Sentiment analysis failed for {conv['id']}: {e}")
    
    def create_goal_edges(self):
        """Create goal-related edges"""
        self.logger.info("Creating goal-related edges...")
        
        # Simple goal detection based on keywords
        goal_keywords = ['goal', 'objective', 'target', 'aim', 'plan', 'todo', 'task']
        progress_keywords = ['progress', 'update', 'completed', 'finished', 'done']
        
        # Create goals from conversations mentioning goal keywords
        for keyword in goal_keywords:
            query = """
            MATCH (c:Conversation)
            WHERE toLower(c.content) CONTAINS $keyword
            WITH c, 
                 CASE 
                    WHEN c.word_count > 50 THEN 0.8 
                    ELSE 0.6 
                 END AS confidence
            MERGE (g:Goal {
                id: 'goal_' + c.id,
                title: substring(c.title, 0, 100),
                status: 'active',
                created_at: c.timestamp,
                updated_at: c.timestamp
            })
            MERGE (c)-[r:CREATES]->(g)
            SET r.confidence = confidence,
                r.source = 'keyword_detector',
                r.version = $version,
                r.created_at = datetime()
            """
            
            try:
                self.neo4j.execute_query(query, 
                                       keyword=keyword, 
                                       version=self.version)
            except Exception as e:
                pass
        
        # Create progress relationships
        for keyword in progress_keywords:
            query = """
            MATCH (c:Conversation), (g:Goal)
            WHERE toLower(c.content) CONTAINS $keyword
            AND c.timestamp > g.created_at
            AND duration.between(g.created_at, c.timestamp).days <= 30
            MERGE (c)-[r:PROGRESSES]->(g)
            SET r.progress_amount = 0.2,  // Default progress amount
                r.confidence = 0.6,
                r.source = 'keyword_detector',
                r.version = $version,
                r.created_at = datetime()
            """
            
            try:
                self.neo4j.execute_query(query, 
                                       keyword=keyword, 
                                       version=self.version)
            except Exception as e:
                pass
        
        self.logger.info("Created goal-related edges")
```

#### 2. Advanced Insight Queries

```python
# Create new file: advanced_insights.py
class AdvancedInsightEngine:
    """Advanced analytical queries for the full edge system"""
    
    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager
    
    def get_conversation_journey(self, conversation_id, depth=3):
        """Trace the journey of ideas from a conversation"""
        query = """
        MATCH path = (center:Conversation {id: $conv_id})-[*1..$depth]-(connected)
        WHERE center <> connected
        WITH path, relationships(path) AS rels, nodes(path) AS nodes
        UNWIND rels AS rel
        WITH center, connected, type(rel) AS rel_type, 
             collect(DISTINCT rel_type) AS relationship_types,
             length(path) AS distance
        RETURN connected.id AS connected_id,
               connected.title AS title,
               connected.timestamp AS timestamp,
               relationship_types,
               distance
        ORDER BY distance, timestamp
        """
        
        return self.neo4j.execute_query(query, 
                                      conv_id=conversation_id, 
                                      depth=depth)
    
    def get_theme_evolution_timeline(self, theme, days=30):
        """Track how a theme evolves over time"""
        query = """
        MATCH (c:Conversation)-[:MENTIONS]->(k:Keyword {name: $theme})
        WHERE c.timestamp >= datetime() - duration({days: $days})
        WITH c, date(c.timestamp) AS day
        ORDER BY day
        WITH day, collect(c) AS conversations_per_day
        RETURN day, 
               size(conversations_per_day) AS conversation_count,
               [c IN conversations_per_day | {
                   id: c.id, 
                   title: c.title,
                   sentiment: c.sentiment_score
               }] AS conversations
        ORDER BY day
        """
        
        return self.neo4j.execute_query(query, theme=theme, days=days)
    
    def get_influence_cascade(self, conversation_id):
        """Find conversations influenced by this one"""
        query = """
        MATCH cascade = (source:Conversation {id: $conv_id})-[:AFFECTS*1..5]->(influenced)
        WITH cascade, relationships(cascade) AS affects_rels
        UNWIND affects_rels AS rel
        WITH source, influenced, 
             sum(rel.sentiment_delta) AS total_sentiment_impact,
             length(cascade) AS cascade_length
        RETURN influenced.id AS influenced_id,
               influenced.title AS title,
               influenced.timestamp AS timestamp,
               total_sentiment_impact,
               cascade_length
        ORDER BY abs(total_sentiment_impact) DESC
        """
        
        return self.neo4j.execute_query(query, conv_id=conversation_id)
    
    def get_session_productivity_analysis(self):
        """Analyze productivity patterns in conversation sessions"""
        query = """
        MATCH session_path = (start:Conversation)-[:SAME_SESSION*]->(end:Conversation)
        WHERE NOT (start)<-[:SAME_SESSION]-()  // Session start
        AND NOT (end)-[:SAME_SESSION]->()      // Session end
        WITH session_path, 
             nodes(session_path) AS session_conversations,
             length(session_path) + 1 AS session_size,
             duration.between(
                 nodes(session_path)[0].timestamp, 
                 nodes(session_path)[-1].timestamp
             ).minutes AS session_duration
        
        // Calculate session metrics
        WITH session_conversations, session_size, session_duration,
             reduce(total_words = 0, c IN session_conversations | 
                    total_words + c.word_count) AS total_words,
             avg([c IN session_conversations | c.sentiment_score]) AS avg_sentiment
        
        RETURN session_size,
               session_duration,
               total_words,
               avg_sentiment,
               total_words / session_duration AS words_per_minute,
               count(*) AS frequency
        ORDER BY session_size DESC
        """
        
        return self.neo4j.execute_query(query)
    
    def get_entity_collaboration_network(self, entity_type="Person"):
        """Find how entities collaborate across conversations"""
        query = """
        MATCH (c1:Conversation)-[:MENTIONS_ENTITY]->(e1:Entity {type: $entity_type})
        MATCH (c2:Conversation)-[:MENTIONS_ENTITY]->(e2:Entity {type: $entity_type})
        WHERE e1 <> e2
        AND (c1)-[:SIMILAR_TO|:SAME_SESSION|:NEAR]-(c2)
        
        WITH e1, e2, count(*) AS collaboration_strength,
             collect(DISTINCT c1.id + ',' + c2.id) AS shared_conversations
        WHERE collaboration_strength >= 2
        
        RETURN e1.name AS entity1,
               e2.name AS entity2,
               collaboration_strength,
               size(shared_conversations) AS shared_context_count
        ORDER BY collaboration_strength DESC
        """
        
        return self.neo4j.execute_query(query, entity_type=entity_type)
```

---

## 🔧 Configuration and Deployment

### Configuration Management

```python
# Create new file: edge_config.py
class EdgeConfiguration:
    """Centralized configuration for edge creation"""
    
    DEFAULT_CONFIG = {
        # Temporal thresholds
        'session_gap_minutes': 30,
        'daily_window_hours': 24,
        'weekly_window_days': 7,
        'rephrase_time_threshold_hours': 24,
        
        # Similarity thresholds
        'similarity_threshold': 0.3,
        'rephrase_similarity_threshold': 0.7,
        'auto_approval_threshold': 0.85,
        
        # Sentiment thresholds
        'significant_sentiment_change': 0.3,
        
        # Entity confidence thresholds
        'entity_confidence_threshold': 0.6,
        
        # Processing limits
        'batch_size': 100,
        'max_edges_per_type': 10000,
        
        # Algorithm versions
        'edge_version': 'v1.0',
        'model_version': 'sentence_transformer_v1'
    }
    
    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager
        self.config = self.load_config()
    
    def load_config(self):
        """Load configuration from Neo4j Config nodes"""
        query = """
        MATCH (c:Config)
        WHERE c.type = 'edge_threshold'
        RETURN c.key AS key, c.value AS value
        """
        
        try:
            result = self.neo4j.execute_query(query)
            config = self.DEFAULT_CONFIG.copy()
            
            for record in result:
                key = record['key']
                value = record['value']
                
                # Type conversion
                if key.endswith('_minutes') or key.endswith('_hours') or key.endswith('_days'):
                    config[key] = int(value)
                elif key.endswith('_threshold'):
                    config[key] = float(value)
                else:
                    config[key] = value
            
            return config
            
        except Exception:
            # Fallback to defaults if Config nodes don't exist
            return self.DEFAULT_CONFIG.copy()
    
    def save_config(self):
        """Save current configuration to Neo4j"""
        for key, value in self.config.items():
            query = """
            MERGE (c:Config {key: $key, type: 'edge_threshold'})
            SET c.value = toString($value),
                c.updated_at = datetime()
            """
            
            self.neo4j.execute_query(query, key=key, value=value)
    
    def update_config(self, updates):
        """Update configuration values"""
        self.config.update(updates)
        self.save_config()
```

### Deployment Script

```python
# Create new file: deploy_edges.py
import logging
from enhanced_edge_manager import EnhancedEdgeManager
from edge_config import EdgeConfiguration
from neo4j_manager import Neo4jManager

def deploy_edge_system(mode='minimal'):
    """Deploy the edge system in minimal or full mode"""
    
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize managers
        neo4j_manager = Neo4jManager()
        if not neo4j_manager.connect():
            raise Exception("Failed to connect to Neo4j")
        
        # Load configuration
        config = EdgeConfiguration(neo4j_manager)
        logger.info(f"Loaded configuration: {config.config}")
        
        # Initialize edge manager
        if mode == 'minimal':
            from minimal_edge_manager import MinimalEdgeManager
            edge_manager = MinimalEdgeManager(neo4j_manager)
            success = edge_manager.initialize_minimal_edges()
        else:
            edge_manager = EnhancedEdgeManager(neo4j_manager)
            success = edge_manager.initialize_full_edges()
        
        if success:
            logger.info(f"Edge system deployed successfully in {mode} mode")
            
            # Create performance indexes
            create_performance_indexes(neo4j_manager)
            
            # Verify deployment
            verify_deployment(neo4j_manager, mode)
            
        else:
            raise Exception("Edge system deployment failed")
            
    except Exception as e:
        logger.error(f"Deployment failed: {e}")
        raise

def create_performance_indexes(neo4j_manager):
    """Create indexes for optimal query performance"""
    indexes = [
        "CREATE INDEX conversation_timestamp_idx IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp)",
        "CREATE INDEX similarity_score_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.score)",
        "CREATE INDEX similarity_status_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.status)",
        "CREATE INDEX keyword_name_idx IF NOT EXISTS FOR (k:Keyword) ON (k.name)",
        "CREATE INDEX entity_name_type_idx IF NOT EXISTS FOR (e:Entity) ON (e.name, e.type)",
        "CREATE INDEX next_gap_idx IF NOT EXISTS FOR ()-[r:NEXT]-() ON (r.gap_minutes)",
        "CREATE INDEX near_window_idx IF NOT EXISTS FOR ()-[r:NEAR]-() ON (r.window)"
    ]
    
    for index_query in indexes:
        try:
            neo4j_manager.execute_query(index_query)
        except Exception as e:
            print(f"Index creation warning: {e}")

def verify_deployment(neo4j_manager, mode):
    """Verify that the edge system was deployed correctly"""
    verification_queries = {
        'conversations': "MATCH (c:Conversation) RETURN count(c) AS count",
        'next_edges': "MATCH ()-[r:NEXT]->() RETURN count(r) AS count",
        'near_edges': "MATCH ()-[r:NEAR]-() RETURN count(r) AS count",
        'similarity_edges': "MATCH ()-[r:SIMILAR_TO]->() RETURN count(r) AS count",
        'keyword_edges': "MATCH ()-[r:MENTIONS]->() RETURN count(r) AS count"
    }
    
    if mode == 'full':
        verification_queries.update({
            'session_edges': "MATCH ()-[r:SAME_SESSION]->() RETURN count(r) AS count",
            'cluster_edges': "MATCH ()-[r:BELONGS_TO]->() RETURN count(r) AS count",
            'entity_edges': "MATCH ()-[r:MENTIONS_ENTITY]->() RETURN count(r) AS count",
            'affects_edges': "MATCH ()-[r:AFFECTS]->() RETURN count(r) AS count"
        })
    
    print(f"\n=== Edge System Verification ({mode} mode) ===")
    for name, query in verification_queries.items():
        try:
            result = neo4j_manager.execute_query(query)
            count = result[0]['count'] if result else 0
            print(f"{name}: {count}")
        except Exception as e:
            print(f"{name}: ERROR - {e}")

if __name__ == "__main__":
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else 'minimal'
    deploy_edge_system(mode)
```

### Usage Instructions

```bash
# Deploy minimal edge system (recommended for start)
python deploy_edges.py minimal

# Deploy full edge system (after testing minimal)
python deploy_edges.py full

# Check deployment status
python -c "
from deploy_edges import verify_deployment
from neo4j_manager import Neo4jManager
neo4j = Neo4jManager()
neo4j.connect()
verify_deployment(neo4j, 'minimal')
"
```

---

## 📊 Testing and Validation

### Edge System Tests

```python
# Create new file: test_edges.py
import unittest
from neo4j_manager import Neo4jManager
from minimal_edge_manager import MinimalEdgeManager

class TestEdgeSystem(unittest.TestCase):
    
    def setUp(self):
        self.neo4j = Neo4jManager()
        self.neo4j.connect()
        self.edge_manager = MinimalEdgeManager(self.neo4j)
    
    def test_next_edges_creation(self):
        """Test that NEXT edges are created correctly"""
        # Create test conversations
        self.create_test_conversations()
        
        # Create NEXT edges
        self.edge_manager.create_next_edges()
        
        # Verify edges exist
        query = "MATCH ()-[r:NEXT]->() RETURN count(r) AS count"
        result = self.neo4j.execute_query(query)
        self.assertGreater(result[0]['count'], 0)
    
    def test_similarity_edges_enhancement(self):
        """Test that similarity edges have proper metadata"""
        self.edge_manager.create_similarity_edges_enhanced()
        
        query = """
        MATCH ()-[r:SIMILAR_TO]->()
        WHERE r.version IS NOT NULL AND r.status IS NOT NULL
        RETURN count(r) AS enhanced_count
        """
        result = self.neo4j.execute_query(query)
        self.assertGreater(result[0]['enhanced_count'], 0)
    
    def create_test_conversations(self):
        """Create test conversations for testing"""
        test_conversations = [
            {
                'id': 'test_1',
                'title': 'Test Conversation 1',
                'content': 'This is a test conversation about machine learning.',
                'timestamp': '2024-01-01T10:00:00Z'
            },
            {
                'id': 'test_2', 
                'title': 'Test Conversation 2',
                'content': 'This is another test about deep learning.',
                'timestamp': '2024-01-01T11:00:00Z'
            }
        ]
        
        for conv in test_conversations:
            query = """
            MERGE (c:Conversation {id: $id})
            SET c.title = $title,
                c.content = $content,
                c.timestamp = datetime($timestamp)
            """
            self.neo4j.execute_query(query, **conv)

if __name__ == '__main__':
    unittest.main()
```

---

This comprehensive implementation guide provides everything needed to deploy the enhanced edge system, from the minimal starter set to the full advanced system with all edge types and insight queries. The modular approach allows for incremental deployment and testing at each phase.

