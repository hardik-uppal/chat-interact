#!/usr/bin/env python3
"""
Migration Runner
Runs database migrations in order
"""

import os
import sys
import importlib.util
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MigrationRunner:
    """Runs database migrations in order"""
    
    def __init__(self, migrations_dir="migrations"):
        self.migrations_dir = Path(migrations_dir)
        self.migrations = []
        self.discover_migrations()
    
    def discover_migrations(self):
        """Discover all migration files"""
        if not self.migrations_dir.exists():
            logger.error(f"Migrations directory {self.migrations_dir} does not exist")
            return
        
        migration_files = sorted([f for f in self.migrations_dir.glob("*.py") if f.name != "__init__.py"])
        
        for migration_file in migration_files:
            try:
                # Extract migration number and name
                filename = migration_file.stem
                if filename.count('_') >= 1:
                    parts = filename.split('_', 1)
                    migration_num = parts[0]
                    migration_name = parts[1] if len(parts) > 1 else "unnamed"
                    
                    self.migrations.append({
                        'number': migration_num,
                        'name': migration_name,
                        'file': migration_file,
                        'module_name': filename
                    })
                    
            except Exception as e:
                logger.warning(f"Could not parse migration file {migration_file}: {e}")
        
        logger.info(f"Discovered {len(self.migrations)} migrations")
        for migration in self.migrations:
            logger.info(f"  {migration['number']}: {migration['name']}")
    
    def load_migration_class(self, migration):
        """Load migration class from file"""
        try:
            spec = importlib.util.spec_from_file_location(
                migration['module_name'], 
                migration['file']
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Look for Migration class (e.g., Migration001, Migration002)
            class_name = f"Migration{migration['number']}"
            if hasattr(module, class_name):
                return getattr(module, class_name)
            else:
                logger.error(f"Migration class {class_name} not found in {migration['file']}")
                return None
                
        except Exception as e:
            logger.error(f"Could not load migration {migration['file']}: {e}")
            return None
    
    def run_migration(self, migration, force=False):
        """Run a single migration"""
        logger.info(f"Running migration {migration['number']}: {migration['name']}")
        
        migration_class = self.load_migration_class(migration)
        if not migration_class:
            return False
        
        try:
            migration_instance = migration_class()
            return migration_instance.run(force=force)
        except Exception as e:
            logger.error(f"Migration {migration['number']} failed: {e}")
            return False
    
    def check_migration(self, migration):
        """Check if a migration has been applied"""
        migration_class = self.load_migration_class(migration)
        if not migration_class:
            return False
        
        try:
            migration_instance = migration_class()
            migration_instance.connect()
            return migration_instance.check_if_applied()
        except Exception as e:
            logger.error(f"Could not check migration {migration['number']}: {e}")
            return False
    
    def rollback_migration(self, migration):
        """Rollback a single migration"""
        logger.info(f"Rolling back migration {migration['number']}: {migration['name']}")
        
        migration_class = self.load_migration_class(migration)
        if not migration_class:
            return False
        
        try:
            migration_instance = migration_class()
            return migration_instance.rollback()
        except Exception as e:
            logger.error(f"Migration {migration['number']} rollback failed: {e}")
            return False
    
    def run_all(self, force=False):
        """Run all migrations in order"""
        logger.info("Running all migrations...")
        
        success_count = 0
        for migration in self.migrations:
            if self.run_migration(migration, force=force):
                success_count += 1
            else:
                logger.error(f"Migration {migration['number']} failed, stopping")
                break
        
        logger.info(f"Completed {success_count}/{len(self.migrations)} migrations")
        return success_count == len(self.migrations)
    
    def status(self):
        """Show status of all migrations"""
        logger.info("Migration status:")
        
        for migration in self.migrations:
            applied = self.check_migration(migration)
            status = "✅ Applied" if applied else "⏳ Pending"
            logger.info(f"  {migration['number']}: {migration['name']} - {status}")
    
    def run_specific(self, migration_number, force=False):
        """Run a specific migration by number"""
        migration = next((m for m in self.migrations if m['number'] == migration_number), None)
        
        if not migration:
            logger.error(f"Migration {migration_number} not found")
            return False
        
        return self.run_migration(migration, force=force)
    
    def rollback_specific(self, migration_number):
        """Rollback a specific migration by number"""
        migration = next((m for m in self.migrations if m['number'] == migration_number), None)
        
        if not migration:
            logger.error(f"Migration {migration_number} not found")
            return False
        
        return self.rollback_migration(migration)

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Database Migration Runner')
    parser.add_argument('--force', action='store_true', help='Force run migrations even if already applied')
    parser.add_argument('--status', action='store_true', help='Show migration status')
    parser.add_argument('--run', metavar='NUMBER', help='Run specific migration by number')
    parser.add_argument('--rollback', metavar='NUMBER', help='Rollback specific migration by number')
    parser.add_argument('--all', action='store_true', help='Run all pending migrations')
    
    args = parser.parse_args()
    
    runner = MigrationRunner()
    
    try:
        if args.status:
            runner.status()
            return 0
        
        elif args.run:
            if runner.run_specific(args.run, force=args.force):
                print(f"Migration {args.run} completed successfully")
                return 0
            else:
                print(f"Migration {args.run} failed")
                return 1
        
        elif args.rollback:
            if runner.rollback_specific(args.rollback):
                print(f"Migration {args.rollback} rolled back successfully")
                return 0
            else:
                print(f"Migration {args.rollback} rollback failed")
                return 1
        
        elif args.all:
            if runner.run_all(force=args.force):
                print("All migrations completed successfully")
                return 0
            else:
                print("Some migrations failed")
                return 1
        
        else:
            # Default: run all pending migrations
            if runner.run_all(force=args.force):
                print("All migrations completed successfully")
                return 0
            else:
                print("Some migrations failed")
                return 1
    
    except KeyboardInterrupt:
        print("\nMigration interrupted by user")
        return 1
    except Exception as e:
        print(f"Migration runner error: {e}")
        return 1

if __name__ == '__main__':
    exit(main())
