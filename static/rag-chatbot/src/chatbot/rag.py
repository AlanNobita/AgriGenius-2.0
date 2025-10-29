import os
import json
import subprocess
from typing import List, Tuple

from .hybrid_retriever import get_retriever

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")
SYSTEM_PROMPT = os.environ.get("RAG_SYSTEM_PROMPT", "You are an assistant that uses supplied documents to answer.")


def build_prompt(query: str, contexts: List[dict]) -> str:
    ctx_text = "\n\n---\n\n".join([f"Source ({c['id']}):\n{c['text']}" for c in contexts])
    prompt = f"{SYSTEM_PROMPT}\n\nUse the following extracted document snippets to answer the user query. Be concise, cite source ids in brackets.\n\nContext:\n{ctx_text}\n\nUser question: {query}\n\nAnswer:"
    return prompt


def generate_answer(query: str, top_k: int = 4) -> Tuple[str, List[dict]]:
    retriever = get_retriever()
    results = retriever.hybrid_search(query, top_k=top_k)
    contexts = [r["doc"] for r in results]
    prompt = build_prompt(query, contexts)
    try:
        proc = subprocess.run(
            ["ollama", "generate", OLLAMA_MODEL, "--stdin", "--json"],
            input=prompt.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.decode("utf-8", errors="ignore"))
        out = proc.stdout.decode("utf-8", errors="ignore")
        try:
            j = json.loads(out)
            if isinstance(j, dict) and "text" in j:
                return j["text"], contexts
        except Exception:
            pass
        return out.strip(), contexts
    except Exception as e:
        fallback = "[RAG generation failed: {}]".format(e)
        fallback += "\n\nContext used:\n" + "\n\n".join([c["text"][:500] for c in contexts])
        return fallback, contexts