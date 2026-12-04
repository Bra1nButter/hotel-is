from collections import Counter
import math
import re


_RU_SUFFIXES = (
    "ами", "ями", "ого", "его", "ому", "ему", "ыми", "ими",
    "ение", "ание", "ость", "ать", "ять", "ить", "ться",
    "ов", "ев", "ей", "ий", "ый", "ая", "ое", "ые", "ие",
    "ам", "ям", "ах", "ях", "у", "а", "я", "ы", "и", "е", "о",
)


def _stem_token(token: str) -> str:
    if len(token) <= 4:
        return token
    for suffix in _RU_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[: -len(suffix)]
    return token


def tokenize_with_char_ngrams(text: str) -> list[str]:
    words = re.findall(r"[a-zа-яё0-9_]+", text.lower())
    tokens: list[str] = []
    for w in words:
        if len(w) <= 1:
            continue
        stemmed = _stem_token(w)
        tokens.append(stemmed)
        if len(w) >= 5:
            for i in range(len(w) - 3):
                tokens.append(f"~{w[i:i+4]}")
    return tokens


class TfIdfVectorizer:
    """Легковесный TF-IDF векторизатор на чистом Python (без тяжелых ML-зависимостей)."""

    def __init__(self) -> None:
        self._idf: dict[str, float] = {}
        self._doc_count: int = 0

    def fit(self, documents: list[str]) -> None:
        self._doc_count = len(documents)
        df: Counter[str] = Counter()
        for doc in documents:
            unique_terms = set(tokenize_with_char_ngrams(doc))
            for term in unique_terms:
                df[term] += 1
        self._idf = {
            term: math.log((1.0 + self._doc_count) / (1.0 + freq)) + 1.0
            for term, freq in df.items()
        }

    def transform(self, text: str, boost_prefix: str = "") -> dict[str, float]:
        base_tokens = tokenize_with_char_ngrams(text)
        counts = Counter(base_tokens)
        if boost_prefix:
            for tok in tokenize_with_char_ngrams(boost_prefix):
                counts[tok] += 2
        if not counts:
            return {}
        vec: dict[str, float] = {}
        for term, tf in counts.items():
            idf = self._idf.get(term, 1.0)
            weight = 0.35 if term.startswith("~") else 1.0
            vec[term] = (1.0 + math.log(tf)) * idf * weight
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm == 0:
            return {}
        return {k: v / norm for k, v in vec.items()}

    @staticmethod
    def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        if len(a) > len(b):
            a, b = b, a
        return sum(val * b[k] for k, val in a.items() if k in b)