#!/usr/bin/env python3
"""
Migration 001: Add Enhanced Edge Schema
Migrates existing data to support the new edge types and enhanced schema
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from enhanced_neo4j_manager import EnhancedNeo4jManager
from minimal_edge_manager import MinimalEdgeManager
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Migration001:
    """Migration to add enhanced edge schema and standardize timestamps"""
    
    def __init__(self):
        self.neo4j = EnhancedNeo4jManager()
        self.edge_manager = None
        self.migration_id = "001_add_edge_schema"
        self.migration_date = datetime.now()
    
    def connect(self):
        """Connect to Neo4j database"""
        if not self.neo4j.connect():
            raise Exception("Failed to connect to Neo4j database")
        
        self.edge_manager = MinimalEdgeManager(self.neo4j)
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
            description="Add enhanced edge schema and standardize timestamps"
        )
        logger.info(f"Migration {self.migration_id} marked as applied")
    
    def backup_existing_data(self):
        """Create a backup before applying migration"""
        backup_path = f"backup_before_{self.migration_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        if self.neo4j.backup_database(backup_path):
            logger.info(f"Backup created: {backup_path}")
            return backup_path
        else:
            logger.warning("Backup failed, but continuing with migration")
            return None
    
    def standardize_timestamps(self):
        """Standardize timestamp fields across all conversations"""
        logger.info("Standardizing timestamp fields...")
        
        # Add timestamp field to conversations that don't have it
        query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NULL AND c.create_time IS NOT NULL
        SET c.timestamp = datetime({epochSeconds: c.create_time})
        RETURN count(c) as updated_count
        """
        
        result = self.neo4j.execute_single_query(query)
        count = result['updated_count'] if result else 0
        logger.info(f"Standardized timestamps for {count} conversations")
        
        return count
    
    def add_version_metadata(self):
        """Add version metadata to existing relationships"""
        logger.info("Adding version metadata to existing relationships...")
        
        # Update SIMILAR_TO relationships
        query = """
        MATCH ()-[r:SIMILAR_TO]->()
        WHERE r.version IS NULL
        SET r.version = 'legacy_v1.0',
            r.migrated_at = datetime(),
            r.confidence_level = CASE 
                WHEN r.similarity >= 0.8 THEN 'high'
                WHEN r.similarity >= 0.6 THEN 'medium'
                ELSE 'low'
            END
        RETURN count(r) as updated_count
        """
        
        result = self.neo4j.execute_single_query(query)
        count = result['updated_count'] if result else 0
        logger.info(f"Added version metadata to {count} SIMILAR_TO relationships")
        
        return count
    
    def create_minimal_edges(self):
        """Create the minimal edge set using the edge manager"""
        logger.info("Creating minimal edge set...")
        
        success = self.edge_manager.initialize_minimal_edges()
        if success:
            logger.info("Minimal edge set created successfully")
        else:
            logger.error("Failed to create minimal edge set")
            raise Exception("Minimal edge creation failed")
        
        return success
    
    def validate_migration(self):
        """Validate that the migration was successful"""
        logger.info("Validating migration...")
        
        # Check that timestamps were added
        timestamp_query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NULL AND c.create_time IS NOT NULL
        RETURN count(c) as missing_timestamps
        """
        
        result = self.neo4j.execute_single_query(timestamp_query)
        missing_timestamps = result['missing_timestamps'] if result else 0
        
        if missing_timestamps > 0:
            logger.warning(f"{missing_timestamps} conversations still missing timestamps")
        
        # Check edge statistics
        stats = self.edge_manager.get_edge_statistics()
        logger.info("Edge statistics after migration:")
        for edge_type, count in stats.items():
            logger.info(f"  {edge_type}: {count}")
        
        # Validate that we have the expected edge types
        expected_edges = ['NEXT', 'NEAR', 'SIMILAR_TO', 'MENTIONS', 'REPHRASES']
        for edge_type in expected_edges:
            if stats.get(edge_type, 0) == 0:
                logger.warning(f"No {edge_type} edges found - this might be expected for small datasets")
        
        logger.info("Migration validation completed")
        return True
    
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
            
            # Create backup
            backup_path = self.backup_existing_data()
            
            # Run migration steps
            logger.info("Step 1: Standardizing timestamps...")
            self.standardize_timestamps()
            
            logger.info("Step 2: Adding version metadata...")
            self.add_version_metadata()
            
            logger.info("Step 3: Creating performance indexes...")
            self.neo4j.create_performance_indexes()
            
            logger.info("Step 4: Creating minimal edge set...")
            self.create_minimal_edges()
            
            logger.info("Step 5: Validating migration...")
            self.validate_migration()
            
            # Mark as applied
            self.mark_as_applied()
            
            logger.info(f"Migration {self.migration_id} completed successfully!")
            if backup_path:
                logger.info(f"Backup available at: {backup_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            logger.error("You may need to restore from backup and investigate the issue")
            return False
        
        finally:
            if self.neo4j:
                self.neo4j.close()
    
    def rollback(self):
        """Rollback this migration (if possible)"""
        logger.info(f"Rolling back migration: {self.migration_id}")
        
        try:
            self.connect()
            
            # Remove migration marker
            query = "MATCH (m:Migration {id: $migration_id}) DELETE m"
            self.neo4j.execute_query(query, migration_id=self.migration_id)
            
            # Remove version metadata added by this migration
            cleanup_queries = [
                "MATCH ()-[r:SIMILAR_TO]->() WHERE r.version = 'legacy_v1.0' REMOVE r.version, r.migrated_at, r.confidence_level",
                "MATCH ()-[r:NEXT]->() WHERE r.version = 'starter_v1.0' DELETE r",
                "MATCH ()-[r:NEAR]->() WHERE r.version = 'starter_v1.0' DELETE r",
                "MATCH ()-[r:REPHRASES]->() WHERE r.version = 'starter_v1.0' DELETE r",
                "MATCH ()-[r:MENTIONS]->(k:Keyword) WHERE k.version = 'starter_v1.0' DELETE r, k"
            ]
            
            for query in cleanup_queries:
                try:
                    self.neo4j.execute_query(query)
                except Exception as e:
                    logger.warning(f"Cleanup query failed: {e}")
            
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
    
    parser = argparse.ArgumentParser(description='Run database migration 001')
    parser.add_argument('--force', action='store_true', help='Force run even if already applied')
    parser.add_argument('--rollback', action='store_true', help='Rollback this migration')
    parser.add_argument('--check', action='store_true', help='Check if migration is applied')
    
    args = parser.parse_args()
    
    migration = Migration001()
    
    try:
        if args.check:
            migration.connect()
            if migration.check_if_applied():
                print("Migration 001 has been applied")
                return 0
            else:
                print("Migration 001 has not been applied")
                return 1
        
        elif args.rollback:
            if migration.rollback():
                print("Migration 001 rolled back successfully")
                return 0
            else:
                print("Migration 001 rollback failed")
                return 1
        
        else:
            if migration.run(force=args.force):
                print("Migration 001 completed successfully")
                return 0
            else:
                print("Migration 001 failed")
                return 1
    
    except KeyboardInterrupt:
        print("\nMigration interrupted by user")
        return 1
    except Exception as e:
        print(f"Migration error: {e}")
        return 1

if __name__ == '__main__':
    exit(main())
