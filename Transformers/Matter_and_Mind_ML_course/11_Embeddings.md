---
title: Lesson 11 — Embeddings
aliases:
  - Token Embeddings
  - Vector Representations of Text
tags:
  - embeddings
  - nlp
  - vectors
---

# Lesson 11 — Embeddings

An **embedding** is a dense vector that a model learns to represent a discrete object, such as a token. These vectors give a neural network a numerical representation of text.

$$
\text{cat}\rightarrow[0.21,-0.44,0.73,\dots]
$$

$$
\text{dog}\rightarrow[0.18,-0.39,0.69,\dots]
$$

With effective training, objects with similar meanings can end up close together in the vector space.

## Why a word ID is insufficient

Imagine a vocabulary with these identifiers (IDs).

```text
apple = 1
pear = 2
tractor = 3
```

The ID for `pear` is equally close to the IDs for `apple` and `tractor`. This numerical distance tells us nothing about meaning. Each ID simply locates an entry in the vocabulary.

## One-hot encoding

For a vocabulary of $V$ words, a one-hot vector places a single 1 at the word’s index.

```text
cat = [0,0,1,0,...]
dog = [0,0,0,1,...]
```

Each vector has $V$ coordinates, almost all of them zero. Vectors for distinct words are orthogonal because their ones occupy different positions. The pair `cat` and `dog` therefore has the same similarity as `cat` and `tractor`.

## The embedding matrix

Let $V$ be the vocabulary size and $d$ the embedding dimension. The embedding matrix has one row per token and one column per coordinate.

$$
E\in\mathbb R^{V\times d}
$$

Row $E_i$ holds the vector for token $i$.

```text
token ID
   ↓
select a row of E
   ↓
embedding vector
```

The embedding dimension is usually much smaller than the vocabulary size.

$$
d\ll V
$$

For example, each of 50,000 tokens might have a vector of 768 coordinates.

```text
V = 50 000
d = 768
```

## How the vectors acquire meaning

The vectors can start with random values. During training, gradient descent adjusts them to improve the model’s performance on its task. Words that occur in similar contexts often develop similar representations. In this way, the geometry of the space can reflect semantic relationships.

### Cosine similarity

A common way to compare two nonzero vectors $a$ and $b$ is to divide their dot product by the product of their lengths.

$$
\boxed{
\cos(a,b)
=
\frac{a\cdot b}{\|a\|\|b\|}
}
$$

The result measures how closely their directions align.

```text
≈ 1  → similar directions
≈ 0  → nearly orthogonal
≈ -1 → opposite directions
```

## Static embeddings and contextual representations

A **static embedding** assigns the same initial vector to each occurrence of a given token. Consider the word `bank` in two phrases.

```text
river bank
bank account
```

If the tokenizer assigns `bank` the same ID in both phrases, the lookup returns the same vector. Inside a Transformer, self-attention lets surrounding tokens influence the hidden state. The resulting **contextual representation** of `bank` can therefore differ between the two phrases.

## One vector for a sentence

A sentence contains many tokens. To represent the entire text with one vector, a model can use any of several approaches.

- Take the hidden state of a special classification token, `[CLS]`.
- Average the token vectors (**mean pooling**).
- Give some token vectors more weight than others (**weighted pooling**).
- Use a dedicated embedding model trained to encode whole texts.

A sentence embedding model is a full neural network. It uses the relationships among tokens to produce a representation of the text as a whole.

## Where embeddings fit in a Transformer

```text
text
 ↓ tokenizer
token IDs
 ↓ embedding matrix
token vectors
 ↓ + positional information
Transformer
 ↓
contextual vectors
```

[[13_Self_Attention|Self-attention]] lets each token draw information from other tokens to build its contextual representation.

## Practice

For the vocabulary above, how many coordinates does a one-hot vector have? How many does a single row of the embedding matrix have?

**Check.** The one-hot vector has 50,000 coordinates. Each embedding row has 768. The token ID selects one of the 50,000 rows.

## Key takeaways

- A token ID gives the address of a vocabulary entry.
- One-hot encoding gives every distinct pair of words the same similarity.
- An embedding is a dense, trainable vector.
- The embedding matrix has shape $V\times d$.
- The initial embedding depends on the token ID. A contextual representation also depends on the surrounding tokens.

---

[Matter and Mind · Lesson 11 on YouTube](https://www.youtube.com/watch?v=AoclBY_SwC8)

[[10_Softmax_And_Temperature|← Softmax and Temperature]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[12_Multilayer_Perceptron_And_Activation_Functions|The Multilayer Perceptron and Activation Functions →]]
