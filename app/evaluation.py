import re

def citation_report(answer, sources):
    valid = {s["citation"] for s in sources}
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer or "")}
    return {"cited": sorted(cited), "invalid": sorted(cited-valid),
            "has_citations": bool(cited),
            "all_citations_valid": bool(cited) and cited <= valid}

def retrieval_metrics(retrieved, relevant):
    relevant = set(relevant)
    unique = list(dict.fromkeys(retrieved))
    hits = sum(x in relevant for x in unique)
    return {"precision": hits / len(unique) if unique else 0.0,
            "recall": hits / len(relevant) if relevant else 0.0,
            "mrr": next((1/i for i,x in enumerate(unique,1) if x in relevant), 0.0)}
