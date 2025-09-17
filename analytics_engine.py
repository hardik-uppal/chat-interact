"""
Enhanced Analytics Engine
Real-time analytics with caching and advanced metrics
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import time
from enhanced_neo4j_manager import EnhancedNeo4jManager
from config_manager import ConfigurationManager

logger = logging.getLogger(__name__)

class AnalyticsEngine:
    """Enhanced analytics engine with real-time capabilities and caching"""
    
    def __init__(self, neo4j_manager: EnhancedNeo4jManager, config_manager: ConfigurationManager = None):
        self.neo4j = neo4j_manager
        self.config = config_manager
        self.cache = {}
        self.cache_timestamps = {}
        self.default_cache_duration = 900  # 15 minutes
        
        # Metrics tracking
        self.metrics_history = defaultdict(list)
        self.query_performance = {}
        
    def get_basic_analytics(self, use_cache: bool = True) -> Dict[str, Any]:
        """Get basic system analytics"""
        cache_key = "basic_analytics"
        
        if use_cache and self._is_cached(cache_key):
            return self.cache[cache_key]
        
        start_time = time.time()
        
        try:
            analytics = {}
            
            # Basic conversation statistics
            conv_stats = self._get_conversation_statistics()
            analytics.update(conv_stats)
            
            # Graph statistics
            graph_stats = self._get_graph_statistics()
            analytics['graph_statistics'] = graph_stats
            
            # Edge statistics
            edge_stats = self._get_edge_statistics()
            analytics['edge_statistics'] = edge_stats
            
            # Feedback statistics
            feedback_stats = self._get_feedback_statistics()
            analytics['feedback_statistics'] = feedback_stats
            
            # Date range
            date_range = self._get_date_range()
            analytics['date_range'] = date_range
            
            # Top topics
            top_topics = self._get_top_topics(10)
            analytics['top_topics'] = top_topics
            
            # Cache the results
            self._cache_result(cache_key, analytics)
            
            # Track performance
            query_time = time.time() - start_time
            self._track_query_performance("basic_analytics", query_time)
            
            logger.info(f"Generated basic analytics in {query_time:.2f}s")
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating basic analytics: {e}")
            return {'error': str(e)}
    
    def get_advanced_analytics(self, use_cache: bool = True) -> Dict[str, Any]:
        """Get advanced analytics with deeper insights"""
        cache_key = "advanced_analytics"
        
        if use_cache and self._is_cached(cache_key):
            return self.cache[cache_key]
        
        start_time = time.time()
        
        try:
            analytics = {}
            
            # Conversation patterns
            patterns = self._analyze_conversation_patterns()
            analytics['conversation_patterns'] = patterns
            
            # Similarity distribution
            similarity_dist = self._analyze_similarity_distribution()
            analytics['similarity_distribution'] = similarity_dist
            
            # Temporal analysis
            temporal = self._analyze_temporal_patterns()
            analytics['temporal_analysis'] = temporal
            
            # Topic evolution
            topic_evolution = self._analyze_topic_evolution()
            analytics['topic_evolution'] = topic_evolution
            
            # Network metrics
            network_metrics = self._calculate_network_metrics()
            analytics['network_metrics'] = network_metrics
            
            # Quality metrics
            quality_metrics = self._calculate_quality_metrics()
            analytics['quality_metrics'] = quality_metrics
            
            # Cache the results
            self._cache_result(cache_key, analytics)
            
            # Track performance
            query_time = time.time() - start_time
            self._track_query_performance("advanced_analytics", query_time)
            
            logger.info(f"Generated advanced analytics in {query_time:.2f}s")
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating advanced analytics: {e}")
            return {'error': str(e)}
    
    def get_real_time_metrics(self) -> Dict[str, Any]:
        """Get real-time system metrics (not cached)"""
        try:
            metrics = {}
            
            # Current activity
            current_activity = self._get_current_activity()
            metrics['current_activity'] = current_activity
            
            # Recent changes
            recent_changes = self._get_recent_changes()
            metrics['recent_changes'] = recent_changes
            
            # System performance
            performance = self._get_system_performance()
            metrics['system_performance'] = performance
            
            # Cache statistics
            cache_stats = self._get_cache_statistics()
            metrics['cache_statistics'] = cache_stats
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error generating real-time metrics: {e}")
            return {'error': str(e)}
    
    def get_custom_analytics(self, query_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate custom analytics based on configuration"""
        try:
            analytics = {}
            
            # Time range filter
            time_range = query_config.get('time_range', {})
            start_date = time_range.get('start')
            end_date = time_range.get('end')
            
            # Filters
            filters = query_config.get('filters', {})
            
            # Metrics to include
            metrics = query_config.get('metrics', [])
            
            for metric in metrics:
                if metric == 'conversation_growth':
                    analytics[metric] = self._calculate_conversation_growth(start_date, end_date)
                elif metric == 'similarity_trends':
                    analytics[metric] = self._calculate_similarity_trends(start_date, end_date)
                elif metric == 'topic_popularity':
                    analytics[metric] = self._calculate_topic_popularity(start_date, end_date, filters)
                elif metric == 'user_engagement':
                    analytics[metric] = self._calculate_user_engagement(start_date, end_date)
                elif metric == 'edge_effectiveness':
                    analytics[metric] = self._calculate_edge_effectiveness(start_date, end_date)
            
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating custom analytics: {e}")
            return {'error': str(e)}
    
    def _get_conversation_statistics(self) -> Dict[str, Any]:
        """Get basic conversation statistics"""
        query = """
        MATCH (c:Conversation)
        RETURN count(c) as total_conversations,
               sum(c.word_count) as total_words,
               avg(c.word_count) as avg_words,
               min(c.word_count) as min_words,
               max(c.word_count) as max_words,
               count(CASE WHEN c.word_count > 50 THEN 1 END) as substantial_conversations
        """
        
        result = self.neo4j.execute_single_query(query)
        
        if result:
            return {
                'total_conversations': result['total_conversations'],
                'total_words': result['total_words'],
                'average_words_per_conversation': int(result['avg_words']) if result['avg_words'] else 0,
                'min_words': result['min_words'],
                'max_words': result['max_words'],
                'conversations_with_content': result['substantial_conversations']
            }
        
        return {}
    
    def _get_graph_statistics(self) -> Dict[str, Any]:
        """Get graph database statistics"""
        queries = {
            'conversation_count': "MATCH (c:Conversation) RETURN count(c) as count",
            'topic_count': "MATCH (t:Topic) RETURN count(t) as count",
            'entity_count': "MATCH (e:Entity) RETURN count(e) as count",
            'keyword_count': "MATCH (k:Keyword) RETURN count(k) as count",
            'similarity_relationships': "MATCH ()-[r:SIMILAR_TO]->() RETURN count(r) as count",
            'next_relationships': "MATCH ()-[r:NEXT]->() RETURN count(r) as count",
            'near_relationships': "MATCH ()-[r:NEAR]->() RETURN count(r) as count",
            'mentions_relationships': "MATCH ()-[r:MENTIONS]->() RETURN count(r) as count",
            'rephrases_relationships': "MATCH ()-[r:REPHRASES]->() RETURN count(r) as count"
        }
        
        stats = {}
        for key, query in queries.items():
            try:
                result = self.neo4j.execute_single_query(query)
                stats[key] = result['count'] if result else 0
            except Exception as e:
                logger.warning(f"Error getting {key}: {e}")
                stats[key] = 0
        
        return stats
    
    def _get_edge_statistics(self) -> Dict[str, Any]:
        """Get detailed edge statistics"""
        query = """
        MATCH ()-[r:SIMILAR_TO]->()
        RETURN r.status as status, count(r) as count
        """
        
        results = self.neo4j.execute_query(query)
        edge_stats = {'accepted': 0, 'rejected': 0, 'suggested': 0}
        
        for result in results:
            status = result.get('status', 'suggested')
            count = result.get('count', 0)
            if status in edge_stats:
                edge_stats[status] = count
            else:
                edge_stats['suggested'] += count
        
        # Add confidence distribution
        confidence_query = """
        MATCH ()-[r:SIMILAR_TO]->()
        WHERE r.confidence_level IS NOT NULL
        RETURN r.confidence_level as confidence, count(r) as count
        """
        
        confidence_results = self.neo4j.execute_query(confidence_query)
        confidence_dist = {}
        for result in confidence_results:
            confidence_dist[result['confidence']] = result['count']
        
        edge_stats['confidence_distribution'] = confidence_dist
        
        return edge_stats
    
    def _get_feedback_statistics(self) -> Dict[str, Any]:
        """Get user feedback statistics"""
        return self.neo4j.get_feedback_statistics()
    
    def _get_date_range(self) -> Dict[str, str]:
        """Get conversation date range"""
        return self.neo4j.get_date_range()
    
    def _get_top_topics(self, limit: int) -> List[Dict[str, Any]]:
        """Get top topics by frequency"""
        return self.neo4j.get_top_topics(limit)
    
    def _analyze_conversation_patterns(self) -> Dict[str, Any]:
        """Analyze conversation patterns"""
        patterns = {}
        
        # Word count distribution
        word_dist_query = """
        MATCH (c:Conversation)
        WITH CASE 
            WHEN c.word_count < 50 THEN 'short'
            WHEN c.word_count < 200 THEN 'medium'
            WHEN c.word_count < 500 THEN 'long'
            ELSE 'very_long'
        END as category, count(c) as count
        RETURN category, count
        """
        
        word_dist_results = self.neo4j.execute_query(word_dist_query)
        patterns['word_count_distribution'] = {r['category']: r['count'] for r in word_dist_results}
        
        # Topic diversity
        topic_diversity_query = """
        MATCH (c:Conversation)-[:DISCUSSES]->(t:Topic)
        WITH c, count(t) as topic_count
        RETURN avg(topic_count) as avg_topics_per_conversation,
               min(topic_count) as min_topics,
               max(topic_count) as max_topics
        """
        
        topic_div_result = self.neo4j.execute_single_query(topic_diversity_query)
        if topic_div_result:
            patterns['topic_diversity'] = {
                'avg_topics_per_conversation': float(topic_div_result['avg_topics_per_conversation']) if topic_div_result['avg_topics_per_conversation'] else 0,
                'min_topics': topic_div_result['min_topics'],
                'max_topics': topic_div_result['max_topics']
            }
        
        return patterns
    
    def _analyze_similarity_distribution(self) -> Dict[str, Any]:
        """Analyze similarity score distribution"""
        query = """
        MATCH ()-[r:SIMILAR_TO]->()
        WITH CASE 
            WHEN r.similarity >= 0.9 THEN 'very_high'
            WHEN r.similarity >= 0.8 THEN 'high'
            WHEN r.similarity >= 0.7 THEN 'medium_high'
            WHEN r.similarity >= 0.6 THEN 'medium'
            WHEN r.similarity >= 0.5 THEN 'medium_low'
            ELSE 'low'
        END as similarity_range, count(r) as count
        RETURN similarity_range, count
        ORDER BY count DESC
        """
        
        results = self.neo4j.execute_query(query)
        distribution = {r['similarity_range']: r['count'] for r in results}
        
        # Calculate statistics
        stats_query = """
        MATCH ()-[r:SIMILAR_TO]->()
        RETURN avg(r.similarity) as avg_similarity,
               min(r.similarity) as min_similarity,
               max(r.similarity) as max_similarity,
               count(r) as total_similarities
        """
        
        stats_result = self.neo4j.execute_single_query(stats_query)
        
        return {
            'distribution': distribution,
            'statistics': {
                'average': float(stats_result['avg_similarity']) if stats_result and stats_result['avg_similarity'] else 0,
                'minimum': float(stats_result['min_similarity']) if stats_result and stats_result['min_similarity'] else 0,
                'maximum': float(stats_result['max_similarity']) if stats_result and stats_result['max_similarity'] else 0,
                'total_count': stats_result['total_similarities'] if stats_result else 0
            }
        }
    
    def _analyze_temporal_patterns(self) -> Dict[str, Any]:
        """Analyze temporal patterns in conversations"""
        patterns = {}
        
        # Conversations by day of week
        dow_query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NOT NULL
        WITH c.timestamp.dayOfWeek as day_of_week, count(c) as count
        RETURN day_of_week, count
        ORDER BY day_of_week
        """
        
        dow_results = self.neo4j.execute_query(dow_query)
        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        patterns['by_day_of_week'] = {}
        
        for result in dow_results:
            day_index = result['day_of_week'] - 1  # Neo4j uses 1-7, we want 0-6
            if 0 <= day_index < 7:
                patterns['by_day_of_week'][day_names[day_index]] = result['count']
        
        # Conversations by hour
        hour_query = """
        MATCH (c:Conversation)
        WHERE c.timestamp IS NOT NULL
        WITH c.timestamp.hour as hour, count(c) as count
        RETURN hour, count
        ORDER BY hour
        """
        
        hour_results = self.neo4j.execute_query(hour_query)
        patterns['by_hour'] = {r['hour']: r['count'] for r in hour_results}
        
        return patterns
    
    def _analyze_topic_evolution(self) -> Dict[str, Any]:
        """Analyze how topics evolve over time"""
        query = """
        MATCH (c:Conversation)-[:DISCUSSES]->(t:Topic)
        WHERE c.timestamp IS NOT NULL
        WITH t.name as topic, date(c.timestamp) as date, count(c) as daily_count
        RETURN topic, date, daily_count
        ORDER BY topic, date
        """
        
        results = self.neo4j.execute_query(query)
        
        # Group by topic
        topic_evolution = defaultdict(list)
        for result in results:
            topic = result['topic']
            date_str = result['date'].isoformat() if result['date'] else 'unknown'
            count = result['daily_count']
            
            topic_evolution[topic].append({
                'date': date_str,
                'count': count
            })
        
        # Find trending topics (topics with increasing mentions)
        trending_topics = []
        for topic, data_points in topic_evolution.items():
            if len(data_points) >= 2:
                recent_avg = sum(dp['count'] for dp in data_points[-3:]) / min(3, len(data_points))
                early_avg = sum(dp['count'] for dp in data_points[:3]) / min(3, len(data_points))
                
                if recent_avg > early_avg * 1.5:  # 50% increase
                    trending_topics.append({
                        'topic': topic,
                        'growth_factor': recent_avg / early_avg if early_avg > 0 else float('inf'),
                        'recent_average': recent_avg,
                        'early_average': early_avg
                    })
        
        # Sort by growth factor
        trending_topics.sort(key=lambda x: x['growth_factor'], reverse=True)
        
        return {
            'topic_timeline': dict(topic_evolution),
            'trending_topics': trending_topics[:10]  # Top 10 trending
        }
    
    def _calculate_network_metrics(self) -> Dict[str, Any]:
        """Calculate network analysis metrics"""
        metrics = {}
        
        # Graph density
        density_query = """
        MATCH (c:Conversation)
        WITH count(c) as node_count
        MATCH ()-[r:SIMILAR_TO]->()
        WITH node_count, count(r) as edge_count
        RETURN node_count, edge_count, 
               (2.0 * edge_count) / (node_count * (node_count - 1)) as density
        """
        
        density_result = self.neo4j.execute_single_query(density_query)
        if density_result:
            metrics['graph_density'] = float(density_result['density']) if density_result['density'] else 0
            metrics['node_count'] = density_result['node_count']
            metrics['edge_count'] = density_result['edge_count']
        
        # Average degree
        degree_query = """
        MATCH (c:Conversation)
        OPTIONAL MATCH (c)-[r:SIMILAR_TO]-()
        WITH c, count(r) as degree
        RETURN avg(degree) as avg_degree, max(degree) as max_degree, min(degree) as min_degree
        """
        
        degree_result = self.neo4j.execute_single_query(degree_query)
        if degree_result:
            metrics['average_degree'] = float(degree_result['avg_degree']) if degree_result['avg_degree'] else 0
            metrics['max_degree'] = degree_result['max_degree']
            metrics['min_degree'] = degree_result['min_degree']
        
        return metrics
    
    def _calculate_quality_metrics(self) -> Dict[str, Any]:
        """Calculate data quality metrics"""
        metrics = {}
        
        # Completeness metrics
        completeness_query = """
        MATCH (c:Conversation)
        RETURN count(c) as total,
               count(CASE WHEN c.title IS NOT NULL AND c.title <> '' THEN 1 END) as with_title,
               count(CASE WHEN c.content IS NOT NULL AND c.content <> '' THEN 1 END) as with_content,
               count(CASE WHEN c.timestamp IS NOT NULL THEN 1 END) as with_timestamp,
               count(CASE WHEN c.word_count > 0 THEN 1 END) as with_word_count
        """
        
        completeness_result = self.neo4j.execute_single_query(completeness_query)
        if completeness_result:
            total = completeness_result['total']
            metrics['completeness'] = {
                'title_completeness': (completeness_result['with_title'] / total * 100) if total > 0 else 0,
                'content_completeness': (completeness_result['with_content'] / total * 100) if total > 0 else 0,
                'timestamp_completeness': (completeness_result['with_timestamp'] / total * 100) if total > 0 else 0,
                'word_count_completeness': (completeness_result['with_word_count'] / total * 100) if total > 0 else 0
            }
        
        # Consistency metrics
        consistency_query = """
        MATCH ()-[r:SIMILAR_TO]->()
        RETURN count(r) as total_similarities,
               count(CASE WHEN r.status IS NOT NULL THEN 1 END) as with_status,
               count(CASE WHEN r.similarity IS NOT NULL THEN 1 END) as with_similarity,
               count(CASE WHEN r.reason IS NOT NULL THEN 1 END) as with_reason
        """
        
        consistency_result = self.neo4j.execute_single_query(consistency_query)
        if consistency_result:
            total_sim = consistency_result['total_similarities']
            metrics['consistency'] = {
                'status_consistency': (consistency_result['with_status'] / total_sim * 100) if total_sim > 0 else 0,
                'similarity_consistency': (consistency_result['with_similarity'] / total_sim * 100) if total_sim > 0 else 0,
                'reason_consistency': (consistency_result['with_reason'] / total_sim * 100) if total_sim > 0 else 0
            }
        
        return metrics
    
    def _get_current_activity(self) -> Dict[str, Any]:
        """Get current system activity"""
        # This would typically include real-time metrics
        # For now, we'll return recent activity
        
        recent_time = datetime.now() - timedelta(hours=1)
        
        activity = {
            'active_users': 1,  # Placeholder - would track actual user sessions
            'recent_queries': len(self.query_performance),
            'cache_hit_rate': self._calculate_cache_hit_rate(),
            'average_response_time': self._calculate_average_response_time()
        }
        
        return activity
    
    def _get_recent_changes(self) -> List[Dict[str, Any]]:
        """Get recent system changes"""
        # This would track recent database changes
        # For now, return placeholder data
        
        return [
            {
                'timestamp': datetime.now().isoformat(),
                'type': 'suggestion_feedback',
                'description': 'User provided feedback on similarity suggestion'
            }
        ]
    
    def _get_system_performance(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        return {
            'query_performance': dict(self.query_performance),
            'cache_statistics': self._get_cache_statistics(),
            'memory_usage': 'N/A',  # Would implement actual memory tracking
            'database_connections': 1  # Would track actual connections
        }
    
    def _get_cache_statistics(self) -> Dict[str, Any]:
        """Get cache usage statistics"""
        return {
            'cached_items': len(self.cache),
            'cache_size_mb': 'N/A',  # Would calculate actual size
            'hit_rate': self._calculate_cache_hit_rate()
        }
    
    def _calculate_cache_hit_rate(self) -> float:
        """Calculate cache hit rate"""
        # Placeholder implementation
        return 0.85  # 85% hit rate
    
    def _calculate_average_response_time(self) -> float:
        """Calculate average response time"""
        if not self.query_performance:
            return 0.0
        
        total_time = sum(self.query_performance.values())
        return total_time / len(self.query_performance)
    
    def _is_cached(self, key: str) -> bool:
        """Check if result is cached and still valid"""
        if key not in self.cache or key not in self.cache_timestamps:
            return False
        
        cache_duration = self.default_cache_duration
        if self.config:
            cache_duration = self.config.get_config('analytics', 'analytics_cache_duration_minutes', 15) * 60
        
        age = (datetime.now() - self.cache_timestamps[key]).total_seconds()
        return age < cache_duration
    
    def _cache_result(self, key: str, result: Any):
        """Cache a result"""
        self.cache[key] = result
        self.cache_timestamps[key] = datetime.now()
    
    def _track_query_performance(self, query_name: str, execution_time: float):
        """Track query performance"""
        self.query_performance[query_name] = execution_time
        
        # Keep only recent performance data
        if len(self.query_performance) > 100:
            # Remove oldest entries
            sorted_items = sorted(self.query_performance.items(), key=lambda x: x[1])
            self.query_performance = dict(sorted_items[-50:])
    
    def clear_cache(self):
        """Clear analytics cache"""
        self.cache.clear()
        self.cache_timestamps.clear()
        logger.info("Analytics cache cleared")
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get information about cached data"""
        return {
            'cached_keys': list(self.cache.keys()),
            'cache_timestamps': {k: v.isoformat() for k, v in self.cache_timestamps.items()},
            'cache_sizes': {k: len(str(v)) for k, v in self.cache.items()}
        }

