import math
import re
from collections import Counter

from .routing import normalize

STOP_WORDS = set(
    "a al como con cual cuando de del desde donde el en es esta este hay la las lo los "
    "me para por que se si sin su sus un una y ya pregunta tiene mucho puede".split()
)


def tokens(text):
    return [
        term for term in re.findall(r"[a-z0-9]+", normalize(text))
        if len(term) > 1 and term not in STOP_WORDS
    ]


class Corpus:
    """Recuperación léxica BM25 sobre fragmentos locales."""

    def __init__(self, chunks):
        self.chunks = chunks
        self.counts = [Counter(tokens(row["section"] + " " + row["text"])) for row in chunks]
        self.lengths = [sum(count.values()) for count in self.counts]
        self.average_length = sum(self.lengths) / len(self.lengths)
        self.frequencies = Counter(term for count in self.counts for term in count)

    def search(self, question, k=3):
        query = set(tokens(question))
        results = []
        for chunk, count, length in zip(self.chunks, self.counts, self.lengths):
            score = 0.0
            for term in sorted(query & count.keys()):
                frequency = self.frequencies[term]
                weight = math.log1p((len(self.chunks) - frequency + 0.5) / (frequency + 0.5))
                norm = count[term] + 1.2 * (0.25 + 0.75 * length / self.average_length)
                score += weight * count[term] * 2.2 / norm
            if score:
                results.append((score, chunk))
        results.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
        return [chunk for _, chunk in results[:k]]
