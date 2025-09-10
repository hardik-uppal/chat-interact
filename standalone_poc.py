#!/usr/bin/env python3
"""
Conversation Analysis POC - Standalone Version
This version works without Neo4j for initial testing
"""

from conversation_analyzer import ConversationAnalyzer
import json
from datetime import datetime

def main():
    print("🔗 Conversation Analysis POC - Standalone Version")
    print("="*50)
    
    # Initialize analyzer
    print("Initializing conversation analyzer...")
    analyzer = ConversationAnalyzer()
    
    # Load conversations
    try:
        conversations = analyzer.load_conversations('conversations.json')
        print(f"✅ Loaded {len(conversations)} conversations")
    except Exception as e:
        print(f"❌ Error loading conversations: {e}")
        return
    
    # Compute embeddings
    print("\nComputing embeddings for similarity analysis...")
    try:
        analyzer.compute_embeddings()
        print("✅ Embeddings computed successfully")
    except Exception as e:
        print(f"❌ Error computing embeddings: {e}")
        return
    
    # Generate analytics
    print("\n📊 Analytics")
    print("-" * 20)
    analytics = analyzer.get_analytics()
    
    print(f"Total Conversations: {analytics['total_conversations']}")
    print(f"Total Words: {analytics['total_words']:,}")
    print(f"Average Words per Conversation: {analytics['average_words_per_conversation']}")
    print(f"Date Range: {analytics['date_range']['earliest']} to {analytics['date_range']['latest']}")
    print(f"Conversations with Substantial Content: {analytics['conversations_with_content']}")
    
    print(f"\nTop Topics:")
    for topic in analytics['top_topics'][:5]:
        print(f"  - {topic['topic']}: {topic['frequency']} conversations")
    
    # Find similar conversations
    print("\n🔗 Link Suggestions")
    print("-" * 20)
    suggestions = analyzer.suggest_links(min_similarity=0.2)
    
    print(f"Generated {len(suggestions)} link suggestions")
    
    # Show top suggestions
    print("\nTop 5 Suggested Links:")
    for i, suggestion in enumerate(suggestions[:5], 1):
        print(f"\n{i}. {suggestion['from_title']} ↔️ {suggestion['to_title']}")
        print(f"   Similarity: {suggestion['similarity']:.2%}")
        print(f"   Reason: {suggestion['reason']}")
        if suggestion['common_topics']:
            print(f"   Common Topics: {', '.join(suggestion['common_topics'])}")
    
    # Interactive exploration
    print("\n" + "="*50)
    print("Interactive Exploration")
    print("="*50)
    
    while True:
        print("\nOptions:")
        print("1. Show similar conversations for a specific conversation")
        print("2. Search conversations")
        print("3. Show all conversations")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            explore_similar_conversations(analyzer)
        elif choice == '2':
            search_conversations(analyzer)
        elif choice == '3':
            show_all_conversations(analyzer)
        elif choice == '4':
            break
        else:
            print("Invalid choice. Please try again.")

def explore_similar_conversations(analyzer):
    """Explore similar conversations interactively"""
    print(f"\nAvailable Conversations (showing first 20 out of {len(analyzer.conversations)}):")
    display_count = min(20, len(analyzer.conversations))
    for i, conv in enumerate(analyzer.conversations[:display_count], 1):
        print(f"{i}. {conv.title} (ID: {conv.id})")
    
    try:
        choice = int(input(f"\nEnter conversation number (1-{display_count}): "))
        if 1 <= choice <= display_count:
            conv = analyzer.conversations[choice-1]
            similar = analyzer.find_similar_conversations(conv.id, top_k=3)
            
            print(f"\n🔗 Conversations similar to: {conv.title}")
            print("-" * 40)
            
            for similar_conv, similarity in similar:
                print(f"📄 {similar_conv.title}")
                print(f"   Similarity: {similarity:.2%}")
                print(f"   Topics: {', '.join(similar_conv.topics[:3])}")
                print()
        else:
            print("Invalid conversation number.")
    except ValueError:
        print("Please enter a valid number.")

def search_conversations(analyzer):
    """Search conversations by query"""
    query = input("\nEnter search query: ").strip().lower()
    if not query:
        return
    
    results = []
    for conv in analyzer.conversations:
        if (query in conv.title.lower() or 
            query in conv.content.lower() or 
            any(query in topic.lower() for topic in conv.topics)):
            results.append(conv)
    
    print(f"\n🔍 Found {len(results)} conversations matching '{query}':")
    print("-" * 40)
    
    for conv in results[:5]:  # Show top 5 results
        print(f"📄 {conv.title}")
        print(f"   Topics: {', '.join(conv.topics[:3])}")
        print(f"   Words: {conv.word_count}")
        print()

def show_all_conversations(analyzer):
    """Show all conversations with basic info"""
    print(f"\n📚 All {len(analyzer.conversations)} Conversations:")
    print("-" * 40)
    
    for i, conv in enumerate(analyzer.conversations, 1):
        created_date = datetime.fromtimestamp(conv.create_time).strftime('%Y-%m-%d') if conv.create_time > 0 else 'Unknown'
        print(f"{i:2d}. {conv.title}")
        print(f"     Created: {created_date} | Words: {conv.word_count}")
        if conv.topics:
            print(f"     Topics: {', '.join(conv.topics[:3])}")
        print()

if __name__ == "__main__":
    main()
