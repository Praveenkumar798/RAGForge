import numpy as np

def chunk_text(text, size=180, overlap=30):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk settings")
    words = text.split()
    return [" ".join(words[i:i+size]) for i in range(0, len(words), size-overlap) if words[i:i+size]]

def rank(query, vectors, k=5):
    scores = np.asarray(vectors) @ np.asarray(query)
    return [(int(i), float(scores[i])) for i in np.argsort(-scores, kind="stable")[:k]]
