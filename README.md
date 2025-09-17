# 🔗 Conversation Analysis POC with Neo4j

This POC demonstrates how to analyze conversation data to find similarities between notes/conversations, suggest links, and gather user feedback to improve the graph database. It provides analytics and insights into your conversation data.

## 🚀 Features

- **Conversation Analysis**: Extract meaningful content, topics, and entities from conversations
- **Similarity Detection**: Use sentence embeddings to find similar conversations
- **Link Suggestions**: Automatically suggest connections between related conversations
- **User Feedback**: Accept/reject link suggestions to improve the system
- **Neo4j Integration**: Store and query conversation graphs in Neo4j
- **Analytics Dashboard**: Visual insights into your conversation data
- **Search**: Find conversations by content, topics, or entities

## 🧠 Zettelkasten Pipeline

The repository now includes a command line pipeline that builds a Zettelkasten
graph from a simple ``conversations.json`` file. It computes similarities,
loads the data into Neo4j, runs Graph Data Science algorithms and writes a
handful of reports and Maps of Content.

```bash
python zk_build.py conversations.json
```

Reports are written to the ``reports`` directory and include:

* ``reports/insights.md`` – hubs, bridges, cluster sizes and orphan notes
* ``reports/suggested_links.csv`` – suggested ``SIMILAR_TO`` edges
* ``reports/mocs/_index.md`` and ``reports/mocs/MOC-<community>.md`` – Map of
  Content files for large clusters

Environment variables:

* ``NEO4J_URI`` – Bolt URI (defaults to ``bolt://localhost:7687``)
* ``NEO4J_USER`` / ``NEO4J_PASSWORD`` – credentials
* ``SIM_TOPK`` / ``SIM_MIN_SCORE`` – similarity edge parameters

## 🛠️ Setup

### Prerequisites

1. **Python 3.8+**
2. **Neo4j Database** (optional - the system works without it but with limited functionality)

### Installation

1. **Clone/Navigate to your project directory**
```bash
cd /Users/hardik/Projects/chat-interact
```

2. **Install required packages** (already done in your environment):
```bash
pip install neo4j sentence-transformers scikit-learn pandas numpy flask nltk
```

3. **Set up Neo4j** (Optional but recommended):
   - Install Neo4j Desktop or use Neo4j Cloud
   - Create a new database
   - Default connection: `bolt://localhost:7687`
   - Default credentials: `neo4j/password`
   - Update credentials in `neo4j_manager.py` if different

## 🎯 Usage

### Option 1: Web Interface (Recommended)

1. **Start the web application**:
```bash
python app.py
```

2. **Open your browser** and go to: `http://localhost:5001`

3. **Explore the interface**:
   - **Conversations Tab**: Browse all conversations and find similar ones
   - **Link Suggestions Tab**: Review and provide feedback on suggested links
   - **Analytics Tab**: View insights and statistics about your data
   - **Search Tab**: Search conversations by keywords

### Option 2: Standalone Script

If you want to run without the web interface:

```bash
python standalone_poc.py
```

This provides an interactive command-line interface to explore the data.

## 📊 What the POC Does

### 1. Data Processing
- Loads conversations from `conversations.json`
- Extracts meaningful text content from the complex JSON structure
- Identifies topics using keyword frequency analysis
- Extracts entities (URLs, emails, proper nouns)
- Computes sentence embeddings for similarity analysis

### 2. Similarity Analysis
- Uses sentence transformers to create vector embeddings
- Calculates cosine similarity between conversations
- Suggests links based on similarity thresholds
- Considers shared topics and entities

### 3. Graph Database (Neo4j)
- Creates conversation nodes with metadata
- Links conversations to topics and entities
- Stores similarity relationships
- Tracks user feedback on suggestions

### 4. Analytics
- Conversation statistics (count, word count, date ranges)
- Topic frequency analysis
- Entity analysis
- Graph connectivity metrics

## 🔧 Configuration

### Neo4j Connection
Edit `neo4j_manager.py` to change connection settings:

```python
neo4j_manager = Neo4jManager(
    uri="bolt://localhost:7687",
    user="neo4j", 
    password="your_password"
)
```

### Similarity Threshold
Adjust similarity threshold in `conversation_analyzer.py`:

```python
suggestions = analyzer.suggest_links(min_similarity=0.3)  # 30% similarity
```

### Processing Limits
For large datasets, you can limit processing in `conversation_analyzer.py`:

```python
for i, conv in enumerate(data[:50]):  # Process first 50 conversations
```

## 📈 Sample Output

### Analytics Example
```
Total Conversations: 20
Total Words: 45,231
Average Words per Conversation: 2,261.6
Date Range: 2023-08-12 to 2024-09-09
Conversations with Substantial Content: 18

Top Topics:
- learning: 8 conversations
- python: 6 conversations  
- data: 5 conversations
- model: 4 conversations
- analysis: 4 conversations
```

### Link Suggestion Example
```
Link: "Machine Learning Best Practices" ↔️ "Python Data Analysis"
Similarity: 67.5%
Reason: Share topics: python, data, analysis; Content similarity: 67%
Common Topics: python, data
```

## 🎨 Web Interface Features

- **Responsive Design**: Works on desktop and mobile
- **Interactive Tabs**: Easy navigation between features
- **Real-time Feedback**: Immediate response to user actions
- **Visual Analytics**: Charts and statistics
- **Search Functionality**: Quick conversation lookup

## 🔍 Use Cases

1. **Knowledge Management**: Find related conversations and notes
2. **Content Organization**: Automatically group similar discussions
3. **Research Assistance**: Discover connections between topics
4. **Quality Control**: User feedback improves suggestion accuracy
5. **Analytics**: Understand conversation patterns and trends

## 🐛 Troubleshooting

### Common Issues

1. **Neo4j Connection Failed**:
   - Ensure Neo4j is running
   - Check connection credentials
   - The app will still work without Neo4j

2. **Memory Issues with Large Datasets**:
   - Reduce the number of conversations processed
   - Use a more powerful machine
   - Process in batches

3. **Slow Embedding Computation**:
   - The sentence transformer model downloads on first run
   - Subsequent runs are faster
   - Consider using GPU acceleration

### Logs
The application prints helpful status messages:
- Loading progress
- Connection status  
- Processing updates
- Error messages

## 🚀 Next Steps

To extend this POC:

1. **Add more sophisticated NLP**: Use spaCy for better entity extraction
2. **Implement clustering**: Group similar conversations automatically  
3. **Add temporal analysis**: Consider time-based relationships
4. **Enhance UI**: Add graph visualization with D3.js
5. **Scale up**: Use vector databases like Pinecone for large datasets
6. **Add ML feedback**: Use user feedback to retrain similarity models

## 📝 Files Structure

```
chat-interact/
├── conversations.json          # Your conversation data
├── conversation_analyzer.py    # Core analysis logic
├── neo4j_manager.py           # Neo4j database operations
├── app.py                     # Flask web application
├── standalone_poc.py          # Command-line interface
├── templates/
│   └── index.html            # Web interface
└── README.md                 # This file
```

## 🤝 Contributing

This is a POC, but improvements are welcome:
- Better similarity algorithms
- Enhanced UI/UX
- Performance optimizations
- Additional analytics features
