from flask import Flask, render_template, jsonify, request
from conversation_analyzer import ConversationAnalyzer
from neo4j_manager import Neo4jManager
import json
import os

app = Flask(__name__)

# Global objects
analyzer = ConversationAnalyzer()
neo4j_manager = Neo4jManager()
conversations_loaded = False

def initialize_data():
    """Initialize the system with conversation data"""
    global conversations_loaded
    
    if conversations_loaded:
        return True
    
    try:
        # Load and analyze conversations
        conversations = analyzer.load_conversations('conversations.json')
        analyzer.compute_embeddings()
        
        # Connect to Neo4j (optional - will work without it)
        neo4j_connected = neo4j_manager.connect()
        
        if neo4j_connected:
            # Clear and populate Neo4j
            neo4j_manager.clear_database()
            neo4j_manager.create_conversation_nodes(conversations)
            neo4j_manager.create_topic_nodes_and_relationships(conversations)
            neo4j_manager.create_entity_nodes_and_relationships(conversations)
            
            # Create similarity relationships
            suggestions = analyzer.suggest_links()
            neo4j_manager.create_similarity_relationships(suggestions)
        
        conversations_loaded = True
        return True
        
    except Exception as e:
        print(f"Error initializing data: {e}")
        return False

@app.route('/')
def index():
    """Main dashboard"""
    if not initialize_data():
        return "Error: Could not load conversation data", 500
    
    return render_template('index.html')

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
    # Find the conversation in the original data
    try:
        with open('conversations.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Find the conversation by index (since conversation_id is the index)
        conv_index = int(conversation_id)
        if 0 <= conv_index < len(data):
            conv_data = data[conv_index]
            
            # Extract messages from mapping
            messages = []
            mapping = conv_data.get('mapping', {})
            
            # Build conversation tree to get proper order
            def extract_messages_recursive(node_id, visited=None):
                if visited is None:
                    visited = set()
                if node_id in visited or node_id not in mapping:
                    return []
                
                visited.add(node_id)
                node = mapping[node_id]
                messages_list = []
                
                # Add current message if it exists and has content
                message = node.get('message')
                if message and message.get('content', {}).get('parts'):
                    parts = message['content']['parts']
                    author = message.get('author', {})
                    role = author.get('role', 'unknown')
                    
                    # Skip system messages that are hidden
                    metadata = message.get('metadata', {})
                    if not metadata.get('is_visually_hidden_from_conversation', False):
                        for part in parts:
                            if isinstance(part, str) and part.strip():
                                messages_list.append({
                                    'id': message.get('id', node_id),
                                    'role': role,
                                    'content': part,
                                    'create_time': message.get('create_time'),
                                    'update_time': message.get('update_time')
                                })
                
                # Process children in order
                children = node.get('children', [])
                for child_id in children:
                    messages_list.extend(extract_messages_recursive(child_id, visited))
                
                return messages_list
            
            # Find root nodes (nodes with no parent or parent is None)
            root_nodes = [node_id for node_id, node_data in mapping.items() 
                         if not node_data.get('parent')]
            
            all_messages = []
            for root_id in root_nodes:
                all_messages.extend(extract_messages_recursive(root_id))
            
            return jsonify({
                'id': conversation_id,
                'title': conv_data.get('title', f'Conversation {conversation_id}'),
                'create_time': conv_data.get('create_time', 0),
                'update_time': conv_data.get('update_time', 0),
                'messages': all_messages
            })
        else:
            return jsonify({'error': 'Conversation not found'}), 404
            
    except Exception as e:
        return jsonify({'error': f'Error loading conversation: {str(e)}'}), 500

@app.route('/api/similar/<conversation_id>')
def get_similar_conversations(conversation_id):
    """Get similar conversations"""
    similar = analyzer.find_similar_conversations(conversation_id, top_k=5)
    result = []
    
    for conv, similarity in similar:
        result.append({
            'conversation': conv.to_dict(),
            'similarity': float(similarity)
        })
    
    return jsonify(result)

@app.route('/api/suggestions')
def get_link_suggestions():
    """Get link suggestions, excluding those with existing feedback"""
    suggestions = analyzer.suggest_links()
    
    # Filter out suggestions that already have feedback in Neo4j
    if neo4j_manager.driver:
        try:
            with neo4j_manager.driver.session() as session:
                # Get all relationships that have feedback
                result = session.run("""
                    MATCH ()-[s:SIMILAR_TO]->()
                    WHERE s.status IS NOT NULL
                    RETURN s.from_id as from_id, s.to_id as to_id
                """)
                
                processed_pairs = set()
                for record in result:
                    # Add both directions since relationships can be bidirectional
                    processed_pairs.add((record['from_id'], record['to_id']))
                    processed_pairs.add((record['to_id'], record['from_id']))
                
                # Filter suggestions
                filtered_suggestions = []
                for suggestion in suggestions:
                    pair = (suggestion['from_id'], suggestion['to_id'])
                    reverse_pair = (suggestion['to_id'], suggestion['from_id'])
                    
                    if pair not in processed_pairs and reverse_pair not in processed_pairs:
                        filtered_suggestions.append(suggestion)
                
                return jsonify(filtered_suggestions[:20])  # Limit to top 20
        except Exception as e:
            print(f"Error filtering suggestions: {e}")
    
    return jsonify(suggestions[:20])  # Fallback to unfiltered suggestions

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """Submit user feedback on link suggestions"""
    data = request.json
    from_id = data.get('from_id')
    to_id = data.get('to_id')
    feedback = data.get('feedback')  # 'accept' or 'reject'
    
    if not all([from_id, to_id, feedback]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        # Update Neo4j if connected
        if neo4j_manager.driver:
            neo4j_manager.update_relationship_feedback(from_id, to_id, feedback)
        
        return jsonify({'success': True, 'message': f'Feedback recorded: {feedback}'})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics')
def get_analytics():
    """Get analytics about the conversation data"""
    if not conversations_loaded:
        initialize_data()
    
    # Get analyzer analytics
    analytics = analyzer.get_analytics()
    
    # Add Neo4j analytics if available
    if neo4j_manager.driver:
        try:
            graph_stats = neo4j_manager.get_graph_statistics()
            top_items = neo4j_manager.get_top_topics_and_entities()
            feedback_analytics = neo4j_manager.get_detailed_feedback_analytics()
            
            analytics.update({
                'graph_statistics': graph_stats,
                'top_connected_topics': top_items['top_topics'],
                'top_connected_entities': top_items['top_entities'],
                'detailed_feedback': feedback_analytics
            })
        except Exception as e:
            print(f"Could not get Neo4j analytics: {e}")
    
    return jsonify(analytics)

@app.route('/api/graph/<conversation_id>')
def get_conversation_graph(conversation_id):
    """Get graph data for a specific conversation"""
    if not neo4j_manager.driver:
        return jsonify({'error': 'Neo4j not connected'}), 503
    
    try:
        neighbors = neo4j_manager.get_conversation_neighbors(conversation_id)
        return jsonify(neighbors)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search')
def search_conversations():
    """Search conversations by query"""
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify([])
    
    results = []
    for conv in analyzer.conversations:
        if (query in conv.title.lower() or 
            query in conv.content.lower() or 
            any(query in topic.lower() for topic in conv.topics)):
            results.append(conv.to_dict())
    
    return jsonify(results[:10])  # Limit results

@app.route('/api/feedback-analytics')
def get_feedback_analytics():
    """Get detailed feedback analytics"""
    if not neo4j_manager.driver:
        return jsonify({'error': 'Neo4j not connected'}), 503
    
    try:
        feedback_data = neo4j_manager.get_detailed_feedback_analytics()
        return jsonify(feedback_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Starting Conversation Analysis POC...")
    print("Make sure Neo4j is running on bolt://localhost:7687")
    print("Default credentials: neo4j/password123")
    print("\nIf Neo4j is not available, the app will still work with limited functionality")
    
    # Create templates directory if it doesn't exist
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    app.run(debug=True, port=5001)
