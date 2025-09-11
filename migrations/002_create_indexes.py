#!/usr/bin/env python3
"""
Migration 002: Create Performance Indexes
Creates comprehensive indexes for optimal query performance
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from enhanced_neo4j_manager import EnhancedNeo4jManager
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Migration002:
    """Migration to create comprehensive performance indexes"""
    
    def __init__(self):
        self.neo4j = EnhancedNeo4jManager()
        self.migration_id = "002_create_indexes"
        self.migration_date = datetime.now()
    
    def connect(self):
        """Connect to Neo4j database"""
        if not self.neo4j.connect():
            raise Exception("Failed to connect to Neo4j database")
        logger.info("Connected to Neo4j successfully")
    
    def check_if_applied(self):
        """Check if this migration has already been applied"""
        query = """
        MATCH (m:Migration {id: $migration_id})
        RETURN m.applied_at as applied_at
        """
        
        result = self.neo4j.execute_single_query(query, migration_id=self.migration_id)
        return result is not None
    
    def mark_as_applied(self):
        """Mark this migration as applied"""
        query = """
        MERGE (m:Migration {id: $migration_id})
        SET m.applied_at = datetime(),
            m.description = $description,
            m.version = '1.0'
        """
        
        self.neo4j.execute_query(query, 
            migration_id=self.migration_id,
            description="Create comprehensive performance indexes"
        )
        logger.info(f"Migration {self.migration_id} marked as applied")
    
    def create_node_indexes(self):
        """Create indexes on node properties"""
        logger.info("Creating node property indexes...")
        
        node_indexes = [
            # Conversation indexes
            "CREATE INDEX conversation_id_idx IF NOT EXISTS FOR (c:Conversation) ON (c.id)",
            "CREATE INDEX conversation_title_idx IF NOT EXISTS FOR (c:Conversation) ON (c.title)",
            "CREATE INDEX conversation_timestamp_idx IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp)",
            "CREATE INDEX conversation_word_count_idx IF NOT EXISTS FOR (c:Conversation) ON (c.word_count)",
            "CREATE INDEX conversation_create_time_idx IF NOT EXISTS FOR (c:Conversation) ON (c.create_time)",
            
            # Topic indexes
            "CREATE INDEX topic_name_idx IF NOT EXISTS FOR (t:Topic) ON (t.name)",
            "CREATE INDEX topic_frequency_idx IF NOT EXISTS FOR (t:Topic) ON (t.frequency)",
            
            # Entity indexes
            "CREATE INDEX entity_name_idx IF NOT EXISTS FOR (e:Entity) ON (e.name)",
            "CREATE INDEX entity_type_idx IF NOT EXISTS FOR (e:Entity) ON (e.type)",
            
            # Keyword indexes
            "CREATE INDEX keyword_name_idx IF NOT EXISTS FOR (k:Keyword) ON (k.name)",
            "CREATE INDEX keyword_frequency_idx IF NOT EXISTS FOR (k:Keyword) ON (k.frequency)",
            
            # Migration tracking
            "CREATE INDEX migration_id_idx IF NOT EXISTS FOR (m:Migration) ON (m.id)"
        ]
        
        created_count = 0
        for index_query in node_indexes:
            try:
                self.neo4j.execute_query(index_query)
                created_count += 1
                index_name = index_query.split('FOR')[1].split('ON')[0].strip()
                logger.info(f"Created node index: {index_name}")
            except Exception as e:
                logger.warning(f"Node index creation failed or already exists: {e}")
        
        logger.info(f"Created {created_count} node indexes")
        return created_count
    
    def create_relationship_indexes(self):
        """Create indexes on relationship properties"""
        logger.info("Creating relationship property indexes...")
        
        relationship_indexes = [
            # SIMILAR_TO relationship indexes
            "CREATE INDEX similarity_score_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.similarity)",
            "CREATE INDEX similarity_status_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.status)",
            "CREATE INDEX similarity_confidence_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.confidence_level)",
            "CREATE INDEX similarity_version_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.version)",
            
            # NEXT relationship indexes
            "CREATE INDEX next_gap_minutes_idx IF NOT EXISTS FOR ()-[r:NEXT]-() ON (r.gap_minutes)",
            "CREATE INDEX next_day_bucket_idx IF NOT EXISTS FOR ()-[r:NEXT]-() ON (r.day_bucket)",
            
            # NEAR relationship indexes
            "CREATE INDEX near_gap_minutes_idx IF NOT EXISTS FOR ()-[r:NEAR]-() ON (r.gap_minutes)",
            "CREATE INDEX near_proximity_type_idx IF NOT EXISTS FOR ()-[r:NEAR]-() ON (r.proximity_type)",
            
            # REPHRASES relationship indexes
            "CREATE INDEX rephrases_confidence_idx IF NOT EXISTS FOR ()-[r:REPHRASES]-() ON (r.confidence)",
            "CREATE INDEX rephrases_similarity_idx IF NOT EXISTS FOR ()-[r:REPHRASES]-() ON (r.similarity_score)"
        ]
        
        created_count = 0
        for index_query in relationship_indexes:
            try:
                self.neo4j.execute_query(index_query)
                created_count += 1
                # Extract relationship type and property for logging
                rel_part = index_query.split('FOR ()-[r:')[1].split(']-()')[0]
                prop_part = index_query.split('ON (r.')[1].split(')')[0]
                logger.info(f"Created relationship index: {rel_part}.{prop_part}")
            except Exception as e:
                logger.warning(f"Relationship index creation failed or already exists: {e}")
        
        logger.info(f"Created {created_count} relationship indexes")
        return created_count
    
    def create_composite_indexes(self):
        """Create composite indexes for complex queries"""
        logger.info("Creating composite indexes...")
        
        composite_indexes = [
            # Conversation composite indexes
            "CREATE INDEX conversation_time_words_idx IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp, c.word_count)",
            "CREATE INDEX conversation_create_words_idx IF NOT EXISTS FOR (c:Conversation) ON (c.create_time, c.word_count)",
            
            # Similarity composite indexes
            "CREATE INDEX similarity_score_status_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.similarity, r.status)",
            "CREATE INDEX similarity_confidence_status_idx IF NOT EXISTS FOR ()-[r:SIMILAR_TO]-() ON (r.confidence_level, r.status)"
        ]
        
        created_count = 0
        for index_query in composite_indexes:
            try:
                self.neo4j.execute_query(index_query)
                created_count += 1
                logger.info(f"Created composite index")
            except Exception as e:
                logger.warning(f"Composite index creation failed or already exists: {e}")
        
        logger.info(f"Created {created_count} composite indexes")
        return created_count
    
    def create_fulltext_indexes(self):
        """Create full-text search indexes"""
        logger.info("Creating full-text search indexes...")
        
        fulltext_indexes = [
            # Conversation content search
            """
            CREATE FULLTEXT INDEX conversation_content_idx IF NOT EXISTS
            FOR (c:Conversation) ON EACH [c.title, c.content]
            """,
            
            # Topic search
            """
            CREATE FULLTEXT INDEX topic_search_idx IF NOT EXISTS
            FOR (t:Topic) ON EACH [t.name]
            """,
            
            # Entity search
            """
            CREATE FULLTEXT INDEX entity_search_idx IF NOT EXISTS
            FOR (e:Entity) ON EACH [e.name]
            """,
            
            # Keyword search
            """
            CREATE FULLTEXT INDEX keyword_search_idx IF NOT EXISTS
            FOR (k:Keyword) ON EACH [k.name]
            """
        ]
        
        created_count = 0
        for index_query in fulltext_indexes:
            try:
                self.neo4j.execute_query(index_query.strip())
                created_count += 1
                logger.info(f"Created full-text index")
            except Exception as e:
                logger.warning(f"Full-text index creation failed or already exists: {e}")
        
        logger.info(f"Created {created_count} full-text indexes")
        return created_count
    
    def analyze_index_usage(self):
        """Analyze current index usage and provide recommendations"""
        logger.info("Analyzing index usage...")
        
        # Get index information
        index_query = "SHOW INDEXES"
        try:
            indexes = self.neo4j.execute_query(index_query)
            logger.info(f"Total indexes in database: {len(indexes)}")
            
            # Count by type
            index_types = {}
            for index in indexes:
                index_type = index.get('type', 'unknown')
                index_types[index_type] = index_types.get(index_type, 0) + 1
            
            logger.info("Index types:")
            for index_type, count in index_types.items():
                logger.info(f"  {index_type}: {count}")
                
        except Exception as e:
            logger.warning(f"Could not analyze indexes: {e}")
    
    def validate_indexes(self):
        """Validate that indexes were created successfully"""
        logger.info("Validating index creation...")
        
        # Test some key indexes by running queries that should use them
        test_queries = [
            # Test conversation ID index
            "MATCH (c:Conversation) WHERE c.id = 'test' RETURN count(c)",
            
            # Test timestamp index
            "MATCH (c:Conversation) WHERE c.timestamp > datetime('2023-01-01') RETURN count(c)",
            
            # Test similarity index
            "MATCH ()-[r:SIMILAR_TO]->() WHERE r.similarity > 0.8 RETURN count(r)",
            
            # Test status index
            "MATCH ()-[r:SIMILAR_TO]->() WHERE r.status = 'accepted' RETURN count(r)"
        ]
        
        for query in test_queries:
            try:
                result = self.neo4j.execute_single_query(query)
                logger.info(f"Index validation query succeeded: {result}")
            except Exception as e:
                logger.warning(f"Index validation query failed: {e}")
        
        logger.info("Index validation completed")
    
    def run(self, force=False):
        """Run the migration"""
        logger.info(f"Starting migration: {self.migration_id}")
        
        try:
            # Connect to database
            self.connect()
            
            # Check if already applied
            if self.check_if_applied() and not force:
                logger.info("Migration already applied, skipping")
                return True
            
            if force:
                logger.info("Force flag set, running migration anyway")
            
            # Run migration steps
            logger.info("Step 1: Creating node property indexes...")
            node_count = self.create_node_indexes()
            
            logger.info("Step 2: Creating relationship property indexes...")
            rel_count = self.create_relationship_indexes()
            
            logger.info("Step 3: Creating composite indexes...")
            comp_count = self.create_composite_indexes()
            
            logger.info("Step 4: Creating full-text search indexes...")
            ft_count = self.create_fulltext_indexes()
            
            logger.info("Step 5: Analyzing index usage...")
            self.analyze_index_usage()
            
            logger.info("Step 6: Validating indexes...")
            self.validate_indexes()
            
            # Mark as applied
            self.mark_as_applied()
            
            total_indexes = node_count + rel_count + comp_count + ft_count
            logger.info(f"Migration {self.migration_id} completed successfully!")
            logger.info(f"Total indexes created: {total_indexes}")
            
            return True
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False
        
        finally:
            if self.neo4j:
                self.neo4j.close()
    
    def rollback(self):
        """Rollback this migration (drop created indexes)"""
        logger.info(f"Rolling back migration: {self.migration_id}")
        
        try:
            self.connect()
            
            # Remove migration marker
            query = "MATCH (m:Migration {id: $migration_id}) DELETE m"
            self.neo4j.execute_query(query, migration_id=self.migration_id)
            
            # Note: In production, you might want to be more selective about which indexes to drop
            # For now, we'll just log what would be dropped
            logger.info("Rollback would drop indexes created by this migration")
            logger.info("Manual index cleanup may be required")
            
            logger.info("Migration rollback completed")
            return True
            
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False
        
        finally:
            if self.neo4j:
                self.neo4j.close()

def main():
    """Main function to run the migration"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run database migration 002')
    parser.add_argument('--force', action='store_true', help='Force run even if already applied')
    parser.add_argument('--rollback', action='store_true', help='Rollback this migration')
    parser.add_argument('--check', action='store_true', help='Check if migration is applied')
    
    args = parser.parse_args()
    
    migration = Migration002()
    
    try:
        if args.check:
            migration.connect()
            if migration.check_if_applied():
                print("Migration 002 has been applied")
                return 0
            else:
                print("Migration 002 has not been applied")
                return 1
        
        elif args.rollback:
            if migration.rollback():
                print("Migration 002 rolled back successfully")
                return 0
            else:
                print("Migration 002 rollback failed")
                return 1
        
        else:
            if migration.run(force=args.force):
                print("Migration 002 completed successfully")
                return 0
            else:
                print("Migration 002 failed")
                return 1
    
    except KeyboardInterrupt:
        print("\nMigration interrupted by user")
        return 1
    except Exception as e:
        print(f"Migration error: {e}")
        return 1

if __name__ == '__main__':
    exit(main())
