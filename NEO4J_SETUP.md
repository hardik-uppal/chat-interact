# Neo4j Setup with Docker

## Quick Start with Docker

If you want to use Neo4j with this POC, here's the easiest way to set it up:

### 1. Start Neo4j with Docker

```bash
docker run \
    --name neo4j-conversation-poc \
    -p7474:7474 -p7687:7687 \
    -d \
    -v neo4j_data:/data \
    -v neo4j_logs:/logs \
    -v neo4j_import:/var/lib/neo4j/import \
    -v neo4j_plugins:/plugins \
    --env NEO4J_AUTH=neo4j/password \
    neo4j:latest
```

### 2. Access Neo4j Browser

Open http://localhost:7474 in your browser and login with:
- Username: `neo4j`
- Password: `password`

### 3. Restart the Flask App

After Neo4j is running, restart the Flask application:

```bash
python app.py
```

The app will automatically connect to Neo4j and populate it with your conversation data.

### 4. Explore the Graph

In the Neo4j browser, try these Cypher queries:

**See all conversations:**
```cypher
MATCH (c:Conversation) RETURN c LIMIT 25
```

**Find similar conversations:**
```cypher
MATCH (c1:Conversation)-[s:SIMILAR_TO]->(c2:Conversation)
WHERE s.similarity > 0.5
RETURN c1.title, c2.title, s.similarity, s.reason
ORDER BY s.similarity DESC
```

**Find conversations about specific topics:**
```cypher
MATCH (c:Conversation)-[:DISCUSSES]->(t:Topic {name: "python"})
RETURN c.title, c.created_date
```

**See the most connected topics:**
```cypher
MATCH (t:Topic)<-[:DISCUSSES]-(c:Conversation)
RETURN t.name, count(c) as conversations
ORDER BY conversations DESC
LIMIT 10
```

### 5. Stop Neo4j

When done:
```bash
docker stop neo4j-conversation-poc
docker rm neo4j-conversation-poc
```

## Alternative: Neo4j Desktop

1. Download Neo4j Desktop from https://neo4j.com/download/
2. Create a new database
3. Set password to `password` (or update the credentials in `neo4j_manager.py`)
4. Start the database
5. Run the Flask app
