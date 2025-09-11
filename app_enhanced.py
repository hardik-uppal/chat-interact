from flask import Flask, render_template, jsonify, request
from conversation_analyzer import ConversationAnalyzer
from enhanced_neo4j_manager import EnhancedNeo4jManager
from minimal_edge_manager import MinimalEdgeManager
from intelligent_suggestion_engine import IntelligentSuggestionEngine
from auto_approval_service import AutoApprovalService
from analytics_engine import AnalyticsEngine
from user_preferences import get_preferences_manager
import json
import os
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Global objects
analyzer = ConversationAnalyzer()
neo4j_manager = EnhancedNeo4jManager()
edge_manager = None
conversations_loaded = False
intelligent_engine = None
auto_approval_service = None
analytics_engine = None
preferences_manager = None

def initialize_data():
    """Initialize the system with conversation data and enhanced features"""
    global conversations_loaded, edge_manager
    
    if conversations_loaded:
        return True
    
    try:
        logger.info("Initializing conversation analysis system...")
        
        # Load and analyze conversations
        conversations = analyzer.load_conversations('conversations.json')
        analyzer.compute_embeddings()
        
        # Connect to Neo4j (optional - will work without it)
        neo4j_connected = neo4j_manager.connect()
        
        if neo4j_connected:
            logger.info("Connected to Neo4j, setting up enhanced features...")
            
            # Initialize edge manager and intelligent services
            edge_manager = MinimalEdgeManager(neo4j_manager)
            global intelligent_engine, auto_approval_service, analytics_engine, preferences_manager
            intelligent_engine = IntelligentSuggestionEngine(
                analyzer=analyzer,
                neo4j_manager=neo4j_manager
            )
            auto_approval_service = AutoApprovalService(neo4j_manager)
            # Ensure timestamps exist and index present even on existing DBs
            try:
                neo4j_manager.create_standardized_timestamp_index()
            except Exception as e:
                logger.warning(f"Could not standardize timestamps: {e}")
            try:
                neo4j_manager.create_performance_indexes()
                neo4j_manager.create_near_indexes()
            except Exception as e:
                logger.warning(f"Could not create indexes: {e}")

            # Init analytics and preferences
            analytics_engine = AnalyticsEngine(neo4j_manager)
            preferences_manager = get_preferences_manager(neo4j_manager, user_id='default')
            
            # Check if we need to run initial setup
            conversation_count = neo4j_manager.get_conversation_count()
            
            if conversation_count == 0:
                logger.info("Setting up database for first time...")
                # Clear and populate Neo4j
                neo4j_manager.clear_database()
                neo4j_manager.create_conversation_nodes(conversations)
                neo4j_manager.create_topic_nodes_and_relationships(conversations)
                neo4j_manager.create_entity_nodes_and_relationships(conversations)
                
                # Create similarity relationships
                suggestions = analyzer.suggest_links()
                neo4j_manager.create_similarity_relationships(suggestions)
                
                # Create enhanced edges
                edge_manager.initialize_minimal_edges()
                
                logger.info("Database setup completed")
            else:
                logger.info(f"Database already contains {conversation_count} conversations")
        else:
            logger.warning("Neo4j not connected, running in limited mode")
        
        conversations_loaded = True
        logger.info("System initialization completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error initializing data: {e}")
        return False

@app.route('/')
def index():
    """Main dashboard - now uses enhanced template"""
    if not initialize_data():
        return "Error: Could not load conversation data", 500
    
    return render_template('index_new.html')

@app.route('/legacy')
def legacy_index():
    """Legacy dashboard for comparison"""
    if not initialize_data():
        return "Error: Could not load conversation data", 500
    
    return render_template('index.html')

# API v1 endpoints (existing)
@app.route('/api/conversations')
def get_conversations():
    """Get all conversations"""
    if not conversations_loaded:
        initialize_data()
    
    return jsonify([conv.to_dict() for conv in analyzer.conversations])

@app.route('/api/conversation/<conversation_id>')
def get_conversation(conversation_id):
    """Get specific conversation details"""
    for conv in analyzer.conversations:
        if conv.id == conversation_id:
            return jsonify(conv.to_dict())
    return jsonify({'error': 'Conversation not found'}), 404

