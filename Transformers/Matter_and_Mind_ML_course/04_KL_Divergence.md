---
title: Lesson 04 — KL Divergence
aliases:
  - Kullback–Leibler Divergence
  - Relative Entropy
tags:
  - kl-divergence
  - information-theory
---

# Lesson 04 — KL Divergence

**Kullback–Leibler (KL) divergence** measures the average extra cost of describing data drawn from a distribution $P$ using a model $Q$. For discrete outcomes $x$, it is

$$
\boxed{
D_{KL}(P\|Q)
=
\sum_xP(x)\log\frac{P(x)}{Q(x)}
}
$$

For example, imagine using a model of a fair coin to describe tosses of a biased coin. The biased coin determines how often each outcome occurs. The fair-coin model determines how much each outcome costs to encode.

## From a single outcome to an average

Under the true distribution, the information in one outcome is

$$
I_P(x)=-\log P(x)
$$

Under the model, it is

$$
I_Q(x)=-\log Q(x)
$$

Subtracting gives the extra cost for that outcome.

$$
I_Q(x)-I_P(x)
=
\log\frac{P(x)}{Q(x)}
$$

Averaging this difference over $P$ gives the KL divergence.

## Why direction matters

Swapping the two distributions changes which probabilities we use to average the cost. In general,

$$
D_{KL}(P\|Q)\neq D_{KL}(Q\|P)
$$

This asymmetry rules out KL divergence as a distance metric. Read the expression

```text
D_KL(P || Q)
```

as a question. How much extra does it cost to describe observations from $P$ with model $Q$?

## Bounds and zero probabilities

The average extra cost is always nonnegative.

$$
D_{KL}(P\|Q)\ge0
$$

It vanishes exactly when the distributions agree.

$$
D_{KL}(P\|Q)=0
\iff
P=Q
$$

If an outcome has positive probability under the true distribution, the penalty grows without bound as its model probability approaches zero. Assigning it exactly zero probability makes the divergence infinite.

## How KL divergence relates to cross-entropy

$$
\boxed{
H(P,Q)=H(P)+D_{KL}(P\|Q)
}
$$

```text
cross-entropy
=
unavoidable uncertainty in the data
+
extra cost from model error
```

## What training minimizes

To bring the model $Q_\theta$ closer to $P$, we seek the parameters $\theta$ that minimize the divergence.

$$
\theta^*
=
\arg\min_\theta
D_{KL}(P\|Q_\theta)
$$

Since $H(P)$ stays fixed, minimizing cross-entropy gives the same objective. We will derive it again in [[06_Maximum_Likelihood_Estimation|Lesson 06 on maximum likelihood estimation]].

## Practice

A biased coin occasionally lands tails up. A model predicts heads with certainty. What happens to the KL divergence when you reverse the roles of the coin and the model?

**Check.** Using the heads-only model for the biased coin gives infinite divergence because the model rules out tails. In reverse, only heads occurs in the data, and the biased-coin model gives heads positive probability. The divergence is finite.

## Key takeaways

$$
\boxed{
D_{KL}(P\|Q)
=
\sum_xP(x)\log\frac{P(x)}{Q(x)}
}
$$

- KL divergence measures the information cost of using the wrong model.
- It is nonnegative and equals zero only when $P=Q$.
- It is asymmetric, so always identify which distribution generates the data.

---

[Matter and Mind · Lesson 04 on YouTube](https://www.youtube.com/watch?v=NquVq-mtAwQ)

[[03_Cross_Entropy|← Cross-Entropy]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[05_Conditional_Entropy_And_Mutual_Information|Conditional Entropy and Mutual Information →]]
