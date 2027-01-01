---
title: Lesson 13 — Self-Attention in Large Language Models
aliases:
  - Scaled Dot-Product Attention
  - Self-Attention in LLMs
tags:
  - attention
  - self-attention
  - transformer
---

# Lesson 13 — Self-Attention in Large Language Models

**Self-attention** lets each token gather relevant information from other tokens in the same sequence. A token starts with the same embedding wherever it appears, but its representation changes as the model reads the context.

Consider the token `bank` in two phrases.

```text
river bank
bank account
```

With access to both words, `bank` might attend strongly to `river` in the first phrase and to `account` in the second. How does the model decide how much each word contributes?

## Project the input into queries, keys, and values

Stack the token vectors as rows of a matrix.

$$
X\in\mathbb R^{n\times d_{model}}
$$

Here $n$ is the number of tokens and $d_{model}$ is the dimension of each vector. Three learned matrices project the same input $X$ into three sets of vectors.

$$
Q=XW_Q
$$

$$
K=XW_K
$$

$$
V=XW_V
$$

```text
Query = what the token is looking for
Key   = how the token describes itself for matching
Value = the information the token can pass along
```

## Score each pair of tokens

The dot product of the query at position $i$ and the key at position $j$ measures how closely they match.

$$
score_{ij}=q_i\cdot k_j
$$

One matrix multiplication computes every pairwise score.

$$
S=QK^T
$$

Each token compares its query with every key, including its own. The score matrix therefore has shape

$$
n\times n
$$

## Scale the scores and apply softmax

As the query and key dimension $d_k$ grows, dot products can become large enough to saturate softmax. Dividing by $\sqrt{d_k}$ keeps the scores on a more stable scale.

$$
\frac{QK^T}{\sqrt{d_k}}
$$

Apply softmax to each row to obtain attention weights.

$$
A=
softmax
\left(
\frac{QK^T}{\sqrt{d_k}}
\right)
$$

Each row of $A$ describes how one token distributes its attention across the available positions.

## Combine the values

The output for each token is a weighted sum of the value vectors.

$$
\boxed{
Attention(Q,K,V)
=
softmax
\left(
\frac{QK^T}{\sqrt{d_k}}
\right)V
}
$$

```text
Query × transposed keys
   ↓
Scores
   ↓ scale and apply softmax
Weights
   ↓ × values
Contextual representation
```

In `river bank`, a large weight on `river` gives its value vector a larger contribution to the new representation of `bank`.

## Multi-head attention

Each head learns its own way of matching tokens through its own projections. For head $h$,

$$
head_h=Attention(Q_h,K_h,V_h)
$$

Concatenate the outputs of all $H$ heads and apply the output projection $W_O$.

$$
MultiHead
=
Concat(head_1,\dots,head_H)W_O
$$

Different heads can specialize in syntax, long-range dependencies, meaning, or coreference, such as linking a pronoun to the noun it refers to.

## Which tokens can contribute?

### Causal masking

During generation, a token at position $t$ can only use the current and earlier positions. Before softmax, the model sets each prohibited score to

$$
-\infty
$$

Softmax then assigns that position zero weight. In a causal model, `bank` in `bank account` cannot yet attend to `account`.

### Cross-attention

The source of the projections determines the kind of attention.

```text
Self-attention
Q, K, V come from the same sequence.

Cross-attention
Q comes from one sequence.
K and V come from another.
```

The original encoder–decoder Transformer uses cross-attention to let the decoder read the encoder's output.

## Cost of full attention

The matrix $QK^T$ has $n\times n$ entries. With fixed vector dimensions, the cost of computing all pairwise scores grows quadratically with sequence length.

$$
O(n^2)
$$

## Practice

If the sequence grows from 4 to 8 tokens, how many entries does the full score matrix contain before and after the change?

**Check.** It grows from 16 to 64 entries. Doubling the sequence length quadruples the number of scores.

## How the earlier lessons fit together

```text
Embeddings
 ↓
Linear projections Q, K, V
 ↓
Dot products
 ↓
Scaling
 ↓
Softmax
 ↓
Weighted sum
```

## Key takeaways

$$
\boxed{
Attention(Q,K,V)
=
softmax
\left(
\frac{QK^T}{\sqrt{d_k}}
\right)V
}
$$

The **query** specifies what to look for. The **keys** determine the matches. The **values** supply the information that the model combines.

---

[Matter and Mind · Lesson 13 on YouTube](https://www.youtube.com/watch?v=qMAHKHBU4WI)

[[12_Multilayer_Perceptron_And_Activation_Functions|← The Multilayer Perceptron and Activation Functions]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[14_Transformer_Architecture|Transformer Architecture →]]