@app.route('/api/conversation/<conversation_id>/messages')
def get_conversation_messages(conversation_id):
    """Get full conversation with all messages"""
    try:
        with open('conversations.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Find the conversation by index
        conv_index = int(conversation_id)
        if 0 <= conv_index < len(data):
            conv_data = data[conv_index]
            
            # Extract messages from mapping
            messages = []
            mapping = conv_data.get('mapping', {})
            
            def extract_messages_recursive(node_id, visited=None):
                if visited is None:
                    visited = set()
                if node_id in visited or node_id not in mapping:
                    return []
                
                visited.add(node_id)
                node = mapping[node_id]
                messages_list = []
                
                message = node.get('message')
                if message and message.get('content'):
                    content = message['content']
                    if content.get('content_type') == 'text' and content.get('parts'):
                        text_content = '\n'.join(content['parts'])
                        if text_content.strip():
                            messages_list.append({
                                'role': message.get('author', {}).get('role', 'unknown'),
                                'content': text_content,
                                'create_time': message.get('create_time')
                            })
                
                # Process children
                children = node.get('children', [])
                for child_id in children:
                    messages_list.extend(extract_messages_recursive(child_id, visited))
                
                return messages_list
            
            # Start from root nodes
            for node_id, node in mapping.items():
                if node.get('parent') is None:
                    messages.extend(extract_messages_recursive(node_id))
            
            # Sort by create_time
            messages.sort(key=lambda x: x.get('create_time', 0))
            
            return jsonify({
                'conversation_id': conversation_id,
                'messages': messages,
                'total_messages': len(messages)
            })
        else:
            return jsonify({'error': 'Conversation not found'}), 404
            
    except Exception as e:
        logger.error(f"Error loading conversation messages: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/similar/<conversation_id>')
def get_similar_conversations(conversation_id):
    """Get similar conversations"""
    if not conversations_loaded:
        initialize_data()
    
    try:
        similar_pairs = analyzer.find_similar_conversations(conversation_id, top_k=10)
        # Transform to UI-friendly shape
        payload = []
        for conv, score in similar_pairs:
            try:
                payload.append({
                    'conversation': conv.to_dict(),
                    'similarity': float(score)
                })
            except Exception:
                # Fallback minimal payload
                payload.append({
                    'conversation': {
                        'id': conv.id,
                        'title': conv.title,
                        'created_date': ''
                    },
                    'similarity': float(score)
                })
        return jsonify(payload)
    except Exception as e:
        logger.error(f"Error finding similar conversations: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/suggestions')
def get_suggestions():
    """Get link suggestions"""
    if not conversations_loaded:
        initialize_data()
    
    # Get suggestions from Neo4j if available
    if neo4j_manager.driver:
        try:
            query = """
            MATCH (c1:Conversation)-[r:SIMILAR_TO]->(c2:Conversation)
            WHERE r.status = 'suggested'
            RETURN c1.id as from_id, c1.title as from_title,
                   c2.id as to_id, c2.title as to_title,
                   r.similarity as similarity, r.reason as reason,
                   r.common_topics as common_topics
            ORDER BY r.similarity DESC
            LIMIT 50
            """
            
            results = neo4j_manager.execute_query(query)
            suggestions = []
            
            for result in results:
                suggestions.append({
                    'from_id': result['from_id'],
                    'from_title': result['from_title'],
                    'to_id': result['to_id'],
                    'to_title': result['to_title'],
                    'similarity': result['similarity'],
                    'reason': result['reason'],
                    'common_topics': result.get('common_topics', [])
                })
            
            return jsonify(suggestions)
            
        except Exception as e:
            logger.error(f"Error getting suggestions from Neo4j: {e}")
    
    # Fallback to analyzer suggestions
    suggestions = analyzer.suggest_links()
    return jsonify(suggestions)

@app.route('/api/v2/suggestions/intelligent')
def get_intelligent_suggestions():
    global intelligent_engine, auto_approval_service
    """Enhanced suggestions with multiple algorithms and filtering"""
    if not conversations_loaded:
        initialize_data()

    # Query parameters
    algorithm = request.args.get('algorithm', 'hybrid')
    threshold = request.args.get('threshold', default=0.3, type=float)
    time_window = request.args.get('time_window', default=7, type=int)
    limit = request.args.get('limit', default=50, type=int)
    offset = request.args.get('offset', default=0, type=int)
    auto_approve = request.args.get('auto_approve', 'false').lower() == 'true'

    try:
        if intelligent_engine is None:
            # Fallback: initialize in case not ready
            neo_ready = neo4j_manager.driver is not None
            logger.warning('Intelligent engine not ready; reinitializing...')
            if neo_ready:
                # minimal init; reuse analyzer and manager
                intelligent_engine = IntelligentSuggestionEngine(
                    analyzer=analyzer,
                    neo4j_manager=neo4j_manager
                )

        suggestions = intelligent_engine.generate_suggestions(
            algorithm=algorithm,
            threshold=threshold,
            time_window=time_window,
            limit=limit,
            offset=offset,
            persist=True
        )

        if auto_approve:
            if auto_approval_service is None:
                auto_approval_service = AutoApprovalService(neo4j_manager)
            approved = auto_approval_service.process_auto_approvals(suggestions, threshold=threshold)
            return jsonify({
                'suggestions': suggestions,
                'auto_approved': len(approved),
                'auto_approved_ids': approved
            })

        return jsonify(suggestions)

    except Exception as e:
        logger.error(f"Error generating intelligent suggestions: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """Submit feedback on suggestions"""
    data = request.get_json()
    
    if not data or 'from_id' not in data or 'to_id' not in data or 'feedback' not in data:
        return jsonify({'error': 'Missing required fields'}), 400
    
    from_id = data['from_id']
    to_id = data['to_id']
    feedback = data['feedback']
    
    if feedback not in ['accept', 'reject']:
        return jsonify({'error': 'Invalid feedback value'}), 400
    
    try:
        # Update in Neo4j if available
        if neo4j_manager.driver:
            status = 'accepted' if feedback == 'accept' else 'rejected'
            success = neo4j_manager.update_similarity_status(from_id, to_id, status)
            
            if success:
                return jsonify({'success': True, 'message': f'Feedback recorded: {feedback}'})
            else:
                return jsonify({'error': 'Failed to update feedback in database'}), 500
        else:
            # Fallback for non-Neo4j mode
            return jsonify({'success': True, 'message': f'Feedback recorded: {feedback} (limited mode)'})
            
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics')
def get_analytics():
    """Get system analytics"""
    if not conversations_loaded:
        initialize_data()
    
    try:
        # Basic analytics from analyzer
        analytics = {
            'total_conversations': len(analyzer.conversations),
            'total_words': sum(conv.word_count for conv in analyzer.conversations),
            'average_words_per_conversation': int(sum(conv.word_count for conv in analyzer.conversations) / len(analyzer.conversations)) if analyzer.conversations else 0,
            'conversations_with_content': len([conv for conv in analyzer.conversations if conv.word_count > 50])
        }
        
        # Enhanced analytics from Neo4j if available
        if neo4j_manager.driver:
            enhanced_analytics = neo4j_manager.get_analytics_data()
            analytics['graph_statistics'] = enhanced_analytics
            
            # Get top topics
            top_topics = neo4j_manager.get_top_topics(10)
            analytics['top_topics'] = top_topics
            
            # Date range
            date_range = neo4j_manager.get_date_range()
            analytics['date_range'] = date_range
        
        return jsonify(analytics)
        
    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search')
def search_conversations():
    """Search conversations"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify([])
    
    if not conversations_loaded:
        initialize_data()
    
    # Simple text search in conversations
    results = []
    query_lower = query.lower()
    
    for conv in analyzer.conversations:
        if (query_lower in conv.title.lower() or 
            query_lower in conv.content.lower() or 
            any(query_lower in topic.lower() for topic in conv.topics)):
            results.append(conv.to_dict())
    
    # Limit results
    return jsonify(results[:20])

# API v2 endpoints (enhanced)
@app.route('/api/v2/edges/stats')
def get_edge_statistics():
    """Get edge statistics"""
    if not edge_manager:
        return jsonify({'error': 'Edge manager not available'}), 503
    
    try:
        stats = edge_manager.get_edge_statistics()
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error getting edge statistics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v2/edges/auto-approve', methods=['POST'])
def auto_approve_suggestions():
    """Auto-approve high confidence suggestions"""
    if not edge_manager:
        return jsonify({'error': 'Edge manager not available'}), 503
    
    data = request.get_json()
    threshold = data.get('threshold', 0.85) if data else 0.85
    
    try:
        count = edge_manager.auto_approve_suggestions(threshold)
        return jsonify({'approved_count': count, 'threshold': threshold})
    except Exception as e:
        logger.error(f"Error auto-approving suggestions: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v2/suggestions/auto-approve', methods=['POST'])
def auto_approve_suggestions_v2():
    global auto_approval_service
    """Auto-approve suggestions (v2 route aligned with design)"""
    if not conversations_loaded:
        initialize_data()

    data = request.get_json(silent=True) or {}
    threshold = data.get('threshold', 0.85)
    provided_suggestions = data.get('suggestions')  # optional list of suggestion dicts

    try:
        if auto_approval_service is None:
            auto_approval_service = AutoApprovalService(neo4j_manager)
        approved = auto_approval_service.process_auto_approvals(
            suggestions=provided_suggestions,
            threshold=threshold
        )
        return jsonify({
            'approved_count': len(approved),
            'approved': approved,
            'threshold': threshold
        })
    except Exception as e:
        logger.error(f"Error in v2 auto-approve: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v2/edges/candidates')
def get_auto_approval_candidates():
    """Get candidates for auto-approval"""
    if not edge_manager:
        return jsonify({'error': 'Edge manager not available'}), 503
    
    threshold = request.args.get('threshold', 0.85, type=float)
    
    try:
        candidates = edge_manager.get_auto_approval_candidates(threshold)
        return jsonify(candidates)
    except Exception as e:
        logger.error(f"Error getting auto-approval candidates: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/v2/system/status')
def get_system_status():
    """Get system status"""
    status = {
        'conversations_loaded': conversations_loaded,
        'neo4j_connected': neo4j_manager.driver is not None,
        'edge_manager_available': edge_manager is not None,
        'timestamp': datetime.now().isoformat()
    }
    
    if neo4j_manager.driver:
        try:
            status['conversation_count'] = neo4j_manager.get_conversation_count()
            status['total_edges'] = neo4j_manager.get_edge_count()
        except Exception as e:
            status['neo4j_error'] = str(e)
    
    return jsonify(status)

@app.route('/api/v2/system/refresh', methods=['POST'])
def refresh_system():
    """Refresh system data"""
    global conversations_loaded
    
    try:
        conversations_loaded = False
        success = initialize_data()
        
        return jsonify({
            'success': success,
            'message': 'System refreshed successfully' if success else 'System refresh failed',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error refreshing system: {e}")
        return jsonify({'error': str(e)}), 500

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0.0'
    })

if __name__ == '__main__':
    # Initialize data on startup
    initialize_data()
    
    # Run the app
    port = int(os.environ.get('PORT', '5001'))
    host = os.environ.get('HOST', '0.0.0.0')
    logger.info(f"Starting server on {host}:{port} (set PORT env to override)")
    app.run(debug=True, host=host, port=port)
@app.route('/api/v2/conversations')
def get_conversations_v2():
    """Paginated and filterable conversation list (v2)"""
    if not conversations_loaded:
        initialize_data()
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 50, type=int)
    q = request.args.get('q', '', type=str).strip().lower()
    start = max(0, (page - 1) * page_size)
    end = start + page_size
    items = analyzer.conversations
    if q:
        items = [c for c in items if (q in c.title.lower() or q in c.content.lower() or any(q in t.lower() for t in c.topics))]
    total = len(items)
    page_items = [c.to_dict() for c in items[start:end]]
    return jsonify({'page': page, 'page_size': page_size, 'total': total, 'items': page_items})

@app.route('/api/v2/edges/types')
def get_edge_types():
    """Return available edge types and metadata"""
    data = {
        'NEXT': {
            'description': 'Chronological sequence of conversations',
            'properties': ['gap_minutes', 'day_bucket', 'source', 'version'],
            'direction': 'directed'
        },
        'NEAR': {
            'description': 'Time-proximity relationships within windows',
            'properties': ['window', 'gap_minutes', 'source', 'version'],
            'direction': 'undirected'
        },
        'SIMILAR_TO': {
            'description': 'Content similarity relationships with scores',
            'properties': ['similarity', 'score', 'status', 'reason', 'algorithm'],
            'direction': 'directed'
        },
        'MENTIONS': {
            'description': 'Conversation mentions keywords/topics',
            'properties': ['weight', 'source', 'version'],
            'direction': 'directed'
        },
        'MENTIONS_ENTITY': {
            'description': 'Conversation mentions entities with types',
            'properties': ['weight', 'confidence', 'source', 'version'],
            'direction': 'directed'
        },
        'REPHRASE_OF': {
            'description': 'Indicates near-duplicate / rephrase relationship',
            'properties': ['similarity_score', 'word_count_diff', 'time_gap_hours', 'confidence', 'source', 'version'],
            'direction': 'directed'
        }
    }
    return jsonify(data)

@app.route('/api/v2/analytics/realtime')
def get_realtime_analytics():
    if not analytics_engine:
        return jsonify({'error': 'analytics engine not available'}), 503
    return jsonify(analytics_engine.get_real_time_metrics())

@app.route('/api/v2/preferences', methods=['GET', 'POST'])
def preferences_api():
    if not preferences_manager:
        return jsonify({'error': 'preferences not available'}), 503
    if request.method == 'GET':
        return jsonify(preferences_manager.get_all_preferences())
    else:
        data = request.get_json(silent=True) or {}
        ok = preferences_manager.update_preferences(data)
        return jsonify({'success': ok, 'preferences': preferences_manager.get_all_preferences()})
