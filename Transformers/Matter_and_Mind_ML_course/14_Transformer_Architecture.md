---
title: Lesson 14 — Transformer Architecture
aliases:
  - How a Transformer Works
  - The Transformer Encoder and Decoder
tags:
  - transformer
  - llm
  - machine-learning
---

# Lesson 14 — Transformer Architecture

A **Transformer** alternates attention, which shares information across tokens, with a multilayer perceptron (MLP), which transforms each token separately. Follow a sentence through the original encoder–decoder architecture to see how it predicts the next token.

For example, when translating `river bank` into French, the encoder reads the English phrase. The decoder can use both the English input and the French tokens it has generated so far to choose the next French token.

```text
Encoder → represents the input
Decoder → generates the output
```

The forward pass brings together embeddings, softmax, self-attention, and MLPs. Training connects those operations to cross-entropy, backpropagation, and gradient descent.

## From text to contextual representations

```text
Text
 ↓
Tokenizer
 ↓
Token IDs
 ↓
Embeddings
 ↓
Add positional information
 ↓
Transformer blocks
 ↓
Contextual representations
```

Self-attention alone has no inherent sense of token order. The original Transformer adds sinusoidal positional encodings to the embeddings. Many modern large language models (LLMs) use other methods, such as rotary position embeddings (RoPE), which rotate queries and keys according to position.

## Inside an encoder block

The original encoder block follows this sequence, shown here in simplified form.

```text
Input
 ↓
Multi-head self-attention
 ↓
Residual addition + layer normalization
 ↓
MLP
 ↓
Residual addition + layer normalization
 ↓
Output
```

Attention lets `bank` draw information from `river`. The MLP then applies the same nonlinear transformation to each token's updated representation independently.

### Residual connections

Suppose a sublayer takes input $x$ and computes

$$
F(x)
$$

A residual connection adds the input back to the result.

$$
x+F(x)
$$

This gives information a direct path forward and gradients a direct path backward through a deep network.

## How the decoder uses context

Each original decoder block applies three main operations in order.

1. Masked self-attention reads the output sequence up to the current position.
2. Cross-attention retrieves information from the encoder.
3. An MLP transforms each resulting token vector.

```text
Previous output tokens
        ↓
Masked self-attention
        ↓
Cross-attention ← Encoder output
        ↓
MLP
        ↓
Output projection
        ↓
Next-token logits
```

### Causal masking

The token at position $t$ must have no access to future output tokens. The causal mask limits which positions each token can see.

```text
Token 1 → sees 1
Token 2 → sees 1, 2
Token 3 → sees 1, 2, 3
```

### Cross-attention

The decoder supplies the **queries**. The encoder supplies the **keys and values**. At each step, the decoder can ask which part of the input is relevant to the next output token. In the translation example, it can consult the entire English phrase even while the French output is incomplete.

## Autoregressive generation

The model generates one token at a time. Logits are the raw scores for the possible next tokens.

```text
Context
 ↓
Logits
 ↓
Softmax
 ↓
Choose the next token
 ↓
Append it to the context
 ↓
Repeat
```

Given the tokens through position $t$, the model predicts a distribution over the next token.

$$
p(x_{t+1}|x_{\le t})
$$

### GPT

A generative pre-trained Transformer (GPT) uses a decoder-only architecture. It has no separate encoder. The prompt and generated tokens form a single sequence, which makes this design well suited to language modeling.

```text
Tokens
 ↓
Masked Transformer blocks
 ↓
Logits
 ↓
Next token
```

### Choosing an architecture

| Architecture | Typical uses |
| --- | --- |
| Encoder only | Classification, embeddings, and text understanding |
| Encoder–decoder | Sequence-to-sequence tasks such as translation and summarization |
| Decoder only | Autoregressive generation in many modern LLMs |

## Training a next-token model

For parameters $\theta$, the loss at position $t$ depends on the probability assigned to the observed token $x_t$ given the preceding tokens.

$$
L_t
=
-\log p_\theta(x_t|x_{<t})
$$

Sum these losses across positions to obtain the sequence loss.

$$
L
=
-\sum_t
\log p_\theta(x_t|x_{<t})
$$

A low probability for the correct token incurs a large loss. Backpropagation computes how the loss changes with each parameter. The optimizer uses those gradients to update the model.

```text
Cross-entropy
 ↓
Backpropagation
 ↓
Gradients
 ↓
Optimizer
 ↓
Parameter update
```

## How the course fits together

```text
Information
  ↓
Entropy
  ↓
Cross-entropy / KL divergence / Mutual information
  ↓
Maximum likelihood estimation
  ↓
Gradient descent
  ↓
Logistic regression
  ↓
Backpropagation
  ↓
Softmax
  ↓
Embeddings
  ↓
Multilayer perceptron
  ↓
Self-attention
  ↓
Transformer
```

## Beyond text

Transformers can also process images, audio, and video when the input is represented as a sequence of vectors. For example, split an image into patches and map each patch to a vector. Attention can then connect information from different parts of the image.

## Practice

A translation decoder is at position 3, predicting token 4. Which output positions can it use in masked self-attention? Which source positions can it use in cross-attention?

**Check.** It can use output positions 1 through 3 and all unmasked source positions. The causal mask restricts the output history, while the encoder has already read the full input.

## Key takeaways

The mathematics behind a Transformer consists of familiar operations. Matrix multiplication and dot products produce scores, normalization and nonlinear activations transform vectors, softmax produces probability distributions, and gradients drive learning. Much of the complexity comes from combining these operations repeatedly at scale.

A simplified decoder-only LLM with $N$ blocks follows this pattern.

```text
Tokens
 ↓
Embeddings + positional information
 ↓
[Masked attention + MLP] × N
 ↓
Logits
 ↓
Softmax
 ↓
Next token
```

Each block alternates two operations.

$$
\boxed{\text{Attention shares context across tokens}}
$$

$$
\boxed{\text{The MLP transforms each token nonlinearly}}
$$

---

[Matter and Mind · Lesson 14 on YouTube](https://www.youtube.com/watch?v=ueh2Ih0uKnI)

[[13_Self_Attention|← Self-Attention in Large Language Models]] · [[00_Matter_And_Mind_ML_Index|Course index]]
