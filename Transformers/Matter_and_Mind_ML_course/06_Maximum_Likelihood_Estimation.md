---
title: Lesson 06 — Maximum Likelihood Estimation
aliases:
  - Maximum Likelihood Estimation
  - MLE
tags:
  - mle
  - maximum-likelihood-estimation
---

# Lesson 06 — Maximum Likelihood Estimation

**Maximum likelihood estimation (MLE)** selects the model parameters $\theta$ that give the observed data the highest likelihood. For example, if a coin lands heads seven times in ten tosses, MLE estimates its probability of heads as 0.7.

## From observations to likelihood

Write the observed data as

$$
D=\{x_1,\dots,x_n\}
$$

The model assigns each possible observation a probability or density

$$
p(x|\theta)
$$

With the data fixed, the likelihood is a function of the parameters.

$$
L(\theta)=p(D|\theta)
$$

For independent observations, multiply the individual terms.

$$
L(\theta)=\prod_{i=1}^{n}p(x_i|\theta)
$$

The operator $\arg\max$ selects the parameter value that maximizes this product.

$$
\boxed{
\theta_{MLE}
=
\arg\max_\theta L(\theta)
}
$$

### Probability and likelihood

```text
Probability
  Hold θ fixed.
  Vary the possible observations x.

Likelihood
  Hold the observed data D fixed.
  Vary the parameters θ.
```

## Estimating the bias of a coin

Let $\theta$ be the probability of heads. Suppose a particular sequence of $n$ independent tosses contains $k$ heads. Each head contributes one factor of the probability of heads, and each tail contributes one factor of its complement.

$$
L(\theta)
=
\theta^k(1-\theta)^{n-k}
$$

The likelihood reaches its maximum at the observed frequency of heads.

$$
\theta_{MLE}=\frac{k}{n}
$$

For the ten tosses above, the estimate is seven divided by ten.

## Why take the logarithm?

Multiplying many small probabilities can produce a value too small for a computer to represent accurately. Because $\log$ is strictly increasing, taking the logarithm preserves the maximizer.

$$
\arg\max L(\theta)
=
\arg\max \log L(\theta)
$$

The **log-likelihood** turns the product into a sum.

$$
\ell(\theta)
=
\sum_i\log p(x_i|\theta)
$$

## Negative log-likelihood

Machine learning algorithms typically minimize a loss. Negating the log-likelihood gives the **negative log-likelihood (NLL)**.

$$
NLL(\theta)
=
-\sum_i\log p(x_i|\theta)
$$

Minimizing this loss selects the same parameters.

$$
\arg\max \ell
=
\arg\min NLL
$$

## Cross-entropy and KL divergence

For a large independent sample from distribution $P$, the average NLL of model $Q_\theta$ approaches the cross-entropy, assuming the expectation exists.

$$
-\mathbb E_{x\sim P}\log Q_\theta(x)
=
H(P,Q_\theta)
$$

Cross-entropy splits into the entropy of the data and the Kullback–Leibler (KL) divergence.

$$
H(P,Q_\theta)
=
H(P)+D_{KL}(P\|Q_\theta)
$$

The entropy of the data stays fixed as the model parameters change. At the population level, this gives the equivalence

$$
\boxed{
MLE
\Longleftrightarrow
\min_\theta D_{KL}(P\|Q_\theta)
}
$$

```text
Likelihood
↓ take the logarithm
Log-likelihood
↓ change the sign
NLL
↓ average over observations and take the large-sample limit
Cross-entropy
↓ subtract the fixed entropy of the data
KL divergence
```

## Practice

A second batch of ten tosses contains five heads. Estimate the probability of heads using both batches together.

**Check.** There are twelve heads in twenty tosses, so the estimate is 0.6.

## Key takeaways

For independent observations, maximize the likelihood

$$
\boxed{
\theta_{MLE}
=
\arg\max_\theta
\prod_i p(x_i|\theta)
}
$$

or minimize the negative log-likelihood.

$$
\boxed{
\theta_{MLE}
=
\arg\min_\theta
\left[-\sum_i\log p(x_i|\theta)\right]
}
$$

MLE explains why log loss and cross-entropy arise naturally in machine learning. It tells us which parameters count as best. How do we find them when a model has millions of parameters? The next lesson introduces a numerical optimization algorithm, **gradient descent**.

---

[Matter and Mind · Lesson 06 on YouTube](https://www.youtube.com/watch?v=SIcJxFgHT9c)

[[05_Conditional_Entropy_And_Mutual_Information|← Conditional Entropy and Mutual Information]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[07_Gradient_Descent|Gradient Descent →]]
