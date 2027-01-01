---
title: Lesson 07 — Gradient Descent
aliases:
  - Gradient Descent
  - Gradient Descent in Machine Learning
tags:
  - gradient-descent
  - optimization
---

# Lesson 07 — Gradient Descent

**Gradient descent** repeatedly adjusts model parameters to reduce a chosen loss. In this lesson, follow one update and see how the learning rate controls the size of the step.

## The update rule

Suppose the loss function

$$
J(\theta)
$$

depends on a vector of parameters

$$
\theta=(\theta_1,\dots,\theta_n)
$$

We want to find the parameters that minimize $J$. At each step $t$, gradient descent applies the same rule.

$$
\boxed{
\theta_{t+1}
=
\theta_t
-
\eta\nabla J(\theta_t)
}
$$

- $\nabla J$ is the gradient of the loss.
- $\eta$ is the learning rate.

For example, suppose a single weight starts at 3, the loss has slope 4, and the learning rate is 0.1. The update subtracts 0.4 from the weight, bringing it to 2.6.

## Why subtract the gradient?

### One parameter

For a single weight $w$, the derivative

$$
\frac{dJ}{dw}
$$

measures the local slope. A positive derivative means the function rises to the right. To reduce $J$, take a small step to the left, as in the example above.

### Many parameters

The gradient collects the partial derivatives with respect to all parameters.

$$
\nabla J(\theta)
=
\begin{bmatrix}
\frac{\partial J}{\partial\theta_1}\\
\vdots\\
\frac{\partial J}{\partial\theta_n}
\end{bmatrix}
$$

A nonzero gradient points in the direction of steepest local increase under Euclidean distance. The opposite direction,

$$
-\nabla J
$$

gives the steepest local decrease.

Imagine standing on a hillside and taking small steps downhill.

```text
Coordinates → model parameters
Elevation   → loss
```

## Choosing a learning rate

| Learning rate | What you may observe |
| --- | --- |
| Too small | Training is usually stable, but the loss decreases very slowly. |
| Too large | Updates can overshoot the minimum, oscillate across it, or cause the loss to diverge. |

## One training cycle

```text
1. Select training data.
2. Make a prediction.
3. Compute the loss.
4. Compute the gradient.
5. Update the parameters.
6. Repeat.
```

For input $x$, run the model to obtain its prediction.

$$
\hat y=f_\theta(x)
$$

Compare the prediction with the target $y$.

$$
L=L(y,\hat y)
$$

Compute the loss gradient with respect to the parameters.

$$
g=\nabla_\theta L
$$

Use that gradient to update the parameters.

$$
\theta\leftarrow\theta-\eta g
$$

## Batch, stochastic, and mini-batch updates

If the objective averages the individual losses $L_i$ over $N$ examples, **batch gradient descent** uses the full gradient.

$$
\nabla J
=
\frac1N
\sum_{i=1}^N\nabla L_i
$$

**Stochastic gradient descent (SGD)** in its simplest form uses one randomly chosen example per update. For large datasets, a common approach is to average gradients over a small group of examples called a **mini-batch**.

```text
Dataset
  ↓
Mini-batch
  ↓
Forward pass
  ↓
Loss
  ↓
Gradient
  ↓
Update
```

## Local minima and saddle points

A loss surface can contain local minima, saddle points, plateaus, and narrow valleys. Gradient descent uses local information, so it cannot guarantee a global minimum for every function.

## Where does the gradient come from?

For a short formula, we can work out the derivative by hand. A network with millions of parameters requires an efficient, automatic method. Lesson 09 explains how [[09_Backpropagation|backpropagation]] computes these derivatives.

## Practice

Start again at weight 3 with learning rate 0.1. What happens if the slope is −4?

**Check.** Subtracting a negative step increases the weight by 0.4, bringing it to 3.4.

## Key takeaway

Once you choose a loss function, gradient descent searches for a minimum by repeating this update.

$$
\boxed{
\theta_{t+1}
=
\theta_t-\eta\nabla J(\theta_t)
}
$$

---

[Matter and Mind · Lesson 07 on YouTube](https://www.youtube.com/watch?v=j6Kho_zaYgM)

[[06_Maximum_Likelihood_Estimation|← Maximum Likelihood Estimation]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[08_Logistic_Regression|Logistic Regression →]]
