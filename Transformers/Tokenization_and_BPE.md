---
title: "Tokenization and BPE with SimpleBPETokenizer"
aliases:
  - "Byte Pair Encoding in Python"
  - "SimpleBPETokenizer Walkthrough"
tags:
  - nlp
  - tokenizer
  - bpe
  - python
  - llm
---

# Tokenization and BPE with SimpleBPETokenizer

**Tokenization** splits text into discrete units that a model can process. In this walkthrough, you’ll train a Python tokenizer with **byte pair encoding (BPE)** and trace how it turns words such as `cat` and `sat` into tokens and integer IDs.

## 1. From text to vectors

Consider a sentence.

```text
The fast cat sat near the fat rat.
```

A typical Transformer language model uses a separate tokenizer to prepare the text. The exact preprocessing steps depend on the tokenizer.

```text
Raw text
   ↓
Normalization and pre-tokenization
   ↓
Split into tokens
   ↓
Map each token to a token ID
   ↓
Look up rows in the embedding matrix
   ↓
Vectors
   ↓
Transformer
```

**A token, its ID, and its embedding are three different things.** Here is one possible encoding of a short phrase. The IDs and vectors are illustrative.

```text
Text       "The cat"
              ↓
Tokens     ["The", " cat"]
              ↓
Token IDs  [791, 8415]
              ↓
Embeddings
791  → [ 0.12, -0.81, 0.34, ...]
8415 → [-0.43,  0.17, 0.91, ...]
```

The second token includes a leading space. The tokenizer assigns each token an ID, and the model uses that ID to select a row of its embedding matrix. The Python example below uses a different convention for word boundaries.

## 2. Why splitting on words is difficult

A whitespace split works well for a simple sentence.

```text
"The cat likes milk"
         ↓
["The", "cat", "likes", "milk"]
```

A case-sensitive word vocabulary might need a separate entry for every string below.

```text
cat
cats
Cat
CAT
cat's
categorical
```

New words, names, numbers, and library names keep appearing. A word-level tokenizer with a fixed vocabulary and no fallback to smaller units may have to represent all unfamiliar words with the same unknown token, such as `<UNK>`.

## 3. What happens at character level?

```text
cat → ["c", "a", "t"]
```

A character vocabulary can be small, but even this three-letter word now takes three positions. Longer token sequences require more computation from a Transformer. The challenge is to keep both the vocabulary and the sequence length manageable.

## 4. Subword tokenization

A **subword** is a reusable part of a word. For example, a tokenizer might split a longer word like this.

```text
unbelievable → ["un", "believ", "able"]
```

Frequent sequences can become larger tokens, while rare sequences remain split into smaller pieces. This keeps sequences relatively short without requiring a vocabulary entry for every word. A new word can still be represented if the vocabulary covers its pieces.

## 5. How BPE learns a vocabulary

BPE learns which neighboring units to combine from their frequencies in a training corpus. Despite the name, this implementation starts with **characters**. A byte-level implementation starts with bytes.

1. Split each word into the smallest units.
2. Count adjacent pairs within words.
3. Choose a pair with the highest count.
4. Merge its non-overlapping occurrences into a new token.
5. Recount the pairs and repeat.

Consider four training examples. Spaces in the last three columns separate tokens. For now, leave out the end-of-word marker.

```text
Word     Initial      Merge a + t     Merge c + at
cat      c a t        c at            cat
cat      c a t        c at            cat
cat      c a t        c at            cat
catch    c a t c h    c at c h        cat c h
```

Both `c + a` and `a + t` occur four times. Choosing `a + t` first gives the token `at`. The next merge combines `c + at` into `cat`, which can also represent the beginning of `catch`.

The example illustrates one valid way to break the tie. The Python code picks the first pair encountered among those tied for the highest count. On these four words alone, it would choose `c + a` first.

## 6. Training and inference

### Training with `train()`

Training counts pairs across the corpus and saves the chosen **merge rules in order**. The larger corpus in the Python example produces these first four rules.

