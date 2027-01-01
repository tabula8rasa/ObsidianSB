---
title: Lesson 10 — Softmax and Temperature
aliases:
  - The Softmax Function
  - Temperature Scaling
tags:
  - softmax
  - temperature
  - machine-learning
---

# Lesson 10 — Softmax and Temperature

**Softmax** converts a model’s raw scores into a probability distribution. **Temperature** controls how much probability concentrates on the highest scores.

## From logits to probabilities

For $K$ classes, the model produces one raw score, or **logit**, per class.

$$
z_1,\dots,z_K
$$

Softmax exponentiates each logit and divides the result by the sum over all classes. This gives the probability of class $i$.

$$
\boxed{
p_i
=
\frac{e^{z_i}}{\sum_j e^{z_j}}
}
$$

Each probability is nonnegative, and the probabilities sum to one.

$$
p_i\ge0
$$

$$
\sum_i p_i=1
$$

### Worked example

Start with three logits.

$$
z=[2,1,0]
$$

Exponentiate each entry.

$$
e^z\approx[7.39,2.72,1]
$$

Divide each entry by the sum, about 11.11.

$$
p\approx[0.665,0.245,0.090]
$$

A hard maximum would keep only the winning class. Softmax lets us see that the first class leads with 66.5% of the probability and the second still accounts for 24.5%.

## Why shifting all logits works

Adding the same constant $c$ to every logit multiplies every exponential by the same factor. That factor cancels in the ratio.

$$
softmax(z_i+c)=softmax(z_i)
$$

For numerical stability, subtract the largest logit before exponentiating.

$$
z'_i=z_i-\max_jz_j
$$

The largest shifted logit is zero, so the largest exponential is one. This prevents overflow.

## Temperature and sampling

Divide each logit by a positive temperature $T$ before applying softmax.

$$
\boxed{
p_i
=
\frac{e^{z_i/T}}{\sum_je^{z_j/T}}
}
$$

- With $T<1$, the distribution sharpens. The leading class gains probability when its score exceeds the others.
- At $T=1$, the original probabilities stay the same.
- With $T>1$, the distribution flattens and the probabilities move closer together.

### Limiting cases

$$
T\to0
$$

As temperature approaches zero from above, the distribution approaches a hard argmax if one class has the highest score. Tied leaders share the probability equally in the limit.

$$
T\to\infty
$$

As temperature grows without bound, the distribution approaches a uniform distribution.

### Next-token prediction

A large language model (LLM) produces a logit for every possible next token. At step $t$, softmax turns these logits into a conditional probability distribution.

$$
p(token_{t+1}|context)
$$

Temperature changes how concentrated this distribution is before the model samples a token. The model’s knowledge stays the same.

## Softmax and cross-entropy

For a correct class $k$, the cross-entropy loss is

$$
L=-\log p_k
$$

With standard softmax and a one-hot target $y$, the gradient with respect to each logit has a convenient form.

$$
\boxed{
\frac{\partial L}{\partial z_i}=p_i-y_i
}
$$

For each class, subtract the target indicator from the predicted probability.

## How self-attention uses softmax

[[13_Self_Attention|Self-attention]] compares queries $Q$ with keys $K$ and scales their similarity scores by the square root of the key dimension $d_k$. Softmax turns each row of scores into weights for combining the values $V$.

$$
Attention(Q,K,V)
=
softmax
\left(
\frac{QK^T}{\sqrt{d_k}}
\right)V
$$

## Practice

Subtract the largest logit from each entry in `[2, 1, 0]`. What happens to the probabilities?

**Check.** The shifted logits are `[0, -1, -2]`. The probabilities remain approximately `[0.665, 0.245, 0.090]`.

## Key takeaways

$$
\boxed{
softmax(z_i)=\frac{e^{z_i}}{\sum_je^{z_j}}
}
$$

Softmax converts logits into a probability distribution. Lower the temperature to sharpen the distribution or raise it to flatten it.

---

[Matter and Mind · Lesson 10 on YouTube](https://www.youtube.com/watch?v=Sm04Fub2f6o)

[[09_Backpropagation|← Backpropagation]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[11_Embeddings|Embeddings →]]
