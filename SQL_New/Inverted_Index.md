---
title: "Inverted Index"
aliases:
  - "Inverted File Index"
tags:
  - databases
  - indexes
  - full-text-search
---

# Inverted Index

An **inverted index** maps each term to a list of documents that contain it. A search can retrieve this list directly without scanning every document.

## From documents to terms

The Python example uses three Russian sentences. The tokens below retain their original spelling after lowercasing.

| Document | Meaning | Tokens in order |
| --- | --- | --- |
| Doc1 | I love databases | `я`, `люблю`, `базы`, `данных` |
| Doc2 | Databases are important | `базы`, `данных`, `это`, `важно` |
| Doc3 | I love Python | `я`, `люблю`, `python` |

Reading the mapping in reverse gives a **postings list** for each term.

| Term | Documents |
| --- | --- |
| `я` | Doc1, Doc3 |
| `люблю` | Doc1, Doc3 |
| `базы` | Doc1, Doc2 |
| `данных` | Doc1, Doc2 |
| `это` | Doc2 |
| `важно` | Doc2 |
| `python` | Doc3 |

## Combine search terms

- A lookup for `python` returns Doc3.
- For `базы AND данных`, intersect the two lists. Both contain Doc1 and Doc2, so both documents match.
- For `python OR важно`, take the union. Doc2 and Doc3 match.

A posting can also record the field (title or body), frequency and positions. For example, `python → (Doc3, positions: [3], count: 1)` places the only occurrence at the third word. Positions let a phrase search for `"базы данных"` distinguish adjacent words in order from words anywhere in a document. Frequencies and fields help rank results by relevance.

Search engines, Lucene, Elasticsearch, OpenSearch and [[Database_Indexes#GIN|database full-text search]] use this structure to search logs, articles and messages.

## Build a small index in Python

This version stores sets of document IDs. Use a fresh ID for each document because the example does not remove earlier postings when an ID is reused.

```python
import re
from collections import defaultdict


class InvertedIndex:
    def __init__(self):
        # word -> set of document IDs
        self.index = defaultdict(set)
        # document ID -> original text
        self.documents = {}

    def _tokenize(self, text: str) -> list[str]:
        # Simple tokenization
        # Lowercase the text and extract words.
        return re.findall(r"\w+", text.lower())

    def add_document(self, doc_id: int, text: str) -> None:
        self.documents[doc_id] = text
        words = self._tokenize(text)

        for word in words:
            self.index[word].add(doc_id)

    def search(self, word: str) -> list[int]:
        word = word.lower()
        return sorted(self.index.get(word, set()))

    def search_and(self, *words: str) -> list[int]:
        if not words:
            return []

        result = self.index.get(words[0].lower(), set()).copy()

        for word in words[1:]:
            result &= self.index.get(word.lower(), set())

        return sorted(result)

    def search_or(self, *words: str) -> list[int]:
        result = set()

        for word in words:
            result |= self.index.get(word.lower(), set())

        return sorted(result)


# Example usage
idx = InvertedIndex()

idx.add_document(1, "Я люблю базы данных")
idx.add_document(2, "Базы данных это важно")
idx.add_document(3, "Я люблю Python")

print("Поиск 'люблю':", idx.search("люблю"))
print("Поиск AND('базы', 'данных'):", idx.search_and("базы", "данных"))
print("Поиск OR('python', 'важно'):", idx.search_or("python", "важно"))

print("\nНайденные документы для слова 'люблю':")
for doc_id in idx.search("люблю"):
    print(doc_id, "->", idx.documents[doc_id])
```

The program prints the following search results.

```text
Поиск 'люблю': [1, 3]
Поиск AND('базы', 'данных'): [1, 2]
Поиск OR('python', 'важно'): [2, 3]

Найденные документы для слова 'люблю':
1 -> Я люблю базы данных
3 -> Я люблю Python
```

Inspect `dict(idx.index)` to see the underlying mapping. Set order can vary.

```python
{
    "я": {1, 3},
    "люблю": {1, 3},
    "базы": {1, 2},
    "данных": {1, 2},
    "это": {2},
    "важно": {2},
    "python": {3},
}
```
