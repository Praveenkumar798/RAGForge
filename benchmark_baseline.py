"""Reproducible synthetic lexical retrieval baseline, not a model benchmark."""
import json
import re
from app.evaluation import retrieval_metrics

DOCS = {
    "a": "Refund requests must arrive within thirty days of purchase.",
    "b": "Employees reset passwords using the account security portal.",
    "c": "International shipping takes seven business days.",
    "d": "Invoices are available in the billing dashboard.",
    "e": "Refund payments return to the original payment method.",
}
CASES = [
    ("refund requests purchase", ["a"]),
    ("reset passwords security", ["b"]),
    ("international shipping", ["c"]),
    ("invoices billing", ["d"]),
    ("refund payment method", ["e"]),
    ("refund", ["a", "e"]),
]
def tokens(text):
    return set(re.findall(r"[a-z]+", text.lower()))

def main():
    rows = []
    for question, relevant in CASES:
        q = tokens(question)
        ranked = sorted(DOCS, key=lambda key: (-len(q & tokens(DOCS[key])), key))
        retrieved = [key for key in ranked if q & tokens(DOCS[key])][:3]
        rows.append({"question": question, "retrieved": retrieved, **retrieval_metrics(retrieved, relevant)})
    print(json.dumps({"baseline": "lexical overlap", "k": 3, "cases": rows,
        "macro_average": {m: sum(r[m] for r in rows)/len(rows) for m in ("precision", "recall", "mrr")}}, indent=2))

if __name__ == "__main__":
    main()
