import os
import json
import time
import logging
import subprocess
from typing import List, Tuple, Dict, Any, Optional
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler('rag.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('rag_integration')

# Import our enhanced RAG components
from static.rag_chatbot.src.chatbot.query_processor import QueryProcessor
from static.rag_chatbot.src.chatbot.generator import get_generator

# Constants
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")
SYSTEM_PROMPT = os.environ.get("RAG_SYSTEM_PROMPT", 
    "You are an agricultural assistant that provides accurate information based on supplied documents. "
    "Focus on helping farmers with practical advice and solutions.")
CONFIDENCE_THRESHOLD = float(os.environ.get("RAG_CONFIDENCE_THRESHOLD", "0.6"))
MAX_CONTEXT_CHUNKS = int(os.environ.get("RAG_MAX_CONTEXT_CHUNKS", "5"))
RESPONSE_TIMEOUT = int(os.environ.get("RAG_RESPONSE_TIMEOUT", "2"))

# Performance metrics
metrics = {
    "total_queries": 0,
    "successful_retrievals": 0,
    "failed_retrievals": 0,
    "avg_retrieval_time": 0,
    "avg_generation_time": 0,
    "total_retrieval_time": 0,
    "total_generation_time": 0,
    "retrieval_stats": {},
    "generation_stats": {}
}

# Initialize components
query_processor = QueryProcessor()


def get_retriever():
    """Import and return the retriever from the chatbot package"""
    try:
        from static.rag_chatbot.src.chatbot import get_retriever
        return get_retriever()
    except ImportError as e:
        logger.error(f"Failed to import retriever: {e}")
        raise


def generate_answer(query: str, conversation_id: str = None, 
                   conversation_history: Optional[List[Dict[str, str]]] = None,
                   top_k: int = MAX_CONTEXT_CHUNKS) -> Tuple[str, List[dict], Dict[str, Any]]:
    """
    Generate an answer using RAG with performance tracking
    
    Args:
        query: The user's question
        conversation_id: Optional ID to track conversation context
        conversation_history: Optional list of previous conversation messages
        top_k: Number of context chunks to retrieve
        
    Returns:
        Tuple of (answer_text, context_documents, performance_metrics)
    """
    start_time = time.time()
    metrics["total_queries"] += 1
    performance = {
        "retrieval_time_ms": 0,
        "generation_time_ms": 0,
        "total_time_ms": 0,
        "retrieved_chunks": 0,
        "confidence_score": 0.0,
        "timestamp": datetime.now().isoformat()
    }
    
    # Process the query using our enhanced query processor
    processed_query = query_processor.process_query(query, conversation_history)
    
    # Get conversation context if ID is provided and no history was passed
    if conversation_id and not conversation_history:
        conversation_history = query_processor.get_conversation_context(conversation_id)
    
    try:
        # Get the retriever
        retriever = get_retriever()
        
        # Retrieve relevant documents with our enhanced retriever
        retrieval_start = time.time()
        contexts = retriever.hybrid_search(
            processed_query, 
            k=top_k,
            threshold=CONFIDENCE_THRESHOLD
        )
        retrieval_time = time.time() - retrieval_start
        
        # Update performance metrics
        performance["retrieval_time_ms"] = int(retrieval_time * 1000)
        performance["retrieved_chunks"] = len(contexts)
        performance["confidence_score"] = max([c.get("score", 0) for c in contexts]) if contexts else 0
        
        metrics["successful_retrievals"] += 1
        metrics["total_retrieval_time"] += retrieval_time
        metrics["avg_retrieval_time"] = metrics["total_retrieval_time"] / metrics["successful_retrievals"]
        metrics["retrieval_stats"] = retriever.get_stats() if hasattr(retriever, 'get_stats') else {}
        
        # Generate answer with context using our enhanced generator
        generation_start = time.time()
        generator = get_generator()
        answer, gen_metrics = generator.generate(
            query=processed_query,
            contexts=contexts,
            conversation_history=conversation_history
        )
        
        generation_time = time.time() - generation_start
        performance["generation_time_ms"] = int(generation_time * 1000)
        
        metrics["total_generation_time"] += generation_time
        metrics["avg_generation_time"] = metrics["total_generation_time"] / metrics["total_queries"]
        metrics["generation_stats"] = generator.get_stats()
        
        # Update conversation context with the new exchange
        if conversation_id:
            query_processor.update_conversation_context(conversation_id, query, answer)
            
    except Exception as e:
        logger.error(f"RAG processing error: {str(e)}")
        metrics["failed_retrievals"] += 1
        contexts = []
        answer = f"I apologize, but I encountered an error while processing your question: {str(e)}"
    
    # Calculate total processing time
    total_time = time.time() - start_time
    performance["total_time_ms"] = int(total_time * 1000)
    
    # Check if we're exceeding the timeout
    if total_time > RESPONSE_TIMEOUT:
        logger.warning(f"Response generation exceeded timeout: {total_time:.2f}s > {RESPONSE_TIMEOUT}s")
    
    # Log the performance metrics
    logger.info(f"Query processed in {performance['total_time_ms']}ms - "
                f"Retrieval: {performance['retrieval_time_ms']}ms, "
                f"Generation: {performance['generation_time_ms']}ms, "
                f"Chunks: {performance['retrieved_chunks']}, "
                f"Confidence: {performance['confidence_score']:.2f}")
    
    return answer, contexts, performance


def get_metrics() -> Dict[str, Any]:
    """Return current performance metrics"""
    return {
        "total_queries": metrics["total_queries"],
        "successful_retrievals": metrics["successful_retrievals"],
        "failed_retrievals": metrics["failed_retrievals"],
        "avg_retrieval_time_ms": int(metrics["avg_retrieval_time"] * 1000) if metrics["avg_retrieval_time"] else 0,
        "avg_generation_time_ms": int(metrics["avg_generation_time"] * 1000) if metrics["avg_generation_time"] else 0,
        "success_rate": metrics["successful_retrievals"] / metrics["total_queries"] if metrics["total_queries"] > 0 else 0,
        "retrieval": metrics["retrieval_stats"],
        "generation": metrics["generation_stats"],
        "response_time_ms": int((metrics["avg_retrieval_time"] + metrics["avg_generation_time"]) * 1000) if metrics["total_queries"] > 0 else 0
    }


def reset_metrics() -> None:
    """Reset all performance metrics"""
    global metrics
    metrics = {
        "total_queries": 0,
        "successful_retrievals": 0,
        "failed_retrievals": 0,
        "avg_retrieval_time": 0,
        "avg_generation_time": 0,
        "total_retrieval_time": 0,
        "total_generation_time": 0,
        "retrieval_stats": {},
        "generation_stats": {}
    }
    
    # Also reset component metrics
    try:
        retriever = get_retriever()
        generator = get_generator()
        
        if hasattr(retriever, 'reset_stats'):
            retriever.reset_stats()
        
        if hasattr(generator, 'reset_stats'):
            generator.reset_stats()
    except Exception as e:
        logger.error(f"Error resetting component metrics: {str(e)}")


def evaluate_quality(query: str, answer: str, contexts: List[dict]) -> Dict[str, Any]:
    """
    Evaluate the quality of a RAG response
    
    Args:
        query: The original user query
        answer: The generated answer
        contexts: The retrieved contexts used for generation
        
    Returns:
        Dictionary with quality metrics
    """
    # Basic quality metrics
    quality = {
        "has_citation": "[Source" in answer,
        "context_count": len(contexts),
        "answer_length": len(answer),
        "query_length": len(query)
    }
    
    # Calculate citation coverage - what percentage of contexts were cited
    if quality["has_citation"]:
        # Extract source IDs from the answer using regex
        import re
        cited_sources = set(re.findall(r'\[Source\s+(\w+)\]', answer))
        available_sources = set(str(c.get("id", "")) for c in contexts)
        
        quality["citation_count"] = len(cited_sources)
        quality["citation_coverage"] = len(cited_sources) / len(contexts) if contexts else 0
        quality["citation_accuracy"] = len(cited_sources.intersection(available_sources)) / len(cited_sources) if cited_sources else 0
    else:
        quality["citation_count"] = 0
        quality["citation_coverage"] = 0
        quality["citation_accuracy"] = 0
    
    return quality