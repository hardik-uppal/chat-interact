#!/usr/bin/env python3
"""
Enhanced Deployment Script
Deploys the enhanced conversation analysis system with all Phase 1 features
"""

import os
import sys
import subprocess
import logging
from pathlib import Path
import json
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedDeployment:
    """Handles deployment of the enhanced system"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.deployment_config = {
            'version': '2.0.0',
            'phase': 'Phase 1 - Core Infrastructure',
            'features': [
                'Component-based frontend architecture',
                'Enhanced Neo4j manager',
                'Minimal edge system (5 core edge types)',
                'State management with localStorage persistence',
                'Dynamic sidebar with contextual content',
                'Database migration system',
                'Performance indexes',
                'User preferences system',
                'Configuration management',
                'Enhanced analytics engine',
                'API v2 endpoints'
            ]
        }
    
    def check_prerequisites(self) -> bool:
        """Check if all prerequisites are met"""
        logger.info("Checking prerequisites...")
        
        # Check Python version
        if sys.version_info < (3, 8):
            logger.error("Python 3.8 or higher is required")
            return False
        
        # Check required files exist
        required_files = [
            'enhanced_neo4j_manager.py',
            'minimal_edge_manager.py',
            'user_preferences.py',
            'config_manager.py',
            'analytics_engine.py',
            'app_enhanced.py',
            'run_migrations.py',
            'templates/index_new.html',
            'static/js/store/StateManager.js',
            'static/js/components/Sidebar.js',
            'static/js/components/App.js',
            'static/css/main.css'
        ]
        
        missing_files = []
        for file_path in required_files:
            if not (self.project_root / file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            logger.error(f"Missing required files: {missing_files}")
            return False
        
        # Check if Neo4j is accessible (optional)
        try:
            from enhanced_neo4j_manager import EnhancedNeo4jManager
            neo4j = EnhancedNeo4jManager()
            if neo4j.connect():
                logger.info("✅ Neo4j connection successful")
                neo4j.close()
            else:
                logger.warning("⚠️  Neo4j not accessible - system will run in limited mode")
        except Exception as e:
            logger.warning(f"⚠️  Neo4j check failed: {e} - system will run in limited mode")
        
        logger.info("✅ Prerequisites check completed")
        return True
    
    def run_migrations(self) -> bool:
        """Run database migrations"""
        logger.info("Running database migrations...")
        
        try:
            # Run migration script
            result = subprocess.run([
                sys.executable, 'run_migrations.py', '--all'
            ], capture_output=True, text=True, cwd=self.project_root)
            
            if result.returncode == 0:
                logger.info("✅ Database migrations completed successfully")
                logger.info(result.stdout)
                return True
            else:
                logger.error("❌ Database migrations failed")
                logger.error(result.stderr)
                return False
                
        except Exception as e:
            logger.error(f"❌ Error running migrations: {e}")
            return False
    
    def setup_static_files(self) -> bool:
        """Setup static file serving"""
        logger.info("Setting up static files...")
        
        try:
            # Ensure static directories exist
            static_dirs = [
                'static/js/components',
                'static/js/services',
                'static/js/store',
                'static/css',
                'static/images'
            ]
            
            for dir_path in static_dirs:
                (self.project_root / dir_path).mkdir(parents=True, exist_ok=True)
            
            logger.info("✅ Static file structure created")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error setting up static files: {e}")
            return False
    
    def initialize_system_config(self) -> bool:
        """Initialize system configuration"""
        logger.info("Initializing system configuration...")
        
        try:
            from enhanced_neo4j_manager import EnhancedNeo4jManager
            from config_manager import ConfigurationManager
            
            # Connect to Neo4j
            neo4j = EnhancedNeo4jManager()
            if not neo4j.connect():
                logger.warning("⚠️  Could not connect to Neo4j for configuration setup")
                return True  # Continue without Neo4j
            
            # Initialize configuration manager
            config_manager = ConfigurationManager(neo4j)
            
            # Load default configuration (this will create it if it doesn't exist)
            config = config_manager.load_config()
            
            logger.info("✅ System configuration initialized")
            neo4j.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ Error initializing configuration: {e}")
            return False
    
    def validate_deployment(self) -> bool:
        """Validate the deployment"""
        logger.info("Validating deployment...")
        
        try:
            # Test import of main modules
            modules_to_test = [
                'enhanced_neo4j_manager',
                'minimal_edge_manager',
                'user_preferences',
                'config_manager',
                'analytics_engine'
            ]
            
            for module_name in modules_to_test:
                try:
                    __import__(module_name)
                    logger.info(f"✅ {module_name} imports successfully")
                except ImportError as e:
                    logger.error(f"❌ Failed to import {module_name}: {e}")
                    return False
            
            # Test basic functionality
            from enhanced_neo4j_manager import EnhancedNeo4jManager
            neo4j = EnhancedNeo4jManager()
            
            if neo4j.connect():
                # Test basic query
                result = neo4j.execute_single_query("RETURN 1 as test")
                if result and result['test'] == 1:
                    logger.info("✅ Neo4j basic query test passed")
                else:
                    logger.error("❌ Neo4j basic query test failed")
                    return False
                
                neo4j.close()
            else:
                logger.warning("⚠️  Neo4j not available for validation")
            
            logger.info("✅ Deployment validation completed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Deployment validation failed: {e}")
            return False
    
    def create_deployment_info(self) -> bool:
        """Create deployment information file"""
        logger.info("Creating deployment information...")
        
        try:
            deployment_info = {
                **self.deployment_config,
                'deployed_at': datetime.now().isoformat(),
                'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
                'deployment_status': 'success',
                'components': {
                    'frontend': {
                        'architecture': 'component-based',
                        'state_management': 'localStorage + sessionStorage',
                        'ui_framework': 'vanilla JavaScript',
                        'responsive': True
                    },
                    'backend': {
                        'framework': 'Flask',
                        'database': 'Neo4j',
                        'api_version': 'v2',
                        'features': [
                            'enhanced_neo4j_manager',
                            'minimal_edge_system',
                            'user_preferences',
                            'configuration_management',
                            'analytics_engine'
                        ]
                    },
                    'database': {
                        'type': 'Neo4j Graph Database',
                        'migrations': 'completed',
                        'indexes': 'optimized',
                        'edge_types': ['NEXT', 'NEAR', 'SIMILAR_TO', 'MENTIONS', 'REPHRASES']
                    }
                }
            }
            
            # Write deployment info
            with open(self.project_root / 'deployment_info.json', 'w') as f:
                json.dump(deployment_info, f, indent=2)
            
            logger.info("✅ Deployment information created")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating deployment info: {e}")
            return False
    
    def print_deployment_summary(self):
        """Print deployment summary"""
        print("\n" + "="*60)
        print("🚀 ENHANCED CONVERSATION ANALYSIS SYSTEM DEPLOYMENT")
        print("="*60)
        print(f"Version: {self.deployment_config['version']}")
        print(f"Phase: {self.deployment_config['phase']}")
        print(f"Deployed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("\n📋 DEPLOYED FEATURES:")
        for i, feature in enumerate(self.deployment_config['features'], 1):
            print(f"  {i:2d}. {feature}")
        
        print("\n🔧 NEXT STEPS:")
        print("  1. Start the enhanced application:")
        print("     python app_enhanced.py")
        print("\n  2. Access the application:")
        print("     http://localhost:5000 (Enhanced UI)")
        print("     http://localhost:5000/legacy (Original UI)")
        print("\n  3. Check system status:")
        print("     http://localhost:5000/api/v2/system/status")
        print("\n  4. View deployment info:")
        print("     cat deployment_info.json")
        
        print("\n📊 AVAILABLE ENDPOINTS:")
        endpoints = [
            "GET  /api/v2/edges/stats - Edge statistics",
            "POST /api/v2/edges/auto-approve - Auto-approve suggestions",
            "GET  /api/v2/edges/candidates - Auto-approval candidates",
            "GET  /api/v2/system/status - System status",
            "POST /api/v2/system/refresh - Refresh system data"
        ]
        for endpoint in endpoints:
            print(f"     {endpoint}")
        
        print("\n" + "="*60)
    
    def deploy(self) -> bool:
        """Run the complete deployment process"""
        logger.info("Starting enhanced system deployment...")
        
        steps = [
            ("Prerequisites Check", self.check_prerequisites),
            ("Static Files Setup", self.setup_static_files),
            ("Database Migrations", self.run_migrations),
            ("System Configuration", self.initialize_system_config),
            ("Deployment Validation", self.validate_deployment),
            ("Deployment Info", self.create_deployment_info)
        ]
        
        for step_name, step_function in steps:
            logger.info(f"\n--- {step_name} ---")
            if not step_function():
                logger.error(f"❌ Deployment failed at step: {step_name}")
                return False
        
        logger.info("\n✅ Enhanced system deployment completed successfully!")
        self.print_deployment_summary()
        return True

def main():
    """Main deployment function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deploy Enhanced Conversation Analysis System')
    parser.add_argument('--skip-migrations', action='store_true', help='Skip database migrations')
    parser.add_argument('--validate-only', action='store_true', help='Only run validation')
    
    args = parser.parse_args()
    
    deployment = EnhancedDeployment()
    
    try:
        if args.validate_only:
            if deployment.validate_deployment():
                print("✅ Deployment validation passed")
                return 0
            else:
                print("❌ Deployment validation failed")
                return 1
        else:
            if deployment.deploy():
                print("✅ Deployment completed successfully")
                return 0
            else:
                print("❌ Deployment failed")
                return 1
    
    except KeyboardInterrupt:
        print("\n❌ Deployment interrupted by user")
        return 1
    except Exception as e:
        print(f"❌ Deployment error: {e}")
        return 1

if __name__ == '__main__':
    exit(main())
