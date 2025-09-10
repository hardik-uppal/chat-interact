#!/usr/bin/env python3
"""
Query feedback data from Neo4j
"""

from neo4j_manager import Neo4jManager

def main():
    print("🔍 Querying User Feedback Data from Neo4j")
    print("=" * 50)
    
    # Connect to Neo4j
    neo4j = Neo4jManager()
    
    if not neo4j.connect():
        print("❌ Could not connect to Neo4j")
        return
    
    try:
        # Get basic stats
        stats = neo4j.get_graph_statistics()
        print("📊 Basic Statistics:")
        print(f"  Conversations: {stats['conversation_count']}")
        print(f"  Similarity relationships: {stats['similarity_relationships']}")
        print(f"  Topics: {stats['topic_count']}")
        print(f"  Entities: {stats['entity_count']}")
        
        if stats['feedback_stats']:
            print(f"\n💬 User Feedback:")
            for status, count in stats['feedback_stats'].items():
                print(f"  {status.capitalize()}: {count}")
        
        # Get detailed feedback analytics
        print("\n📈 Detailed Feedback Analytics:")
        feedback_data = neo4j.get_detailed_feedback_analytics()
        
        if feedback_data['most_feedback_conversations']:
            print("\n🏆 Most Reviewed Conversations:")
            for conv in feedback_data['most_feedback_conversations'][:5]:
                print(f"  - {conv['title']}: {conv['feedback_count']} reviews")
        
        if feedback_data['similarity_ranges']:
            print("\n📊 Feedback by Similarity Range:")
            for item in feedback_data['similarity_ranges']:
                print(f"  {item['similarity_range']}: {item['status']} ({item['count']} times)")
        
        if feedback_data['feedback_timeline']:
            print(f"\n⏰ Recent Feedback (last {len(feedback_data['feedback_timeline'])}):")
            for item in feedback_data['feedback_timeline'][:10]:
                print(f"  {item['status']}: {item['similarity']:.1%} similarity at {item['timestamp'][:19]}")
        
        # Query for some interesting patterns
        print("\n🔍 Advanced Queries:")
        
        with neo4j.driver.session() as session:
            # High similarity accepted links
            high_sim_accepted = session.run("""
                MATCH ()-[s:SIMILAR_TO]->()
                WHERE s.status = 'accepted' AND s.similarity > 0.7
                RETURN count(*) as count
            """).single()['count']
            
            # Low similarity rejected links
            low_sim_rejected = session.run("""
                MATCH ()-[s:SIMILAR_TO]->()
                WHERE s.status = 'rejected' AND s.similarity < 0.3
                RETURN count(*) as count
            """).single()['count']
            
            print(f"  High similarity (>70%) accepted: {high_sim_accepted}")
            print(f"  Low similarity (<30%) rejected: {low_sim_rejected}")
            
            # Get conversation pairs with most shared topics
            shared_topics = session.run("""
                MATCH (c1:Conversation)-[:DISCUSSES]->(t:Topic)<-[:DISCUSSES]-(c2:Conversation)
                WHERE id(c1) < id(c2)
                WITH c1, c2, count(t) as shared_topics
                WHERE shared_topics > 2
                RETURN c1.title as conv1, c2.title as conv2, shared_topics
                ORDER BY shared_topics DESC
                LIMIT 5
            """)
            
            print(f"\n🔗 Conversation Pairs with Most Shared Topics:")
            for record in shared_topics:
                print(f"  {record['conv1']} ↔️ {record['conv2']}: {record['shared_topics']} shared topics")
    
    except Exception as e:
        print(f"❌ Error querying data: {e}")
    
    finally:
        neo4j.close()

if __name__ == "__main__":
    main()
