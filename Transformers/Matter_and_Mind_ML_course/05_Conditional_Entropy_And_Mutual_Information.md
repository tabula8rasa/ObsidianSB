---
title: Lesson 05 — Conditional Entropy and Mutual Information
aliases:
  - Conditional Entropy and Mutual Information
tags:
  - mutual-information
  - conditional-entropy
---

# Lesson 05 — Conditional Entropy and Mutual Information

For two discrete random variables $X$ and $Y$, **conditional entropy** measures how much uncertainty about $X$ remains on average after observing $Y$. **Mutual information** measures how much uncertainty that observation removes.

Imagine tossing a fair coin. Seeing a perfect copy of the result removes one bit of uncertainty. Seeing the result of an independent toss removes none.

## Joint entropy

Joint entropy measures uncertainty about the pair. Here $p(x,y)$ is the probability of observing the two values together.

$$
H(X,Y)
=
-\sum_{x,y}p(x,y)\log p(x,y)
$$

The chain rule splits this uncertainty into the uncertainty about the first observation and what remains to learn about the other.

$$
\boxed{
H(X,Y)=H(Y)+H(X|Y)
}
$$

## Conditional entropy

Average the surprise of each conditional outcome over the joint distribution.

$$
\boxed{
H(X|Y)
=
-\sum_{x,y}p(x,y)\log p(x|y)
}
$$

Rearranging the chain rule gives the same quantity.

$$
H(X|Y)=H(X,Y)-H(Y)
$$

How much uncertainty about $X$ remains after observing $Y$? Consider the two extremes.

- If $Y$ completely determines $X$, the copy tells us the exact result.

$$
H(X|Y)=0
$$

- If $X$ and $Y$ are independent, the second toss tells us nothing about the first.

$$
H(X|Y)=H(X)
$$

## Mutual information

Subtract the remaining uncertainty from the original uncertainty.

$$
\boxed{
I(X;Y)=H(X)-H(X|Y)
}
$$

Swapping the variables gives the same reduction on average.

$$
I(X;Y)=H(Y)-H(Y|X)
$$

The joint entropy makes this symmetry explicit.

$$
\boxed{
I(X;Y)=H(X)+H(Y)-H(X,Y)
}
$$

## How mutual information measures dependence

The Kullback–Leibler (KL) divergence compares the actual joint distribution with the distribution we would expect under independence.

$$
\boxed{
I(X;Y)
=
D_{KL}(p(x,y)\|p(x)p(y))
}
$$

For independent variables, the two distributions coincide.

$$
p(x,y)=p(x)p(y)
$$

Their divergence vanishes, so

$$
I(X;Y)=0
$$

Pearson correlation measures linear association. Mutual information can also detect nonlinear statistical relationships.

## Applications in machine learning

### Feature selection

A large value of

$$
I(X_j;Y)
$$

means that observing feature $X_j$ reveals a great deal about the target variable.

### Decision trees

For a split with branch variable $X$ and target $Y$, the information gain is

$$
IG=H(Y)-H(Y|X)
$$

This is the mutual information between the branch and the target.

## Practice

A fair coin is hidden. A noisy report leaves 0.3 bits of uncertainty about the result on average. How much information does the report provide?

**Check.** The toss starts with one bit of uncertainty. Subtracting 0.3 bits leaves a gain of 0.7 bits.

## Key takeaways

Conditional entropy measures what remains unknown.

$$
\boxed{H(X|Y)=H(X,Y)-H(Y)}
$$

Mutual information measures how much uncertainty the other variable removes.

$$
\boxed{I(X;Y)=H(X)-H(X|Y)}
$$

It also measures how far the joint distribution departs from independence.

$$
\boxed{I(X;Y)=D_{KL}(p(x,y)\|p(x)p(y))}
$$

---

[Matter and Mind · Lesson 05 on YouTube](https://www.youtube.com/watch?v=tcuf9RcLIdA)

[[04_KL_Divergence|← KL Divergence]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[06_Maximum_Likelihood_Estimation|Maximum Likelihood Estimation →]]
