import json
import re
from typing import Dict, List, Tuple, Any, Set
from dataclasses import dataclass
from datetime import datetime
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import sent_tokenize, word_tokenize

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab')
    
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')


@dataclass
class ConversationNode:
    """Represents a conversation with extracted content and metadata"""
    id: str
    title: str
    content: str
    create_time: float
    update_time: float
    topics: List[str]
    entities: List[str]
    embedding: np.ndarray = None
    word_count: int = 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content[:500] + '...' if len(self.content) > 500 else self.content,
            'create_time': self.create_time,
            'update_time': self.update_time,
            'topics': self.topics,
            'entities': self.entities,
            'word_count': self.word_count,
            'created_date': datetime.fromtimestamp(self.create_time).strftime('%Y-%m-%d %H:%M:%S')
        }


class ConversationAnalyzer:
    """Analyzes conversations to extract content, find similarities, and suggest links"""
    
    def __init__(self):
        print("Loading sentence transformer model...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')  # Lightweight model
        self.stop_words = set(stopwords.words('english'))
        self.conversations = []
        
    def load_conversations(self, file_path: str) -> List[ConversationNode]:
        """Load and parse conversations from JSON file"""
        print(f"Loading conversations from {file_path}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        conversations = []
        total_conversations = len(data)
        print(f"Found {total_conversations} total conversations")
        
        for i, conv in enumerate(data):  # Process all conversations
            if i % 50 == 0 or i == total_conversations - 1:  # Progress update every 50 conversations
                print(f"Processing conversation {i+1}/{total_conversations}...")
            node = self._parse_conversation(conv, str(i))
            if node.content.strip():  # Only include conversations with content
                conversations.append(node)
        
        print(f"Loaded {len(conversations)} conversations with content out of {total_conversations} total")
        self.conversations = conversations
        return conversations
    
    def _parse_conversation(self, conv_data: Dict, conv_id: str) -> ConversationNode:
        """Parse a single conversation and extract meaningful content"""
        title = conv_data.get('title', f'Conversation {conv_id}')
        create_time = conv_data.get('create_time', 0)
        update_time = conv_data.get('update_time', 0)
        
        # Extract text from the conversation mapping
        content_parts = []
        mapping = conv_data.get('mapping', {})
        
        for node_id, node_data in mapping.items():
            message = node_data.get('message')
            if message and message.get('content', {}).get('parts'):
                parts = message['content']['parts']
                author_role = message.get('author', {}).get('role', '')
                
                # Extract actual text content
                for part in parts:
                    if isinstance(part, str) and part.strip():
                        # Add role context for better understanding
                        role_prefix = f"[{author_role}]: " if author_role in ['user', 'assistant'] else ""
                        content_parts.append(f"{role_prefix}{part}")
        
        content = ' '.join(content_parts)
        
        # Extract topics and entities
        topics = self._extract_topics(content)
        entities = self._extract_entities(content)
        
        return ConversationNode(
            id=conv_id,
            title=title,
            content=content,
            create_time=create_time,
            update_time=update_time,
            topics=topics,
            entities=entities,
            word_count=len(content.split())
        )
    
    def _extract_topics(self, text: str) -> List[str]:
        """Extract key topics from text using simple keyword extraction"""
        # Clean and tokenize
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = word_tokenize(text)
        
        # Filter stopwords and short words
        words = [w for w in words if w not in self.stop_words and len(w) > 3]
        
        # Get most frequent words as topics
        from collections import Counter
        word_freq = Counter(words)
        topics = [word for word, count in word_freq.most_common(10) if count > 1]
        
        return topics[:5]  # Top 5 topics
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract entities (simple regex-based approach for POC)"""
        entities = []
        
        # Extract URLs
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, text)
        entities.extend(urls)
        
        # Extract emails
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        entities.extend(emails)
        
        # Extract capitalized words (potential proper nouns)
        proper_nouns = re.findall(r'\b[A-Z][a-z]{2,}\b', text)
        entities.extend(proper_nouns[:5])  # Limit to avoid noise
        
        return list(set(entities))  # Remove duplicates
    
    def compute_embeddings(self):
        """Compute embeddings for all conversations"""
        print("Computing embeddings...")
        
        for conv in self.conversations:
            # Combine title and content for embedding
            text_for_embedding = f"{conv.title}. {conv.content}"
            conv.embedding = self.model.encode(text_for_embedding)
        
        print("Embeddings computed successfully")
    
    def find_similar_conversations(self, conversation_id: str, top_k: int = 5) -> List[Tuple[ConversationNode, float]]:
        """Find conversations similar to the given conversation"""
        target_conv = None
        for conv in self.conversations:
            if conv.id == conversation_id:
                target_conv = conv
                break
        
        if not target_conv or target_conv.embedding is None:
            return []
        
        similarities = []
        for conv in self.conversations:
            if conv.id != conversation_id and conv.embedding is not None:
                similarity = cosine_similarity(
                    target_conv.embedding.reshape(1, -1),
                    conv.embedding.reshape(1, -1)
                )[0][0]
                similarities.append((conv, float(similarity)))
        
        # Sort by similarity score (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]
    
    def suggest_links(self, min_similarity: float = 0.3) -> List[Dict]:
        """Suggest potential links between conversations based on similarity"""
        suggestions = []
        
        for i, conv1 in enumerate(self.conversations):
            similar_convs = self.find_similar_conversations(conv1.id, top_k=3)
            
            for conv2, similarity in similar_convs:
                if similarity >= min_similarity:
                    # Find common topics/entities to justify the link
                    common_topics = set(conv1.topics) & set(conv2.topics)
                    common_entities = set(conv1.entities) & set(conv2.entities)
                    
                    suggestion = {
                        'from_id': conv1.id,
                        'to_id': conv2.id,
                        'from_title': conv1.title,
                        'to_title': conv2.title,
                        'similarity': similarity,
                        'common_topics': list(common_topics),
                        'common_entities': list(common_entities),
                        'reason': self._generate_link_reason(conv1, conv2, similarity, common_topics, common_entities)
                    }
                    suggestions.append(suggestion)
        
        # Remove duplicate pairs and sort by similarity
        unique_suggestions = []
        seen_pairs = set()
        
        for suggestion in suggestions:
            pair = tuple(sorted([suggestion['from_id'], suggestion['to_id']]))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                unique_suggestions.append(suggestion)
        
        unique_suggestions.sort(key=lambda x: x['similarity'], reverse=True)
        return unique_suggestions
    
    def _generate_link_reason(self, conv1: ConversationNode, conv2: ConversationNode, 
                            similarity: float, common_topics: Set, common_entities: Set) -> str:
        """Generate a human-readable reason for the suggested link"""
        reasons = []
        
        if common_topics:
            reasons.append(f"Share topics: {', '.join(list(common_topics)[:3])}")
        
        if common_entities:
            reasons.append(f"Share entities: {', '.join(list(common_entities)[:2])}")
        
        reasons.append(f"Content similarity: {similarity:.2%}")
        
        return "; ".join(reasons)
    
    def get_analytics(self) -> Dict:
        """Generate analytics about the conversation data"""
        if not self.conversations:
            return {}
        
        # Basic statistics
        total_convs = len(self.conversations)
        total_words = sum(conv.word_count for conv in self.conversations)
        avg_words = total_words / total_convs if total_convs > 0 else 0
        
        # Time analysis
        create_times = [conv.create_time for conv in self.conversations if conv.create_time > 0]
        if create_times:
            date_range = {
                'earliest': datetime.fromtimestamp(min(create_times)).strftime('%Y-%m-%d'),
                'latest': datetime.fromtimestamp(max(create_times)).strftime('%Y-%m-%d')
            }
        else:
            date_range = {'earliest': 'Unknown', 'latest': 'Unknown'}
        
        # Topic analysis
        all_topics = []
        for conv in self.conversations:
            all_topics.extend(conv.topics)
        
        from collections import Counter
        topic_freq = Counter(all_topics)
        top_topics = topic_freq.most_common(10)
        
        # Entity analysis
        all_entities = []
        for conv in self.conversations:
            all_entities.extend(conv.entities)
        
        entity_freq = Counter(all_entities)
        top_entities = entity_freq.most_common(10)
        
        return {
            'total_conversations': total_convs,
            'total_words': total_words,
            'average_words_per_conversation': round(avg_words, 1),
            'date_range': date_range,
            'top_topics': [{'topic': topic, 'frequency': freq} for topic, freq in top_topics],
            'top_entities': [{'entity': entity, 'frequency': freq} for entity, freq in top_entities],
            'conversations_with_content': len([c for c in self.conversations if c.word_count > 50])
        }


class ZettelkastenAnalyzer:
    """Lightweight analyzer used by the Zettelkasten pipeline.

    This helper focuses on a simplified processing flow:
    - normalise incoming conversation items
    - compute sentence embeddings
    - derive top-k similarity edges
    The heavier :class:`ConversationAnalyzer` above is retained for the web
    application, while this class keeps the build pipeline dependencies small
    and deterministic.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2",
                 sim_topk: int = 5, sim_min_score: float = 0.3):
        self.model = SentenceTransformer(model_name)
        self.sim_topk = sim_topk
        self.sim_min_score = sim_min_score

    @staticmethod
    def _normalise_item(item: Dict[str, Any], idx: int) -> Dict[str, Any]:
        """Apply the input contract normalisation rules."""
        import hashlib
        item_id = item.get("id")
        if not item_id:
            stable = (item.get("text", "") + str(idx)).encode("utf-8")
            item_id = hashlib.sha256(stable).hexdigest()[:12]
        title = item.get("title") or f"Conversation {idx}"
        created = item.get("created")
        if not created:
            created = datetime.utcnow().replace(microsecond=0).isoformat()
        text = item.get("text", "")
        return {"id": str(item_id), "title": title, "created": created, "text": text}

    def process(self, items: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Process items returning nodes and similarity edges.

        Parameters
        ----------
        items: list
            Raw conversation dictionaries.

        Returns
        -------
        nodes: list of dicts
            Normalised nodes with embeddings removed (they are not serialisable)
        sim_edges: list of dicts
            ``{"source": id1, "target": id2, "score": float}``
        """

        if not items:
            return [], []

        nodes = [self._normalise_item(it, idx) for idx, it in enumerate(items)]
        texts = [f"{n['title']}. {n['text']}" for n in nodes]
        embeddings = self.model.encode(texts)

        # compute cosine similarity matrix
        sim_matrix = cosine_similarity(embeddings)
        edges: List[Dict[str, Any]] = []
        for i, node in enumerate(nodes):
            sims = [
                (j, float(sim_matrix[i][j]))
                for j in range(len(nodes)) if j != i
            ]
            sims.sort(key=lambda x: x[1], reverse=True)
            added = 0
            for j, score in sims:
                if added >= self.sim_topk or score < self.sim_min_score:
                    break
                score = max(0.0, min(1.0, score))  # clamp
                edges.append({
                    "source": node["id"],
                    "target": nodes[j]["id"],
                    "score": round(score, 4)
                })
                added += 1

        return nodes, edges
