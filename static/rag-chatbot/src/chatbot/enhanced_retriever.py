import os
import json
import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer

from .embeddings import Embeddings

# Constants for file paths
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..")
DATA_DIR = os.path.join(BASE_DIR, "data")
PDFS_DIR = os.path.join(DATA_DIR, "pdfs")
INDICES_DIR = os.path.join(DATA_DIR, "indices")
DOC_STORE = os.path.join(INDICES_DIR, "documents.json")
METADATA_STORE = os.path.join(INDICES_DIR, "metadata.json")

# Create directories if they don't exist
os.makedirs(PDFS_DIR, exist_ok=True)
os.makedirs(INDICES_DIR, exist_ok=True)


class EnhancedRetriever:
    """
    Enhanced retriever with improved semantic search and metadata filtering.
    
    Features:
    - Hybrid search combining TF-IDF and semantic embeddings
    - Metadata filtering for more targeted retrieval
    - Confidence scoring for retrieved documents
    - Caching for improved performance
    """

    def __init__(self):
        self.documents: List[dict] = []
        self.tfidf = None
        self.tfidf_matrix = None
        self.embeddings = None
        self.embedder = Embeddings()
        self.metadata = {}
        self.cache = {}
        self._load()

    def _load(self):
        """Load documents and metadata from storage"""
        if os.path.exists(DOC_STORE):
            try:
                with open(DOC_STORE, "r", encoding="utf-8") as f:
                    self.documents = json.load(f)
            except Exception as e:
                print(f"Error loading documents: {e}")
                self.documents = []
        else:
            self.documents = []
            
        # Load metadata if available
        if os.path.exists(METADATA_STORE):
            try:
                with open(METADATA_STORE, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
            except Exception:
                self.metadata = {}

        if self.documents:
            texts = [d["text"] for d in self.documents]
            self.embeddings = self.embedder.embed(texts)
            self._rebuild_tfidf(texts)
        else:
            self.embeddings = np.zeros((0, 0))

    def _save(self):
        """Save documents and metadata to storage"""
        with open(DOC_STORE, "w", encoding="utf-8") as f:
            json.dump(self.documents, f, ensure_ascii=False, indent=2)
            
        with open(METADATA_STORE, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

    def _rebuild_tfidf(self, texts: List[str]):
        """Rebuild the TF-IDF vectorizer and matrix"""
        self.tfidf = TfidfVectorizer().fit(texts)
        self.tfidf_matrix = self.tfidf.transform(texts)

    def add_documents(self, docs: List[dict]):
        """
        Add new documents to the retriever
        
        Each document should be a dict with:
        - id: unique identifier
        - text: document content
        - meta: optional metadata dict
        """
        # Add metadata to separate store
        for doc in docs:
            if "meta" in doc and isinstance(doc["meta"], dict):
                self.metadata[doc["id"]] = doc["meta"]
        
        self.documents.extend(docs)
        texts = [d["text"] for d in self.documents]
        self.embeddings = self.embedder.embed(texts)
        self._rebuild_tfidf(texts)
        self._save()
        
        # Clear cache after adding new documents
        self.cache = {}

    def remove_document(self, doc_id: str) -> bool:
        """Remove a document by ID"""
        initial_count = len(self.documents)
        self.documents = [d for d in self.documents if d["id"] != doc_id]
        
        if len(self.documents) < initial_count:
            # Document was found and removed
            if doc_id in self.metadata:
                del self.metadata[doc_id]
                
            # Rebuild indices
            if self.documents:
                texts = [d["text"] for d in self.documents]
                self.embeddings = self.embedder.embed(texts)
                self._rebuild_tfidf(texts)
            else:
                self.embeddings = np.zeros((0, 0))
                self.tfidf = None
                self.tfidf_matrix = None
                
            self._save()
            self.cache = {}  # Clear cache
            return True
        return False

    def semantic_scores(self, query: str, top_k: int = 5, filter_meta: Optional[Dict[str, Any]] = None):
        """
        Get semantic similarity scores for documents
        
        Args:
            query: The search query
            top_k: Number of results to return
            filter_meta: Optional metadata filter dict
        """
        if self.embeddings is None or self.embeddings.size == 0:
            return []
            
        # Apply metadata filtering if specified
        doc_indices = self._filter_by_metadata(filter_meta) if filter_meta else None
        
        # Get query embedding
        q_emb = self.embedder.embed([query])[0]
        qn = q_emb / (np.linalg.norm(q_emb) + 1e-12)
        
        # Get document embeddings
        en = self.embeddings / (np.linalg.norm(self.embeddings, axis=1, keepdims=True) + 1e-12)
        
        # Calculate similarities
        sims = (en @ qn).astype(float)
        
        # Apply filtering if needed
        if doc_indices is not None:
            mask = np.zeros(len(self.documents), dtype=bool)
            mask[doc_indices] = True
            sims = sims * mask  # Zero out non-matching documents
        
        # Get top results
        idx = np.argsort(-sims)[:top_k]
        results = []
        for i in idx:
            if sims[i] > 0:  # Only include positive scores
                results.append({
                    "doc": self.documents[i], 
                    "score": float(sims[i]),
                    "meta": self.metadata.get(self.documents[i]["id"], {})
                })
        return results

    def lexical_scores(self, query: str, top_k: int = 5, filter_meta: Optional[Dict[str, Any]] = None):
        """
        Get lexical (TF-IDF) similarity scores for documents
        
        Args:
            query: The search query
            top_k: Number of results to return
            filter_meta: Optional metadata filter dict
        """
        if self.tfidf is None:
            return []
            
        # Apply metadata filtering if specified
        doc_indices = self._filter_by_metadata(filter_meta) if filter_meta else None
            
        # Get query vector
        q_vec = self.tfidf.transform([query])
        
        # Calculate similarities
        sims = (self.tfidf_matrix @ q_vec.T).toarray().squeeze()
        
        # Apply filtering if needed
        if doc_indices is not None:
            mask = np.zeros(len(self.documents), dtype=bool)
            mask[doc_indices] = True
            sims = sims * mask  # Zero out non-matching documents
        
        # Get top results
        idx = np.argsort(-sims)[:top_k]
        results = []
        for i in idx:
            if sims[i] > 0:  # Only include positive scores
                results.append({
                    "doc": self.documents[i], 
                    "score": float(sims[i]),
                    "meta": self.metadata.get(self.documents[i]["id"], {})
                })
        return results

    def hybrid_search(self, query: str, top_k: int = 5, alpha: float = 0.6, 
                     filter_meta: Optional[Dict[str, Any]] = None):
        """
        Perform hybrid search combining semantic and lexical scores
        
        Args:
            query: The search query
            top_k: Number of results to return
            alpha: Weight for semantic search (0-1)
            filter_meta: Optional metadata filter dict
        """
        # Check cache first
        cache_key = f"{query}:{top_k}:{alpha}:{json.dumps(filter_meta) if filter_meta else ''}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Get semantic and lexical scores
        sem = self.semantic_scores(query, top_k=top_k * 2, filter_meta=filter_meta)
        lex = self.lexical_scores(query, top_k=top_k * 2, filter_meta=filter_meta)
        
        # Combine scores
        scores = {}
        for r in sem:
            docid = r["doc"]["id"]
            scores[docid] = {"doc": r["doc"], "sem": r["score"], "lex": 0.0, "meta": r.get("meta", {})}
        
        for r in lex:
            docid = r["doc"]["id"]
            if docid not in scores:
                scores[docid] = {"doc": r["doc"], "sem": 0.0, "lex": r["score"], "meta": r.get("meta", {})}
            else:
                scores[docid]["lex"] = r["score"]
        
        # Calculate combined scores
        combined = []
        for v in scores.values():
            combined_score = alpha * v["sem"] + (1 - alpha) * v["lex"]
            combined.append({
                "doc": v["doc"], 
                "score": combined_score,
                "semantic_score": v["sem"],
                "lexical_score": v["lex"],
                "meta": v["meta"]
            })
        
        # Sort by combined score
        combined_sorted = sorted(combined, key=lambda x: -x["score"])
        result = combined_sorted[:top_k]
        
        # Cache the result
        self.cache[cache_key] = result
        
        return result

    def _filter_by_metadata(self, filter_meta: Dict[str, Any]) -> List[int]:
        """
        Filter documents by metadata and return matching indices
        
        Args:
            filter_meta: Dict of metadata key-value pairs to match
            
        Returns:
            List of document indices that match the filter
        """
        matching_indices = []
        
        for i, doc in enumerate(self.documents):
            doc_id = doc["id"]
            if doc_id in self.metadata:
                doc_meta = self.metadata[doc_id]
                
                # Check if all filter criteria match
                matches = True
                for key, value in filter_meta.items():
                    if key not in doc_meta or doc_meta[key] != value:
                        matches = False
                        break
                
                if matches:
                    matching_indices.append(i)
                    
        return matching_indices

    def clear_cache(self):
        """Clear the search cache"""
        self.cache = {}


# Module-level singleton retriever
_enhanced_retriever = None

def get_enhanced_retriever():
    """Get or create the singleton retriever instance"""
    global _enhanced_retriever
    if _enhanced_retriever is None:
        _enhanced_retriever = EnhancedRetriever()
    return _enhanced_retriever