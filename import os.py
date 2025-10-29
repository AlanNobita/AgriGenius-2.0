import os
import json
import subprocess
import numpy as np

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")  # change to your model

def embed_texts(texts):
    """
    texts: list[str]
    returns: numpy.ndarray shape (len(texts), dim)
    Uses `ollama embed` via subprocess. Expects JSON array on stdout.
    """
    if not texts:
        return np.zeros((0, 0), dtype=float)
    try:
        # Call ollama embed with stdin as JSON lines
        # Ollama CLI supports: ollama embed <model> --stdin (reads newline separated)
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
        # Ollama may return JSON per line; parse robustly
        embeddings = []
        for line in out.splitlines():
            if not line.strip():
                continue
            try:
                j = json.loads(line)
                vec = j.get("embedding") if isinstance(j, dict) else j
                embeddings.append(vec)
            except Exception:
                # fallback try to load whole as list
                pass
        if not embeddings:
            # try parse entire output as single JSON
            j = json.loads(out)
            if isinstance(j, list) and isinstance(j[0], list):
                embeddings = j
        arr = np.array(embeddings, dtype=float)
        return arr
    except Exception as e:
        # fallback: small deterministic embedding (hash -> vector). Not ideal; alerts user.
        print("Warning: ollama embed failed:", e)
        fallback = []
        for t in texts:
            h = abs(hash(t)) % (10**8)
            vec = [(h >> (i % 32)) / 1e8 for i in range(256)]
            fallback.append(vec)
        return np.array(fallback, dtype=float)