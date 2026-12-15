import numpy as np
from app.retrieval import chunk_text, rank

def test_chunk_overlap():
    assert chunk_text("a b c d e", 3, 1) == ["a b c", "c d e", "e"]

def test_empty():
    assert chunk_text("") == []

def test_rank():
    assert rank([1,0], np.array([[0,1],[1,0]]), 1) == [(1,1.0)]
