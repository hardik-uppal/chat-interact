import os
import json
import argparse
from typing import List, Dict
from conversation_analyzer import ZettelkastenAnalyzer
from neo4j_manager import ZKNeo4jManager
from analytics_engine import ZettelkastenAnalytics


def load_input(path: str) -> List[Dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Input JSON must be a list")
    items = []
    for idx, item in enumerate(data):
        items.append({
            "id": item.get("id"),
            "title": item.get("title"),
            "created": item.get("created"),
            "text": item.get("text", ""),
        })
    return items


def main():
    parser = argparse.ArgumentParser(description="Build Zettelkasten from conversations")
    parser.add_argument("input", help="Path to conversations.json")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing conversation graph in Neo4j before building",
    )
    args = parser.parse_args()

    items = load_input(args.input)

    analyzer = ZettelkastenAnalyzer(
        sim_topk=int(os.getenv("SIM_TOPK", "5")),
        sim_min_score=float(os.getenv("SIM_MIN_SCORE", "0.3")),
    )
    nodes, edges = analyzer.process(items)

    neo = ZKNeo4jManager(
        uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        user=os.getenv("NEO4J_USER", "neo4j"),
        password=os.getenv("NEO4J_PASSWORD", "password123"),
    )
    if args.reset:
        neo.reset_database()

    neo.ensure_constraints()
    neo.upsert_conversations(nodes)
    neo.upsert_similarity_edges(edges)
    neo.run_gds()

    analytics = ZettelkastenAnalytics(neo)
    analytics.write_insights("reports1")
    analytics.write_mocs("reports1/mocs")

    neo.close()
    print("Zettelkasten build complete")


if __name__ == "__main__":
    main()
