---
title: Lesson 03 — Cross-Entropy
aliases:
  - Cross-Entropy Loss
tags:
  - cross-entropy
  - loss
  - information-theory
---

# Lesson 03 — Cross-Entropy

**Cross-entropy** measures the average cost of encoding data from a true distribution $P$ using probabilities from a model $Q$. In classification, this cost tells us how heavily to penalize a prediction.

For each outcome $x$, the model assigns a probability $Q(x)$. The true probability $P(x)$ determines how much that outcome contributes to the average.

$$
\boxed{H(P,Q)=-\sum_xP(x)\log Q(x)}
$$

![[Pasted image 20260828190703.png]]

**The true distribution and the model.** The coin lands heads 90% of the time and tails 10% of the time. The model predicts 50% for each. The true entropy is about 0.47 bits per toss, the theoretical lower bound on the average coding cost.

![[Pasted image 20260828190739.png]]

**Reading the formula.** The blue factor gives the probability of each outcome under $P$. The yellow factor gives the cost in bits of encoding that outcome using $Q$.

![[Pasted image 20260828190917.png]]

**The calculation.** Under the model, both outcomes cost one bit. The average is $0.9(1)+0.1(1)=1$ bit. Cross-entropy is at least as large as the true entropy, with equality only when the distributions match.

## When the model matches the data

If the two distributions agree,

$$
Q=P
$$

then cross-entropy equals the entropy of the source.

$$
H(P,Q)=H(P)
$$

The model incurs no extra coding cost.

![[Pasted image 20260828191035.png]]

**The cost of the mismatch.** The blue segment represents 0.47 bits of entropy. The red segment adds about 0.53 bits of KL divergence, bringing the total cross-entropy to 1 bit per toss.

## Why a confident mistake costs so much

Suppose the correct class is `cat`. The loss depends on the probability the model assigns to that class.

$$
L=-\log p_{\text{cat}}
$$

```text
p(cat)=0.9 → small loss
p(cat)=0.1 → large loss
```

As the probability of the correct class approaches zero, the loss grows without bound. This is why cross-entropy penalizes confident mistakes so heavily.

## Binary classification

Let $y\in\{0,1\}$ be the true label and $p$ the predicted probability of class 1. The binary cross-entropy loss is

$$
\boxed{
L=-[y\log p+(1-y)\log(1-p)]
}
$$

When $y=1$, only the first term contributes.

$$
L=-\log p
$$

When $y=0$, only the second term contributes.

$$
L=-\log(1-p)
$$

## Multiclass classification

For a one-hot target, the entry $y_i$ equals 1 for the correct class and 0 for every other class. If $\hat y_i$ is the predicted probability of class $i$, the loss is

$$
L=-\sum_i y_i\log \hat y_i
$$

Only the probability of the correct class remains.

$$
L=-\log \hat y_{\text{true}}
$$

## Why minimizing cross-entropy works

Cross-entropy splits into the entropy of the data and the extra cost of using the model. That extra cost is the **Kullback–Leibler (KL) divergence**.

$$
\boxed{
H(P,Q)=H(P)+D_{KL}(P\|Q)
}
$$

The model’s parameters have no effect on $H(P)$. For a fixed data distribution, minimizing cross-entropy therefore minimizes KL divergence.

$$
\min_Q H(P,Q)
\Longleftrightarrow
\min_QD_{KL}(P\|Q)
$$

This makes cross-entropy a natural choice of loss function.

## Practice

A binary classifier assigns probability 0.9 to class 1. The correct class is 0. Which probability enters the logarithm?

**Check.** The probability of class 0 is $1-0.9=0.1$. The loss is $-\log 0.1$, just as in the low-probability `cat` prediction.

## Key takeaway

$$
\boxed{H(P,Q)=-\sum_xP(x)\log Q(x)}
$$

Cross-entropy measures the total expected coding cost. The amount above the source entropy measures the cost of the mismatch between predictions and reality. The next lesson examines that difference in detail.

---

[Matter and Mind · Lesson 03 on YouTube](https://www.youtube.com/watch?v=_B5_IirhQIo)

[[02_Shannon_Entropy|← Shannon Entropy]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[04_KL_Divergence|KL Divergence →]]
