---
title: Lesson 02 — Shannon Entropy
aliases:
  - Information Entropy — From Software Code to the Code of Life
tags:
  - entropy
---

# Lesson 02 — Shannon Entropy

**Shannon entropy** measures the average uncertainty of a random variable. Compare three coins to see how changing the probabilities affects the information you gain per toss.

## From one outcome to an average

For a single outcome $x$ with probability $p(x)$, the information in bits is

$$
I(x)=-\log_2(p(x))
$$

To find the entropy of a discrete random variable $X$, weight the information in each possible outcome by its probability and add the results.

$$
\boxed{H(X)=-\sum_x p(x)\log_2(p(x))}
$$

Equivalently, entropy is the expected value of the information.

$$
H(X)=\mathbb E[I(X)]
$$

## Three coins with different probabilities

### A fair coin

$$
X - \text{outcome of a coin toss}
$$

Both outcomes are equally likely.

$$
p(\text{heads})=p(\text{tails})=\frac12
$$

Each outcome contributes half a bit to the average.

$$
H(X)=-p(\text{heads})\log_2(p(\text{heads})) - p(\text{tails})\log_2(p(\text{tails}))
$$

$$
H(X)=-0.5 * \log_2(0.5) - 0.5* \log_2(0.5)
$$

$$
H(X)=1\text{ bit}
$$

### A biased coin

Now suppose the coin almost always lands heads up.

$$
p(\text{heads})=0.99,\quad p(\text{tails})=0.01
$$

The average information per toss in bits falls to

$$
H(X)\approx0.081
$$

There are still two possible outcomes. Tails carries a lot of information when it occurs, but it occurs so rarely that the average is far below one bit.

### A deterministic outcome

Suppose the coin always lands heads up.

$$
p(\text{heads})=1,\quad p(\text{tails})=0
$$

The impossible outcome contributes zero to the sum, using the convention $0\log_2 0=0$.

$$
H(X)=0
$$

An outcome you know in advance gives you no new information.

## When entropy reaches its maximum

For a fixed number $N$ of outcomes, the uniform distribution maximizes entropy. Every outcome has the same probability.

$$
p(x_i)=\frac1N
$$

The maximum entropy is

$$
H(X)=\log_2N
$$

## How entropy limits compression

Assigning short codewords to frequent events and longer ones to rare events reduces the average code length. Entropy sets a lower bound on that average for lossless coding of independent draws. An efficient code for long blocks can approach this bound in bits per outcome.

$$
\text{average code length}\approx H(X)
$$

This connects entropy to compression, data transmission, probabilistic modeling, and machine learning.

## Reading a model’s predictions

The word “chaos” gives little guidance when comparing predictions. A more precise interpretation is

$$
\boxed{\text{entropy = average uncertainty}}
$$

High entropy in a model’s predictive distribution usually indicates low confidence. Compare the probabilities assigned to three classes.

```text
[0.98, 0.01, 0.01] → low entropy
[0.34, 0.33, 0.33] → high entropy
```

## Practice

What is the maximum entropy of a source with four possible outcomes? Which distribution achieves it?

**Check.** The maximum is two bits. Each outcome must have probability 0.25.

## Key takeaways

$$
\boxed{H(X)=-\sum_xp(x)\log_2p(x)}
$$

- Entropy is the average amount of information per outcome.
- Complete predictability gives $H=0$.
- A uniform distribution maximizes entropy for a fixed number of outcomes.

If $P$ is the true distribution and $Q$ is the model’s distribution, how much does it cost to encode data from $P$ using $Q$? This question leads to **cross-entropy**.

---

[Matter and Mind · Lesson 02 on YouTube](https://www.youtube.com/watch?v=MrsEyYK2e7U)

[[01_Information_And_Surprisal|← Information and Surprisal]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[03_Cross_Entropy|Cross-Entropy →]]