```text
1. a + t → at
2. t + h → th
3. th + e → the
4. the + </w> → the</w>
...
```

Rule 3 needs the token `th` created by rule 2. Keeping the order makes it possible to reproduce the same sequence of merges on new text.

### Inference with `tokenize()`

At inference time the tokenizer applies the saved rules without counting frequencies again.

```text
New text
   ↓
Base tokens
   ↓
Merge rule 1
   ↓
Merge rule 2
   ↓
...
   ↓
Final tokens
```

A rule has no effect on a word unless its two tokens are adjacent at that step.

## 7. How `</w>` marks the end of a word

The tokenizer appends a special end-of-word marker to each whitespace-delimited word. For `cat`, the initial tuple is

```python
("c", "a", "t", "</w>")
```

This lets the tokenizer distinguish `at` inside a word from `at</w>` at its end. A learned token such as `cat</w>` can match the end of `cat` but cannot match the beginning of `catch`.

The implementation lowercases text and splits on whitespace. Punctuation stays attached, so `cat.` ends in a period followed by `</w>`.

## 8. Python implementation

Run the following block with Python 3. It uses only the standard library. The original print labels are preserved so you can compare the output directly.

```python
from collections import Counter, defaultdict


class SimpleBPETokenizer:
    def __init__(self, num_merges=10):
        self.num_merges = num_merges
        self.merges = []  # Keep merge rules in training order.
        self.token2id = {}   # Map tokens to IDs.
        self.id2token = {}   # Map IDs to tokens.

    def _get_stats(self, words):
        """Count adjacent token pairs, weighted by word frequency."""
        pairs = defaultdict(int)
        for word, freq in words.items():
            for i in range(len(word) - 1):
                pairs[(word[i], word[i + 1])] += freq
        return pairs

    def _merge_word(self, word, pair):
        """Merge non-overlapping occurrences of the pair from left to right."""
        new_word = []
        i = 0
        while i < len(word):
            if i < len(word) - 1 and (word[i], word[i + 1]) == pair:
                new_word.append(word[i] + word[i + 1])
                i += 2
            else:
                new_word.append(word[i])
                i += 1
        return tuple(new_word)

    def train(self, text):
        raw_words = text.lower().split()
        words = Counter(tuple(list(w) + ['</w>']) for w in raw_words)

        for _ in range(self.num_merges):
            pairs = self._get_stats(words)
            if not pairs:
                break

            best_pair = max(pairs, key=pairs.get)
            if pairs[best_pair] < 2:
                break

            self.merges.append(best_pair)
            words = {self._merge_word(word, best_pair): freq for word, freq in words.items()}

        # Build the vocabulary from the tokens left after the final merge.
        vocab = {'<unk>'}  # Fallback for unknown tokens
        for word in words:
            vocab.update(word)
        self.token2id = {tok: i for i, tok in enumerate(sorted(vocab))}
        self.id2token = {i: tok for tok, i in self.token2id.items()}

    def tokenize(self, text):
        """Apply the learned merge rules to new text."""
        raw_words = text.lower().split()
        tokens = []

        for w in raw_words:
            word = tuple(list(w) + ['</w>'])
            for pair in self.merges:
                word = self._merge_word(word, pair)
            tokens.extend(word)

        return tokens
        
    # Map tokens to IDs.
    def encode(self, text):
        unk = self.token2id['<unk>']
        return [self.token2id.get(tok, unk) for tok in self.tokenize(text)]

    # Map IDs back to tokens.
    def decode(self, ids):
        return [self.id2token[i] for i in ids]


# ==========================================
# USAGE EXAMPLE
# ==========================================

# 1. Training corpus
training_text = """
The cat sat on the mat. Another cat was near the mat. 
The fat cat ate a rat on the mat. The cat likes the mat, 
and the rat likes the cat. A fast cat can catch a rat on the mat.
"""

# 2. Initialize the tokenizer and learn up to 12 merge rules.
tokenizer = SimpleBPETokenizer(num_merges=12)
tokenizer.train(training_text)

print("Выученные правила слияния (по порядку):")
for i, merge in enumerate(tokenizer.merges, 1):
    print(f"{i}. {merge[0]} + {merge[1]} -> {merge[0] + merge[1]}")

print("\n" + "=" * 40 + "\n")

# 3. Tokenize a new sentence.
input_text = "The fast cat sat near the fat rat wow z."
tokens = tokenizer.tokenize(input_text)

print(f"Исходная строка: '{input_text}'")
print(f"Результат токенизации:\n{tokens}")


ids = tokenizer.encode(input_text)
print("ID:", ids)
print("Обратно:", tokenizer.decode(ids))
```

