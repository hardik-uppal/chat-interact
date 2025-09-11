"""
User Preferences System
Manages persistent user settings and configurations
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from enhanced_neo4j_manager import EnhancedNeo4jManager

logger = logging.getLogger(__name__)

class UserPreferencesManager:
    """Manages user preferences with Neo4j persistence"""
    
    def __init__(self, neo4j_manager: EnhancedNeo4jManager, user_id: str = "default"):
        self.neo4j = neo4j_manager
        self.user_id = user_id
        self.default_preferences = {
            # UI Preferences
            'theme': 'light',
            'sidebar_collapsed': False,
            'compact_view': False,
            'default_tab': 'conversations',
            
            # Data Preferences
            'auto_refresh': True,
            'refresh_interval': 30000,  # milliseconds
            'suggestions_per_page': 20,
            'conversations_per_page': 50,
            
            # Filter Preferences
            'default_similarity_threshold': 0.5,
            'default_status_filter': 'all',
            'show_auto_approved': True,
            'hide_rejected': False,
            
            # Analytics Preferences
            'show_advanced_analytics': False,
            'analytics_refresh_interval': 60000,
            'export_format': 'json',
            
            # Notification Preferences
            'show_success_messages': True,
            'show_error_messages': True,
            'notification_duration': 3000,
            
            # Performance Preferences
            'enable_caching': True,
            'cache_duration': 300000,  # 5 minutes
            'lazy_load_messages': True,
            
            # Advanced Preferences
            'debug_mode': False,
            'log_level': 'INFO',
            'experimental_features': False
        }
        
        self.current_preferences = None
        self.load_preferences()
    
    def load_preferences(self) -> Dict[str, Any]:
        """Load user preferences from Neo4j"""
        try:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_PREFERENCES]->(p:Preferences)
            RETURN p.data as preferences, p.updated_at as updated_at
            ORDER BY p.updated_at DESC
            LIMIT 1
            """
            
            result = self.neo4j.execute_single_query(query, user_id=self.user_id)
            
            if result and result['preferences']:
                # Parse JSON preferences
                stored_prefs = json.loads(result['preferences'])
                
                # Merge with defaults (in case new preferences were added)
                self.current_preferences = {**self.default_preferences, **stored_prefs}
                
                logger.info(f"Loaded preferences for user {self.user_id}")
                return self.current_preferences
            else:
                # No preferences found, use defaults
                self.current_preferences = self.default_preferences.copy()
                logger.info(f"No preferences found for user {self.user_id}, using defaults")
                return self.current_preferences
                
        except Exception as e:
            logger.error(f"Error loading preferences: {e}")
            self.current_preferences = self.default_preferences.copy()
            return self.current_preferences
    
    def save_preferences(self, preferences: Dict[str, Any] = None) -> bool:
        """Save user preferences to Neo4j"""
        if preferences is None:
            preferences = self.current_preferences
        
        try:
            # Validate preferences
            validated_prefs = self.validate_preferences(preferences)
            
            query = """
            MERGE (u:User {id: $user_id})
            SET u.created_at = COALESCE(u.created_at, datetime()),
                u.updated_at = datetime()
            
            CREATE (p:Preferences {
                data: $preferences_json,
                created_at: datetime(),
                updated_at: datetime(),
                version: '1.0'
            })
            
            MERGE (u)-[:HAS_PREFERENCES]->(p)
            
            // Clean up old preferences (keep only last 5)
            WITH u
            MATCH (u)-[:HAS_PREFERENCES]->(old_p:Preferences)
            WITH old_p ORDER BY old_p.created_at DESC
            WITH collect(old_p) as all_prefs
            WHERE size(all_prefs) > 5
            UNWIND all_prefs[5..] as old_pref
            DETACH DELETE old_pref
            
            RETURN true as success
            """
            
            result = self.neo4j.execute_single_query(
                query, 
                user_id=self.user_id,
                preferences_json=json.dumps(validated_prefs)
            )
            
            if result and result['success']:
                self.current_preferences = validated_prefs
                logger.info(f"Saved preferences for user {self.user_id}")
                return True
            else:
                logger.error("Failed to save preferences")
                return False
                
        except Exception as e:
            logger.error(f"Error saving preferences: {e}")
            return False
    
    def update_preference(self, key: str, value: Any) -> bool:
        """Update a single preference"""
        if self.current_preferences is None:
            self.load_preferences()
        
        if key in self.current_preferences:
            old_value = self.current_preferences[key]
            self.current_preferences[key] = value
            
            if self.save_preferences():
                logger.info(f"Updated preference {key}: {old_value} -> {value}")
                return True
            else:
                # Revert on failure
                self.current_preferences[key] = old_value
                return False
        else:
            logger.warning(f"Unknown preference key: {key}")
            return False
    
    def update_preferences(self, updates: Dict[str, Any]) -> bool:
        """Update multiple preferences"""
        if self.current_preferences is None:
            self.load_preferences()
        
        # Store old values for rollback
        old_values = {}
        for key, value in updates.items():
            if key in self.current_preferences:
                old_values[key] = self.current_preferences[key]
                self.current_preferences[key] = value
            else:
                logger.warning(f"Unknown preference key: {key}")
        
        if self.save_preferences():
            logger.info(f"Updated {len(old_values)} preferences")
            return True
        else:
            # Rollback on failure
            for key, old_value in old_values.items():
                self.current_preferences[key] = old_value
            return False
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a single preference value"""
        if self.current_preferences is None:
            self.load_preferences()
        
        return self.current_preferences.get(key, default)
    
    def get_all_preferences(self) -> Dict[str, Any]:
        """Get all preferences"""
        if self.current_preferences is None:
            self.load_preferences()
        
        return self.current_preferences.copy()
    
    def reset_preferences(self) -> bool:
        """Reset preferences to defaults"""
        self.current_preferences = self.default_preferences.copy()
        return self.save_preferences()
    
    def validate_preferences(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and sanitize preferences"""
        validated = {}
        
        for key, value in preferences.items():
            if key in self.default_preferences:
                default_value = self.default_preferences[key]
                default_type = type(default_value)
                
                # Type validation
                if isinstance(value, default_type):
                    validated[key] = value
                else:
                    # Try to convert
                    try:
                        if default_type == bool:
                            validated[key] = bool(value)
                        elif default_type == int:
                            validated[key] = int(value)
                        elif default_type == float:
                            validated[key] = float(value)
                        elif default_type == str:
                            validated[key] = str(value)
                        else:
                            validated[key] = value
                    except (ValueError, TypeError):
                        logger.warning(f"Invalid value for {key}: {value}, using default")
                        validated[key] = default_value
                
                # Range validation for specific keys
                if key == 'refresh_interval' and validated[key] < 5000:
                    validated[key] = 5000  # Minimum 5 seconds
                elif key == 'default_similarity_threshold':
                    validated[key] = max(0.0, min(1.0, validated[key]))
                elif key == 'suggestions_per_page':
                    validated[key] = max(1, min(100, validated[key]))
                elif key == 'conversations_per_page':
                    validated[key] = max(1, min(200, validated[key]))
            else:
                logger.warning(f"Unknown preference key: {key}")
        
        # Ensure all default keys are present
        for key, default_value in self.default_preferences.items():
            if key not in validated:
                validated[key] = default_value
        
        return validated
    
    def export_preferences(self, format: str = 'json') -> str:
        """Export preferences to string"""
        if self.current_preferences is None:
            self.load_preferences()
        
        if format.lower() == 'json':
            return json.dumps(self.current_preferences, indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_preferences(self, data: str, format: str = 'json') -> bool:
        """Import preferences from string"""
        try:
            if format.lower() == 'json':
                imported_prefs = json.loads(data)
            else:
                raise ValueError(f"Unsupported import format: {format}")
            
            return self.update_preferences(imported_prefs)
            
        except Exception as e:
            logger.error(f"Error importing preferences: {e}")
            return False
    
    def get_preference_history(self, limit: int = 10) -> list:
        """Get preference change history"""
        try:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_PREFERENCES]->(p:Preferences)
            RETURN p.data as preferences, p.created_at as created_at
            ORDER BY p.created_at DESC
            LIMIT $limit
            """
            
            results = self.neo4j.execute_query(query, user_id=self.user_id, limit=limit)
            
            history = []
            for result in results:
                history.append({
                    'preferences': json.loads(result['preferences']),
                    'created_at': result['created_at'].isoformat() if result['created_at'] else None
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting preference history: {e}")
            return []
    
    def cleanup_old_preferences(self, keep_count: int = 5) -> int:
        """Clean up old preference records"""
        try:
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_PREFERENCES]->(p:Preferences)
            WITH p ORDER BY p.created_at DESC
            WITH collect(p) as all_prefs
            WHERE size(all_prefs) > $keep_count
            UNWIND all_prefs[$keep_count..] as old_pref
            DETACH DELETE old_pref
            RETURN count(old_pref) as deleted_count
            """
            
            result = self.neo4j.execute_single_query(
                query, 
                user_id=self.user_id, 
                keep_count=keep_count
            )
            
            deleted_count = result['deleted_count'] if result else 0
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old preference records")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up preferences: {e}")
            return 0

# Global instance for easy access
_global_preferences_manager = None

def get_preferences_manager(neo4j_manager: EnhancedNeo4jManager = None, user_id: str = "default") -> UserPreferencesManager:
    """Get global preferences manager instance"""
    global _global_preferences_manager
    
    if _global_preferences_manager is None and neo4j_manager is not None:
        _global_preferences_manager = UserPreferencesManager(neo4j_manager, user_id)
    
    return _global_preferences_manager
