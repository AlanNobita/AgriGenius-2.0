import re
import logging
from typing import List, Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('query_processor')

# Conversation context store
conversation_contexts = {}

class QueryProcessor:
    """
    Process and transform user queries for retrieval
    
    This class handles:
    1. Query preprocessing and normalization
    2. Keyword extraction for better retrieval
    3. Conversation context management
    """
    
    def __init__(self):
        self.common_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 
            'for', 'with', 'by', 'about', 'like', 'is', 'are', 'was', 'were',
            'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'can', 'could', 'will', 'would', 'should', 'may', 'might', 'must'
        }
    
    def preprocess_query(self, query: str) -> str:
        """Clean and normalize the query text"""
        # Remove extra whitespace
        processed = re.sub(r'\s+', ' ', query).strip()
        
        # Remove special characters but keep question marks
        processed = re.sub(r'[^\w\s\?]', '', processed)
        
        return processed
    
    def extract_keywords(self, query: str) -> List[str]:
        """Extract important keywords from the query"""
        # Split and filter common words
        words = query.lower().split()
        keywords = [word for word in words if word not in self.common_words and len(word) > 2]
        return keywords
    
    def get_conversation_context(self, conversation_id: str) -> List[Dict[str, str]]:
        """Retrieve conversation history for context"""
        return conversation_contexts.get(conversation_id, [])
    
    def update_conversation_context(self, conversation_id: str, 
                                   user_query: str, ai_response: str) -> None:
        """Update the conversation context with new messages"""
        if conversation_id not in conversation_contexts:
            conversation_contexts[conversation_id] = []
            
        # Add new messages to context
        conversation_contexts[conversation_id].append({
            "role": "user",
            "content": user_query
        })
        conversation_contexts[conversation_id].append({
            "role": "assistant",
            "content": ai_response
        })
        
        # Keep only the last 10 messages (5 exchanges)
        if len(conversation_contexts[conversation_id]) > 10:
            conversation_contexts[conversation_id] = conversation_contexts[conversation_id][-10:]
    
    def process_query(self, query: str, conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Process a query with optional conversation history
        
        Args:
            query: The user's question
            conversation_history: Optional list of previous messages
            
        Returns:
            Processed query string
        """
        # Basic preprocessing
        processed_query = self.preprocess_query(query)
        
        # Extract keywords
        keywords = self.extract_keywords(processed_query)
        logger.debug(f"Extracted keywords: {keywords}")
        
        # For now, just return the preprocessed query
        # In a more advanced implementation, this could:
        # - Incorporate conversation context for better understanding
        # - Expand the query with relevant terms
        # - Rewrite the query for better retrieval
        return processed_query
    
    def clear_conversation_context(self, conversation_id: str) -> None:
        """Clear the conversation context for a specific conversation"""
        if conversation_id in conversation_contexts:
            del conversation_contexts[conversation_id]