## 9. Reading the result

`_get_stats()` weights each pair by the number of occurrences of its word. `_merge_word()` scans from left to right and advances two positions after a match. Training stops after 12 merges in this run. It can stop earlier if no pairs remain or if the most frequent pair occurs only once.

Create a fresh tokenizer for each training run. Calling `train()` again on the same instance appends rules to the old list.

### Output

The 12 merges leave a vocabulary of 29 entries including `<unk>`. The test sentence produces 25 tokens.

```text
Выученные правила слияния (по порядку):
1. a + t -> at
2. t + h -> th
3. th + e -> the
4. the + </w> -> the</w>
5. at + </w> -> at</w>
6. c + at</w> -> cat</w>
7. m + at -> mat
8. . + </w> -> .</w>
9. n + </w> -> n</w>
10. mat + .</w> -> mat.</w>
11. o + n</w> -> on</w>
12. s + </w> -> s</w>

========================================

Исходная строка: 'The fast cat sat near the fat rat wow z.'
Результат токенизации:
['the</w>', 'f', 'a', 's', 't', '</w>', 'cat</w>', 's', 'at</w>', 'n', 'e', 'a', 'r', '</w>', 'the</w>', 'f', 'at</w>', 'r', 'at</w>', 'w', 'o', 'w', '</w>', 'z', '.</w>']
ID: [27, 11, 4, 23, 25, 2, 8, 23, 6, 18, 10, 4, 22, 2, 27, 11, 6, 22, 6, 28, 20, 28, 2, 3, 1]
Обратно: ['the</w>', 'f', 'a', 's', 't', '</w>', 'cat</w>', 's', 'at</w>', 'n', 'e', 'a', 'r', '</w>', 'the</w>', 'f', 'at</w>', 'r', 'at</w>', 'w', 'o', 'w', '</w>', '<unk>', '.</w>']
```

### Trace two words through the rules

Rules 1 and 5 create a shared ending. Rule 6 then combines that ending with `c`, but there is no corresponding rule for `s`.

```text
             cat                sat
Start        c a t </w>         s a t </w>
Rule 1       c at </w>          s at </w>
Rule 5       c at</w>           s at</w>
Rule 6       cat</w>            s at</w>
IDs          [8]                [23, 6]
```

The IDs come from sorting the final vocabulary. Merge order determines how tokens form, while vocabulary order determines their IDs.

### Why the last word changes

The training corpus contains no `z`. The tokenizer can still split `z.` into tokens, but the vocabulary has no ID for `z`.

```text
tokenize("z.") → ['z', '.</w>']
encode("z.")   → [3, 1]
decode([3, 1]) → ['<unk>', '.</w>']
```

**Decoding returns a list of token strings.** The original case and spacing were lost during preprocessing, and the unknown ID cannot recover the original character. This implementation also builds its vocabulary only from tokens remaining after training. Even a character seen during training can become unknown if every occurrence merged into a larger token.

## Practice

Using the same trained tokenizer, predict how many tokens `CAT` and `sat` produce together. Then check your answer.

```python
assert tokenizer.tokenize("CAT sat") == ["cat</w>", "s", "at</w>"]
assert tokenizer.encode("CAT sat") == [8, 23, 6]
```

Lowercasing turns `CAT` into `cat`. The learned rules produce one token for the first word and two for the second.
