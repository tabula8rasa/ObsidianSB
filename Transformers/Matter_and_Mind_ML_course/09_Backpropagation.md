---
title: Lesson 09 — Backpropagation
aliases:
  - Backpropagation of Errors
  - Backprop
tags:
  - backpropagation
  - gradients
---

# Lesson 09 — Backpropagation

**Backpropagation** uses the chain rule to compute the gradients that gradient descent needs. The optimizer uses those gradients to update the weights.

For each parameter $\theta_i$, we need the partial derivative of the loss $L$ with respect to that parameter.

$$
\frac{\partial L}{\partial\theta_i}
$$

## Trace a prediction through a computational graph

A computational graph breaks a function into elementary operations. Suppose a model uses a weight $w$ and a bias $b$ to predict a target $y$ from an input $x$. Its squared error is

$$
L=(wx+b-y)^2
$$

Each operation in the graph produces an intermediate value. Here $a$ is the product, $z$ is the prediction, and $e$ is the prediction error.

```text
w ─┐
   × → a ─┐
x ─┘      + → z ─┐
b ────────┘      - → e → square → L
y ───────────────┘
```

### Forward pass

Evaluate the graph from left to right and save the intermediate values needed for differentiation.

```text
input → prediction → loss
```

### Backward pass

Work from right to left to find how sensitive the loss is to each parameter.

```text
loss → local derivatives → parameter gradients
```

Start with the derivative of the loss with respect to itself.

$$
\frac{\partial L}{\partial L}=1
$$

## Apply the chain rule

Consider two functions in sequence.

$$
y=f(u),\qquad u=g(x)
$$

The **chain rule** gives the derivative of the composite function.

$$
\boxed{
\frac{dy}{dx}
=
\frac{dy}{du}
\frac{du}{dx}
}
$$

For a longer chain, multiply the local derivatives along the entire path.

### Worked example

Set the target in the graph to zero. This simplifies the forward pass to three operations.

$$
a=wx
$$

$$
z=a+b
$$

$$
L=z^2
$$

Trace the path back to the weight, starting with the square.

$$
\frac{\partial L}{\partial z}=2z
$$

$$
\frac{\partial z}{\partial a}=1
$$

$$
\frac{\partial a}{\partial w}=x
$$

Multiplying these three derivatives gives the gradient with respect to the weight.

$$
\boxed{
\frac{\partial L}{\partial w}=2zx
}
$$

## Reuse derivatives across branches

Both the weight and the bias affect the loss through the prediction. Backpropagation computes the derivative at the prediction once and reuses it for both parameters. This reuse of intermediate results is a form of dynamic programming on the computational graph.

When a variable affects the loss through several branches, **add the contributions** from all paths $k$.

$$
\frac{\partial L}{\partial x}
=
\sum_k
\left(
\frac{\partial L}{\partial x}
\right)_k
$$

## Pass gradients through a neural network layer

A layer first applies a weight matrix and a bias, then applies an activation function element by element. Here $a$ denotes the activation output.

$$
z=Wx+b
$$

$$
a=f(z)
$$

The next layer supplies the upstream gradient.

$$
\frac{\partial L}{\partial a}
$$

Multiply it element by element ($\odot$) by the activation derivative.

$$
\frac{\partial L}{\partial z}
=
\frac{\partial L}{\partial a}
\odot f'(z)
$$

Use this result to compute the gradients with respect to the weight matrix $W$, the bias $b$, and the input $x$. Pass the gradient with respect to $x$ back to the preceding layer.

## Backpropagation and the optimizer

Backpropagation computes the gradient of the loss with respect to the parameters.

```text
Loss
↓
∇θL
```

An optimizer such as gradient descent then updates the parameters using a learning rate η.

```text
∇θL
↓
θ ← θ - η∇θL
```

## Practice

Use the zero-target example with `w = 2`, `x = 3`, and `b = 1`. Find the loss and its derivative with respect to the weight.

**Check.** The prediction is 7, so the loss is 49. The derivative of the square is 14 at this prediction. Multiplying by the input gives a weight gradient of 42.

## Key takeaways

1. The forward pass computes values.
2. The backward pass computes derivatives.
3. The chain rule connects local derivatives along each path.
4. Shared parts of the graph reuse intermediate results.
5. This efficiency makes training deep networks computationally feasible.

---

[Matter and Mind · Lesson 09 on YouTube](https://www.youtube.com/watch?v=R28E0AEy6hc)

[[08_Logistic_Regression|← Logistic Regression]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[10_Softmax_And_Temperature|Softmax and Temperature →]]
