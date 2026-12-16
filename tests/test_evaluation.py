from app.evaluation import citation_report, retrieval_metrics

def test_valid_citations():
    assert citation_report("Evidence [1]", [{"citation": 1}])["all_citations_valid"]

def test_invalid_citations():
    assert citation_report("Evidence [9]", [{"citation": 1}])["invalid"] == [9]

def test_missing_citations():
    assert not citation_report("No evidence", [])["all_citations_valid"]

def test_retrieval_metrics():
    assert retrieval_metrics(["wrong", "right"], ["right"]) == {"precision": .5, "recall": 1., "mrr": .5}

def test_empty_retrieval():
    assert retrieval_metrics([], []) == {"precision": 0., "recall": 0., "mrr": 0.}
