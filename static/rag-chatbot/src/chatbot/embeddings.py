import os
import os
import json
import subprocess
import numpy as np
from typing import List

try:
    from sentence_transformers import SentenceTransformer
    _HAS_ST = True
except Exception:
    _HAS_ST = False

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")


class Embeddings:
    """Provide text embeddings. Try Ollama CLI first, fall back to SentenceTransformers.

    Methods
    - embed(texts: List[str]) -> np.ndarray
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        if _HAS_ST:
            try:
                self.st_model = SentenceTransformer(model_name)
            except Exception:
                self.st_model = None
        else:
            self.st_model = None

    def _ollama_embed(self, texts: List[str]):
        if not texts:
            return np.zeros((0, 0), dtype=float)
        try:
            # Ollama embed expects newline separated texts and can output JSON lines
            proc = subprocess.run(
                ["ollama", "embed", OLLAMA_MODEL, "--stdin", "--json"],
                input="\n".join(texts).encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.decode("utf-8", errors="ignore"))
            out = proc.stdout.decode("utf-8", errors="ignore").strip()
            embeddings = []
            for line in out.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    j = json.loads(line)
                    if isinstance(j, dict) and "embedding" in j:
                        embeddings.append(j["embedding"])
                    elif isinstance(j, list):
                        embeddings.append(j)
                except Exception:
                    # try to parse entire output as JSON list
                    pass
            if not embeddings:
                try:
                    j = json.loads(out)
                    if isinstance(j, list) and isinstance(j[0], list):
                        embeddings = j
                except Exception:
                    pass
            arr = np.array(embeddings, dtype=float)
            return arr
        except Exception as e:
            # fall through to other methods
            print("ollama embed failed:", e)
            return None

    def _st_embed(self, texts: List[str]):
        if self.st_model is None:
            return None
        try:
            arr = self.st_model.encode(texts, convert_to_numpy=True)
            return np.array(arr, dtype=float)
        except Exception as e:
            print("SentenceTransformers embed failed:", e)
            return None

    def embed(self, texts: List[str]):
        # Try Ollama first
        res = self._ollama_embed(texts)
        if res is not None and res.size:
            return res
        # fallback to local ST
        res = self._st_embed(texts)
        if res is not None and res.size:
            return res
        # Last-resort deterministic fallback: hash-based vector
        fallback = []
        for t in texts:
            h = abs(hash(t)) % (10 ** 8)
            vec = [(h >> (i % 32)) / 1e8 for i in range(256)]
            fallback.append(vec)
        return np.array(fallback, dtype=float)