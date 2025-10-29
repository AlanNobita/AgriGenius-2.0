import os
import json
import time
import logging
import subprocess
from typing import List, Dict, Any, Tuple, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('rag_generator')

# Constants
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")
SYSTEM_PROMPT = os.environ.get("RAG_SYSTEM_PROMPT", 
    "You are an agricultural assistant that provides accurate information based on supplied documents. "
    "Focus on helping farmers with practical advice and solutions.")
GENERATION_TIMEOUT = int(os.environ.get("RAG_GENERATION_TIMEOUT", "10"))


class Generator:
    """
    Text generation component that incorporates retrieved information
    
    This class handles:
    1. Prompt construction with retrieved context
    2. LLM integration for text generation
    3. Response formatting and citation handling
    """
    
    def __init__(self, model: str = OLLAMA_MODEL, system_prompt: str = SYSTEM_PROMPT):
        self.model = model
        self.system_prompt = system_prompt
        self.generation_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_time": 0,
            "avg_time": 0
        }
    
    def build_prompt(self, query: str, contexts: List[dict], 
                    conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Build a prompt that includes retrieved contexts and conversation history
        
        Args:
            query: User's question
            contexts: List of retrieved document chunks
            conversation_history: Optional list of previous messages
            
        Returns:
            Formatted prompt string
        """
        # Format the context documents with source citations
        ctx_text = "\n\n---\n\n".join([f"Source ({c['id']}):\n{c['text']}" for c in contexts])
        
        # Build the base prompt with system instructions and context
        prompt = f"{self.system_prompt}\n\n"
        prompt += "Use the following extracted document snippets to answer the user query. "
        prompt += "Be concise and cite source ids in brackets [Source ID]. "
        prompt += "If the documents don't contain relevant information, say so honestly.\n\n"
        prompt += f"Context:\n{ctx_text}\n\n"
        
        # Add conversation history if available
        if conversation_history and len(conversation_history) > 0:
            prompt += "Previous conversation:\n"
            for msg in conversation_history:
                prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
            prompt += "\n"
        
        # Add the current query
        prompt += f"User question: {query}\n\nAnswer:"
        
        return prompt
    
    def generate_with_ollama(self, prompt: str) -> Tuple[str, bool]:
        """
        Generate text using Ollama
        
        Args:
            prompt: The formatted prompt
            
        Returns:
            Tuple of (generated_text, success_flag)
        """
        start_time = time.time()
        self.generation_stats["total_calls"] += 1
        
        try:
            # Call Ollama for text generation
            proc = subprocess.run(
                ["ollama", "generate", self.model, "--stdin", "--json"],
                input=prompt.encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=GENERATION_TIMEOUT
            )
            
            if proc.returncode != 0:
                error_msg = proc.stderr.decode("utf-8", errors="ignore")
                logger.error(f"Ollama generation failed: {error_msg}")
                self.generation_stats["failed_calls"] += 1
                return f"I apologize, but I encountered an error while generating your response: {error_msg}", False
                
            out = proc.stdout.decode("utf-8", errors="ignore")
            
            try:
                j = json.loads(out)
                if isinstance(j, dict) and "text" in j:
                    answer = j["text"]
                else:
                    answer = out.strip()
            except Exception:
                answer = out.strip()
                
            self.generation_stats["successful_calls"] += 1
            
        except subprocess.TimeoutExpired:
            logger.warning("Ollama generation timed out")
            self.generation_stats["failed_calls"] += 1
            return "I'm sorry, but the response generation timed out. Please try a more specific question.", False
            
        except Exception as e:
            logger.error(f"Error during generation: {str(e)}")
            self.generation_stats["failed_calls"] += 1
            return f"I apologize, but I encountered an error while generating your response: {str(e)}", False
        
        # Update timing statistics
        generation_time = time.time() - start_time
        self.generation_stats["total_time"] += generation_time
        self.generation_stats["avg_time"] = (
            self.generation_stats["total_time"] / self.generation_stats["successful_calls"]
            if self.generation_stats["successful_calls"] > 0 else 0
        )
        
        return answer, True
    
    def format_response(self, response: str, contexts: List[dict]) -> str:
        """
        Format the generated response with proper citations
        
        Args:
            response: Raw generated response
            contexts: List of retrieved document chunks
            
        Returns:
            Formatted response with citations
        """
        # For now, just return the response as is
        # In a more advanced implementation, this could:
        # - Ensure citations are properly formatted
        # - Add missing citations
        # - Format the response for better readability
        return response
    
    def generate(self, query: str, contexts: List[dict], 
                conversation_history: Optional[List[Dict[str, str]]] = None) -> Tuple[str, Dict[str, Any]]:
        """
        Generate a response based on the query and retrieved contexts
        
        Args:
            query: User's question
            contexts: List of retrieved document chunks
            conversation_history: Optional list of previous messages
            
        Returns:
            Tuple of (generated_response, performance_metrics)
        """
        start_time = time.time()
        
        # Build the prompt
        prompt = self.build_prompt(query, contexts, conversation_history)
        
        # Generate the response
        raw_response, success = self.generate_with_ollama(prompt)
        
        # Format the response
        formatted_response = self.format_response(raw_response, contexts) if success else raw_response
        
        # Calculate performance metrics
        total_time = time.time() - start_time
        performance = {
            "generation_time_ms": int(total_time * 1000),
            "success": success,
            "model": self.model,
            "context_chunks": len(contexts),
            "prompt_length": len(prompt)
        }
        
        return formatted_response, performance
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current generation statistics"""
        return {
            "total_calls": self.generation_stats["total_calls"],
            "successful_calls": self.generation_stats["successful_calls"],
            "failed_calls": self.generation_stats["failed_calls"],
            "avg_time_ms": int(self.generation_stats["avg_time"] * 1000) if self.generation_stats["avg_time"] else 0,
            "success_rate": (
                self.generation_stats["successful_calls"] / self.generation_stats["total_calls"]
                if self.generation_stats["total_calls"] > 0 else 0
            )
        }


# Module-level singleton generator
_generator = None

def get_generator():
    """Get or create the singleton generator instance"""
    global _generator
    if _generator is None:
        _generator = Generator()
    return _generator