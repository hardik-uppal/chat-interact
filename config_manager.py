"""
Configuration Management System
Stores and manages system configuration in Neo4j
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from enhanced_neo4j_manager import EnhancedNeo4jManager

logger = logging.getLogger(__name__)

class ConfigurationManager:
    """Manages system configuration with Neo4j persistence"""
    
    def __init__(self, neo4j_manager: EnhancedNeo4jManager):
        self.neo4j = neo4j_manager
        self.config_cache = {}
        self.cache_timestamp = None
        self.cache_duration = 300  # 5 minutes
        
        # Default system configuration
        self.default_config = {
            # Database Configuration
            'database': {
                'auto_backup': True,
                'backup_interval_hours': 24,
                'max_backups': 7,
                'cleanup_old_data': True,
                'data_retention_days': 365
            },
            
            # Edge System Configuration
            'edges': {
                'auto_create_edges': True,
                'edge_creation_interval_minutes': 60,
                'similarity_threshold': 0.6,
                'auto_approval_threshold': 0.85,
                'max_edges_per_conversation': 50
            },
            
            # Analytics Configuration
            'analytics': {
                'enable_real_time': True,
                'cache_analytics': True,
                'analytics_cache_duration_minutes': 15,
                'enable_advanced_metrics': False,
                'track_user_interactions': True
            },
            
            # Performance Configuration
            'performance': {
                'enable_query_caching': True,
                'query_cache_duration_minutes': 30,
                'max_concurrent_requests': 100,
                'request_timeout_seconds': 30,
                'enable_compression': True
            },
            
            # Security Configuration
            'security': {
                'enable_rate_limiting': True,
                'max_requests_per_minute': 1000,
                'enable_cors': True,
                'allowed_origins': ['*'],
                'log_security_events': True
            },
            
            # Feature Flags
            'features': {
                'enable_experimental_edges': False,
                'enable_ml_suggestions': False,
                'enable_real_time_updates': True,
                'enable_advanced_search': True,
                'enable_export_features': True
            },
            
            # Notification Configuration
            'notifications': {
                'enable_email_notifications': False,
                'enable_webhook_notifications': False,
                'notification_batch_size': 10,
                'notification_retry_attempts': 3
            },
            
            # System Maintenance
            'maintenance': {
                'auto_optimize_database': True,
                'optimization_interval_hours': 168,  # Weekly
                'enable_health_checks': True,
                'health_check_interval_minutes': 5,
                'log_performance_metrics': True
            }
        }
    
    def load_config(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Load configuration from Neo4j with caching"""
        # Check cache first
        if not force_refresh and self._is_cache_valid():
            return self.config_cache
        
        try:
            query = """
            MATCH (c:SystemConfig)
            RETURN c.category as category, c.data as data, c.updated_at as updated_at
            ORDER BY c.updated_at DESC
            """
            
            results = self.neo4j.execute_query(query)
            
            if results:
                # Merge all configuration categories
                merged_config = {}
                for result in results:
                    category = result['category']
                    config_data = json.loads(result['data'])
                    merged_config[category] = config_data
                
                # Merge with defaults for any missing categories
                final_config = {**self.default_config}
                for category, data in merged_config.items():
                    if category in final_config:
                        final_config[category] = {**final_config[category], **data}
                    else:
                        final_config[category] = data
                
                # Update cache
                self.config_cache = final_config
                self.cache_timestamp = datetime.now()
                
                logger.info("Loaded system configuration from Neo4j")
                return final_config
            else:
                # No configuration found, use defaults and save them
                logger.info("No configuration found, using defaults")
                self.save_config(self.default_config)
                self.config_cache = self.default_config.copy()
                self.cache_timestamp = datetime.now()
                return self.config_cache
                
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            # Fall back to defaults
            self.config_cache = self.default_config.copy()
            self.cache_timestamp = datetime.now()
            return self.config_cache
    
    def save_config(self, config: Dict[str, Any]) -> bool:
        """Save configuration to Neo4j"""
        try:
            # Validate configuration
            validated_config = self._validate_config(config)
            
            # Save each category separately
            success_count = 0
            for category, data in validated_config.items():
                query = """
                MERGE (c:SystemConfig {category: $category})
                SET c.data = $data_json,
                    c.updated_at = datetime(),
                    c.version = '1.0'
                ON CREATE SET c.created_at = datetime()
                RETURN c.category as saved_category
                """
                
                result = self.neo4j.execute_single_query(
                    query,
                    category=category,
                    data_json=json.dumps(data)
                )
                
                if result and result['saved_category']:
                    success_count += 1
            
            if success_count == len(validated_config):
                # Update cache
                self.config_cache = validated_config
                self.cache_timestamp = datetime.now()
                
                logger.info(f"Saved {success_count} configuration categories")
                return True
            else:
                logger.error(f"Only saved {success_count}/{len(validated_config)} configuration categories")
                return False
                
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False
    
    def get_config(self, category: str = None, key: str = None, default: Any = None) -> Any:
        """Get configuration value(s)"""
        config = self.load_config()
        
        if category is None:
            return config
        
        if category not in config:
            return default
        
        if key is None:
            return config[category]
        
        return config[category].get(key, default)
    
    def update_config(self, category: str, key: str = None, value: Any = None, updates: Dict[str, Any] = None) -> bool:
        """Update configuration value(s)"""
        config = self.load_config()
        
        if category not in config:
            config[category] = {}
        
        if updates:
            # Batch update
            config[category].update(updates)
        elif key is not None and value is not None:
            # Single update
            config[category][key] = value
        else:
            logger.error("Either key/value or updates must be provided")
            return False
        
        return self.save_config(config)
    
    def delete_config(self, category: str, key: str = None) -> bool:
        """Delete configuration category or key"""
        try:
            if key is None:
                # Delete entire category
                query = """
                MATCH (c:SystemConfig {category: $category})
                DELETE c
                RETURN count(c) as deleted_count
                """
                
                result = self.neo4j.execute_single_query(query, category=category)
                deleted = result['deleted_count'] if result else 0
                
                if deleted > 0:
                    # Update cache
                    if category in self.config_cache:
                        del self.config_cache[category]
                    logger.info(f"Deleted configuration category: {category}")
                    return True
            else:
                # Delete specific key
                config = self.load_config()
                if category in config and key in config[category]:
                    del config[category][key]
                    return self.save_config(config)
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting configuration: {e}")
            return False
    
    def reset_config(self, category: str = None) -> bool:
        """Reset configuration to defaults"""
        if category is None:
            # Reset all configuration
            return self.save_config(self.default_config)
        else:
            # Reset specific category
            if category in self.default_config:
                return self.update_config(category, updates=self.default_config[category])
            else:
                logger.error(f"Unknown configuration category: {category}")
                return False
    
    def get_config_history(self, category: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get configuration change history"""
        try:
            if category:
                query = """
                MATCH (c:SystemConfig {category: $category})
                RETURN c.category as category, c.data as data, c.updated_at as updated_at
                ORDER BY c.updated_at DESC
                LIMIT $limit
                """
                results = self.neo4j.execute_query(query, category=category, limit=limit)
            else:
                query = """
                MATCH (c:SystemConfig)
                RETURN c.category as category, c.data as data, c.updated_at as updated_at
                ORDER BY c.updated_at DESC
                LIMIT $limit
                """
                results = self.neo4j.execute_query(query, limit=limit)
            
            history = []
            for result in results:
                history.append({
                    'category': result['category'],
                    'data': json.loads(result['data']),
                    'updated_at': result['updated_at'].isoformat() if result['updated_at'] else None
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting configuration history: {e}")
            return []
    
    def export_config(self, format: str = 'json') -> str:
        """Export configuration to string"""
        config = self.load_config()
        
        if format.lower() == 'json':
            return json.dumps(config, indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_config(self, data: str, format: str = 'json', merge: bool = True) -> bool:
        """Import configuration from string"""
        try:
            if format.lower() == 'json':
                imported_config = json.loads(data)
            else:
                raise ValueError(f"Unsupported import format: {format}")
            
            if merge:
                # Merge with existing configuration
                current_config = self.load_config()
                for category, data in imported_config.items():
                    if category in current_config:
                        current_config[category].update(data)
                    else:
                        current_config[category] = data
                return self.save_config(current_config)
            else:
                # Replace entire configuration
                return self.save_config(imported_config)
                
        except Exception as e:
            logger.error(f"Error importing configuration: {e}")
            return False
    
    def validate_config_integrity(self) -> Dict[str, Any]:
        """Validate configuration integrity and return report"""
        config = self.load_config()
        report = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'missing_categories': [],
            'unknown_categories': []
        }
        
        # Check for missing default categories
        for category in self.default_config:
            if category not in config:
                report['missing_categories'].append(category)
                report['warnings'].append(f"Missing configuration category: {category}")
        
        # Check for unknown categories
        for category in config:
            if category not in self.default_config:
                report['unknown_categories'].append(category)
                report['warnings'].append(f"Unknown configuration category: {category}")
        
        # Validate specific configuration values
        try:
            # Database configuration
            if 'database' in config:
                db_config = config['database']
                if db_config.get('backup_interval_hours', 0) < 1:
                    report['errors'].append("backup_interval_hours must be at least 1")
                if db_config.get('data_retention_days', 0) < 1:
                    report['errors'].append("data_retention_days must be at least 1")
            
            # Performance configuration
            if 'performance' in config:
                perf_config = config['performance']
                if perf_config.get('max_concurrent_requests', 0) < 1:
                    report['errors'].append("max_concurrent_requests must be at least 1")
                if perf_config.get('request_timeout_seconds', 0) < 1:
                    report['errors'].append("request_timeout_seconds must be at least 1")
            
            # Edge configuration
            if 'edges' in config:
                edge_config = config['edges']
                threshold = edge_config.get('similarity_threshold', 0)
                if not (0 <= threshold <= 1):
                    report['errors'].append("similarity_threshold must be between 0 and 1")
                
                auto_threshold = edge_config.get('auto_approval_threshold', 0)
                if not (0 <= auto_threshold <= 1):
                    report['errors'].append("auto_approval_threshold must be between 0 and 1")
        
        except Exception as e:
            report['errors'].append(f"Configuration validation error: {e}")
        
        if report['errors']:
            report['valid'] = False
        
        return report
    
    def _validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and sanitize configuration"""
        validated = {}
        
        for category, data in config.items():
            if isinstance(data, dict):
                validated[category] = data
            else:
                logger.warning(f"Invalid configuration data for category {category}")
                if category in self.default_config:
                    validated[category] = self.default_config[category]
        
        return validated
    
    def _is_cache_valid(self) -> bool:
        """Check if configuration cache is still valid"""
        if not self.config_cache or not self.cache_timestamp:
            return False
        
        age_seconds = (datetime.now() - self.cache_timestamp).total_seconds()
        return age_seconds < self.cache_duration
    
    def clear_cache(self):
        """Clear configuration cache"""
        self.config_cache = {}
        self.cache_timestamp = None
        logger.info("Configuration cache cleared")

# Global instance for easy access
_global_config_manager = None

def get_config_manager(neo4j_manager: EnhancedNeo4jManager = None) -> ConfigurationManager:
    """Get global configuration manager instance"""
    global _global_config_manager
    
    if _global_config_manager is None and neo4j_manager is not None:
        _global_config_manager = ConfigurationManager(neo4j_manager)
    
    return _global_config_manager
