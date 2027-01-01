---
title: Lesson 08 — Logistic Regression
aliases:
  - Logistic Regression
  - Predicting Probabilities with Logistic Regression
tags:
  - logistic-regression
---

# Lesson 08 — Logistic Regression

**Logistic regression** estimates the probability that an input belongs to the positive class. Follow the calculation from a linear score to a probability, a class prediction, and a training loss.

## From a score to a probability

In binary classification, the target has two possible values.

$$
y\in\{0,1\}
$$

For example, a spam filter can assign label 1 to spam and label 0 to ordinary mail. Given the message features $x$, weights $w$, and bias $b$, the model computes a linear score.

$$
z=w^Tx+b
$$

The sigmoid function converts that score into a probability.

$$
\boxed{
\sigma(z)=\frac{1}{1+e^{-z}}
}
$$

Combining the two steps gives the probability of the positive class.

$$
\boxed{
p(y=1|x)=\sigma(w^Tx+b)
}
$$

### Why linear regression alone is insufficient

A linear function can return values such as

$$
-100,\;3.7,\;250
$$

A probability must satisfy

$$
0\le p\le1
$$

The sigmoid maps the entire real line into the interval $(0,1)$.

### What the logit means

The score before the sigmoid is called the **logit**.

$$
z=w^Tx+b
$$

Writing $p$ for the predicted probability of class 1 gives

$$
\log\frac{p}{1-p}=z
$$

The log-odds depend linearly on the features. The probability follows a sigmoid curve.

## Choosing a threshold

A common decision rule uses a threshold of 0.5.

$$
\hat y=
\begin{cases}
1,&p\ge0.5\\
0,&p<0.5
\end{cases}
$$

The application determines the threshold. A spam filter might require a higher probability before moving a message out of the inbox.

## Binary cross-entropy

The **binary cross-entropy (BCE)** loss for one example is

$$
\boxed{
L=
-[y\log p+(1-y)\log(1-p)]
}
$$

This loss follows from the Bernoulli likelihood.

$$
p(y|x)=p^y(1-p)^{1-y}
$$

Taking the negative logarithm gives exactly the BCE loss.

### The training sequence

```text
x
↓
z = wᵀx + b
↓
sigmoid
↓
probability p
↓
binary cross-entropy
↓
gradient
↓
gradient descent
```

## The decision boundary

At the 0.5 threshold, the boundary occurs where the score is zero.

$$
\sigma(z)=0.5
\iff z=0
$$

Substituting the linear score gives

$$
w^Tx+b=0
$$

The boundary is linear in the original features, which makes logistic regression a linear classifier.

## The gradient with respect to the logit

Pairing the sigmoid with BCE gives a particularly simple derivative when the loss uses natural logarithms.

$$
\boxed{
\frac{\partial L}{\partial z}=p-y
}
$$

For a message labeled as spam, a predicted probability of 0.8 gives a derivative of −0.2. Increasing the logit would reduce the loss for that message.

## Limitations

A single logistic regression model on the original inputs cannot solve exclusive OR (XOR) or other problems that require a nonlinear decision boundary. Lesson 12 shows how [[12_Multilayer_Perceptron_And_Activation_Functions|hidden layers and nonlinear activation functions]] let a network learn more complex boundaries.

## Practice

The filter assigns a spam probability of 0.8 to an ordinary message. Which class does it predict at thresholds of 0.5 and 0.9? What is the loss derivative with respect to the logit?

**Check.** The filter predicts spam at 0.5 and ordinary mail at 0.9. The true label is 0, so the derivative is 0.8 in both cases. Changing the decision threshold leaves the training loss unchanged.

## Key takeaways

Compute the score, convert it to a probability, and evaluate the loss.

$$
z=w^Tx+b
$$

$$
p=\sigma(z)
$$

$$
L=-[y\log p+(1-y)\log(1-p)]
$$

Logistic regression brings three ideas together. Maximum likelihood estimation (MLE) gives the training objective, binary cross-entropy expresses it as a loss, and gradient descent adjusts the parameters.

---

[Matter and Mind · Lesson 08 on YouTube](https://www.youtube.com/watch?v=s9GGAjS7MUw)

[[07_Gradient_Descent|← Gradient Descent]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[09_Backpropagation|Backpropagation →]]
