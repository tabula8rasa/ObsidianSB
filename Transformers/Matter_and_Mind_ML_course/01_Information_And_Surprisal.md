---
title: Lesson 01 — Information and Surprisal
aliases:
  - What Is Information?
  - Self-Information
tags:
  - information-theory
---

# Lesson 01 — Information and Surprisal

**Surprisal** measures how much information you gain when you observe an event. It depends on how unlikely the event was, regardless of what the message means.

For an event $x$ with probability $p(x)$, the information in bits is

$$
\boxed{I(x)=-\log_2 p(x)}
$$

The less likely the event, the more you learn when it happens.

## One bit from a fair coin

A fair coin has two equally likely outcomes. The probability of heads is

$$
p(\text{heads})=\frac12
$$

Learning that the coin landed heads up gives you one bit of information.

$$
I(\text{heads})=-\log_2\frac12=1\text{ bit}
$$

One bit resolves a choice between two equally likely alternatives. More generally, identifying one of $N$ equally likely outcomes gives

$$
I=\log_2 N
$$

```text
2 outcomes → 1 bit
4 outcomes → 2 bits
8 outcomes → 3 bits
```

## Why use a logarithm?

Consider two independent events, such as getting heads on the first toss and tails on the second. Their joint probability is the product of their probabilities.

$$
p(A,B)=p(A)p(B)
$$

The information from the two observations should add up.

$$
I(A,B)=I(A)+I(B)
$$

A logarithm turns the product into exactly the sum we need.

$$
-\log[p(A)p(B)]=-\log p(A)-\log p(B)
$$

## How much more does a rare event tell us?

Compare two events with different probabilities.

$$
p(A)=0.5,\qquad p(B)=0.01
$$

Their information contents in bits are

$$
I(A)=1
$$

$$
I(B)\approx 6.64
$$

Event $B$ is much more surprising, so observing it conveys more information.

## Data length and uncertainty

A long message can carry very little information. Consider this string.

```text
000000000000000000000000
```

If the source reliably emits zeros, each new character is easy to predict. What matters is how much uncertainty the observation removes.

## Practice

How much information do you gain by learning the exact result of two independent fair coin tosses?

**Check.** There are four equally likely pairs. Identifying one takes two bits, one per toss.

## Key takeaways

$$
\boxed{I(x)=-\log_2 p(x)}
$$

- Lower probability means more information.
- An event with probability 1 gives zero bits of new information.
- The logarithm makes information additive for independent events.

So far we have measured the information in a single outcome. How much information does a random source produce on average? **Shannon entropy** answers that question.

---

[Matter and Mind · Lesson 01 on YouTube](https://www.youtube.com/watch?v=h94ZeP3wcqQ)

[[00_Matter_And_Mind_ML_Index|Course index]] · [[02_Shannon_Entropy|Shannon Entropy →]]