# Global instance for easy access
_global_analytics_engine = None

def get_analytics_engine(neo4j_manager: EnhancedNeo4jManager = None, config_manager: ConfigurationManager = None) -> AnalyticsEngine:
    """Get global analytics engine instance"""
    global _global_analytics_engine
    
    if _global_analytics_engine is None and neo4j_manager is not None:
        _global_analytics_engine = AnalyticsEngine(neo4j_manager, config_manager)

    return _global_analytics_engine


class ZettelkastenAnalytics:
    """Light‑weight writers for the Zettelkasten build pipeline."""

    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager

    def write_insights(self, output_dir: str = "reports") -> None:
        """Write insight markdown and suggested links CSV."""
        import os
        import csv

        os.makedirs(output_dir, exist_ok=True)
        nodes = self.neo4j.fetch_nodes()
        suggestions = self.neo4j.fetch_suggestions()
        orphans = self.neo4j.fetch_orphans()

        hubs = sorted(nodes, key=lambda n: n.get("pr", 0), reverse=True)[:5]
        bridges = sorted(nodes, key=lambda n: n.get("btw", 0), reverse=True)[:5]
        clusters = {}
        for n in nodes:
            clusters.setdefault(n.get("community"), []).append(n)

        # Generate labels for communities
        community_labels = {}
        for cid, members in clusters.items():
            if len(members) >= 2:  # Generate labels for communities with 2+ members
                community_labels[cid] = self.generate_community_label(members)

        insight_path = os.path.join(output_dir, "insights.md")
        with open(insight_path, "w", encoding="utf-8") as f:
            f.write("# Insights\n\n")
            f.write("## Hubs\n")
            for n in hubs:
                f.write(f"- {n['title']} ({n['id']}) PR={n.get('pr',0):.3f}\n")
            f.write("\n## Bridges\n")
            for n in bridges:
                f.write(f"- {n['title']} ({n['id']}) BTW={n.get('btw',0):.3f}\n")
            f.write("\n## Clusters\n")
            # Sort clusters by size (descending)
            sorted_clusters = sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True)
            for cid, members in sorted_clusters:
                label = community_labels.get(cid, f"Community {cid}")
                f.write(f"- {label}: {len(members)} nodes\n")
            f.write("\n## Orphans\n")
            for n in orphans:
                f.write(f"- {n['title']} ({n['id']})\n")

        # suggested links CSV
        csv_path = os.path.join(output_dir, "suggested_links.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=["source", "target", "score"])
            writer.writeheader()
            writer.writerows(suggestions)

    def generate_community_label(self, members: list) -> str:
        """Generate a meaningful label for a community based on its members' titles."""
        import re
        from collections import Counter
        
        # Extract keywords from titles
        all_words = []
        for member in members:
            title = member.get('title', '').lower()
            # Remove common words and extract meaningful terms
            words = re.findall(r'\b[a-zA-Z]{3,}\b', title)
            # Filter out common stop words
            stop_words = {'the', 'and', 'for', 'with', 'from', 'about', 'help', 'how', 'what', 'where', 'when', 'why', 'best', 'good', 'new', 'get', 'make', 'take', 'find', 'need', 'want', 'can', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall'}
            filtered_words = [w for w in words if w not in stop_words and len(w) > 3]
            all_words.extend(filtered_words)
        
        # Count word frequencies
        word_counts = Counter(all_words)
        
        # Get most common meaningful words
        common_words = [word for word, count in word_counts.most_common(5) if count >= 2]
        
        # Create label based on patterns
        if 'vancouver' in common_words or 'burnaby' in common_words or 'richmond' in common_words:
            return "Vancouver & Local Activities"
        elif any(word in common_words for word in ['birthday', 'party', 'wedding', 'celebration', 'diwali', 'gift']):
            return "Social Events & Celebrations"
        elif any(word in common_words for word in ['travel', 'trip', 'beach', 'hike', 'canyon', 'prague', 'dubai']):
            return "Travel & Adventures"
        elif any(word in common_words for word in ['resume', 'job', 'career', 'manager', 'interview', 'work']):
            return "Career & Professional Development"
        elif any(word in common_words for word in ['recipe', 'food', 'restaurant', 'dinner', 'cooking', 'chicken', 'breakfast']):
            return "Food & Dining"
        elif any(word in common_words for word in ['skin', 'health', 'treatment', 'stain', 'care', 'massage', 'acne']):
            return "Health & Wellness"
        elif any(word in common_words for word in ['payment', 'order', 'refund', 'account', 'card', 'bank']):
            return "Financial & Administrative"
        elif len(common_words) >= 2:
            # Use top 2 words as label
            return f"{common_words[0].title()} & {common_words[1].title()}"
        elif len(common_words) == 1:
            return f"{common_words[0].title()} Topics"
        else:
            return "Mixed Topics"

    def safe_filename(self, text: str) -> str:
        """Convert text to a safe filename."""
        import re
        # Remove special characters and replace spaces with hyphens
        safe = re.sub(r'[^\w\s-]', '', text)
        safe = re.sub(r'[-\s]+', '-', safe)
        return safe.strip('-').lower()

    def write_mocs(self, output_dir: str = "reports/mocs", min_size: int = 5) -> None:
        import os

        nodes = self.neo4j.fetch_nodes()
        clusters = {}
        for n in nodes:
            clusters.setdefault(n.get("community"), []).append(n)

        # Generate labels for communities
        community_labels = {}
        for cid, members in clusters.items():
            if len(members) >= min_size:
                community_labels[cid] = self.generate_community_label(members)

        os.makedirs(output_dir, exist_ok=True)
        index_path = os.path.join(output_dir, "_index.md")
        with open(index_path, "w", encoding="utf-8") as idx:
            idx.write("# Maps of Content\n\n")
            # Sort by community size (descending)
            sorted_communities = sorted(
                [(cid, members) for cid, members in clusters.items() if len(members) >= min_size],
                key=lambda x: len(x[1]), reverse=True
            )
            
            for cid, members in sorted_communities:
                label = community_labels.get(cid, f"Community {cid}")
                # Create filename based on label for better organization
                safe_label = self.safe_filename(label)
                moc_filename = f"{safe_label}.md"
                idx.write(f"- [[{moc_filename}|{label} ({len(members)} conversations)]]\n")
                
                with open(os.path.join(output_dir, moc_filename), "w", encoding="utf-8") as moc:
                    moc.write(f"# {label}\n\n")
                    moc.write(f"*Community {cid} • {len(members)} conversations*\n\n")
                    
                    # Group conversations by PageRank score for better organization
                    high_pr = [n for n in members if n.get("pr", 0) > 1.0]
                    medium_pr = [n for n in members if 0.5 <= n.get("pr", 0) <= 1.0]
                    low_pr = [n for n in members if n.get("pr", 0) < 0.5]
                    
                    if high_pr:
                        moc.write("## Key Conversations\n")
                        for n in sorted(high_pr, key=lambda x: x.get("pr", 0), reverse=True):
                            moc.write(f"- {n['title']} ({n['id']}) *PR: {n.get('pr', 0):.2f}*\n")
                        moc.write("\n")
                    
                    if medium_pr or low_pr:
                        moc.write("## Related Conversations\n")
                        all_others = sorted(medium_pr + low_pr, key=lambda x: x.get("pr", 0), reverse=True)
                        for n in all_others:
                            moc.write(f"- {n['title']} ({n['id']})\n")
