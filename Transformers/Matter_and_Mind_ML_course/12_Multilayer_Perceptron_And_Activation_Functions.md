---
title: Lesson 12 — The Multilayer Perceptron and Activation Functions
aliases:
  - MLPs, ReLU and GELU
tags:
  - mlp
  - relu
  - gelu
  - activation-functions
---

# Lesson 12 — The Multilayer Perceptron and Activation Functions

A **multilayer perceptron (MLP)** uses nonlinear activation functions to learn patterns that a single linear layer cannot represent. To see why the activation matters, consider three linear layers in a row.

$$
W_3(W_2(W_1x))
=
Wx
$$

Multiplying the three weight matrices gives a single matrix $W$. Adding more linear layers alone does nothing to expand the class of functions the network can represent. With biases, the same argument gives a single affine map.

## From a neuron to an MLP

A neuron takes the dot product of its weight vector $w$ and input $x$, then adds a bias $b$.

$$
z=w^Tx+b
$$

The activation function $f$ turns this score into the neuron's output.

$$
a=f(z)
$$

In an MLP with two hidden layers, each layer passes its activations to the next. The matrices $W_i$ and vectors $b_i$ contain the weights and biases of layer $i$.

$$
h_1=f(W_1x+b_1)
$$

$$
h_2=f(W_2h_1+b_2)
$$

$$
y=W_3h_2+b_3
$$

```text
Input
 ↓
Linear layer
 ↓
Activation
 ↓
Linear layer
 ↓
Activation
 ↓
Output layer
```

## Why a straight line cannot solve XOR

Exclusive OR (XOR) returns 1 for inputs (0, 1) and (1, 0), and 0 for (0, 0) and (1, 1). Plot the four points. Each class occupies opposite corners of a square, so no single straight line separates them.

Nonlinear hidden layers can transform the features so that a simple boundary separates the classes in the new space. This is a central idea in deep learning. Each layer builds a representation that can make the task easier for the next layer.

## Two common activation functions

### Rectified linear unit (ReLU)

$$
\boxed{
ReLU(x)=\max(0,x)
}
$$

The two branches make the threshold explicit.

$$
ReLU(x)=
\begin{cases}
0,&x<0\\
x,&x\ge0
\end{cases}
$$

ReLU is simple and cheap to compute. On the positive side, it never saturates. The slope stays at 1.

On the negative side, the gradient is zero. If a neuron receives only negative pre-activations across the training examples, it can stop learning for a long time. This is the **dying ReLU** problem.

### Gaussian error linear unit (GELU)

$$
\boxed{
GELU(x)=x\Phi(x)
}
$$

Here $\Phi(x)$ is the cumulative distribution function of the standard normal distribution. GELU smoothly attenuates negative inputs and is common in Transformers.

```text
ReLU → hard threshold
GELU → smooth scaling
```

ReLU is piecewise linear. GELU gives the network a smoother response around zero.

## What universal approximation guarantees

With a suitable nonlinear activation and enough neurons, a network can approximate continuous functions on a compact domain to arbitrary accuracy. This result concerns **expressive power**. It gives no guarantee that the network will be small, easy to train, or able to generalize to new data.

## The MLP inside a Transformer

```text
Attention → combines information across tokens
MLP       → transforms each token representation separately
```

A typical MLP sublayer applies two learned projections with a nonlinear activation between them.

$$
x\rightarrow W_1\rightarrow GELU\rightarrow W_2
$$

See [[14_Transformer_Architecture|how the two sublayers fit into a Transformer block]].

## Practice

Apply ReLU and GELU to an input of $-1$. Which activation gives exactly zero?

**Check.** ReLU gives zero. GELU multiplies $-1$ by $\Phi(-1)\approx 0.159$, so its output is about $-0.159$.

## Key takeaways

$$
\boxed{h=f(Wx+b)}
$$

- Without a nonlinear activation, a stack of linear layers remains linear.
- ReLU uses a simple piecewise linear rule. GELU scales inputs smoothly.
- The MLP supplies a basic nonlinear building block for deep networks, including Transformers.

---

[Matter and Mind · Lesson 12 on YouTube](https://www.youtube.com/watch?v=bVFcZ9uP0og)

[[11_Embeddings|← Embeddings]] · [[00_Matter_And_Mind_ML_Index|Course index]] · [[13_Self_Attention|Self-Attention in Large Language Models →]]
