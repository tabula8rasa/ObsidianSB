---
title: "Lesson 4. Modeling and Analysis"
aliases:
  - "Requirements Analysis and Modeling"
tags:
  - software-architecture
  - requirements
  - uml
  - bpmn
---

# Lesson 4. Modeling and Analysis

Learn to choose a model by the question you need to answer. In an online store, a use case describes what a shopper wants to accomplish, while a process model shows how the store handles a declined payment.

## Lecture notes

### Requirements analysis

Requirements help the team understand the problem, agree on a shared vision with the customer, define the system boundary, and plan the work.

### Modeling requirements

| Question | Model | What to show |
| --- | --- | --- |
| Who uses the system and why? | Use case diagram | Actors, their goals, and relationships between use cases |
| What crosses the system boundary? | IDEF0 (Integration Definition for Function Modeling) context diagram | A single box with inputs such as materials on the left, controls above, mechanisms below, and outputs on the right |
| Which combinations of features are valid? | Feature diagram | A tree of mandatory and optional features, with groups allowing one or more choices (`OR`) or exactly one (`XOR`) |
| How do we know a requirement is met? | Systems Modeling Language (SysML) requirements diagram | Explicit links from requirements to the components that satisfy them and the test cases that verify them |

An **actor** represents a user role or an external system. A use case can incorporate shared behavior through `include`. An extending use case can add behavior at specified extension points through `extend`. Generalization lets a specialized use case inherit behavior from a more general one. Accompany the diagram with a written scenario covering the main steps and exceptions.

Feature diagrams are particularly useful for product lines and for configuring robots that use the Robot Operating System (ROS).

### Modeling processes

A Unified Modeling Language (UML) **activity diagram** resembles a flowchart. Its execution rules draw on Petri nets. A fork starts parallel flows and a join synchronizes them. A decision selects a branch and a merge brings alternative paths back together. Partitions, often drawn as swimlanes, show who performs each action.

**Business Process Model and Notation (BPMN)** represents participants as pools and divides work within a pool into lanes. Dashed arrows show messages exchanged between participants. An orchestration shows how one participant coordinates its activities. A choreography focuses on interactions between participants, while a conversation diagram groups related message exchanges.

### Modeling data and deployment

- An **entity–relationship (ER) diagram** describes a database through entities, attributes, and relationships. An order can have several line items.
- A **deployment diagram** shows which artifacts, such as compiled binaries, run on which physical nodes, such as servers.

## Additional commentary

### Why requirements matter

A mistake in the requirements can cost more to fix than a coding error because it can affect the entire architecture. Before designing the system, clarify its boundary, user roles, scenario goals, and constraints imposed by the business domain.

**Functional requirements** specify what the system must do, such as creating an order. **Nonfunctional requirements** specify qualities such as performance, security, reliability, and usability. A response time target makes a performance requirement measurable.

### A shopper places an order

Name a use case after a user goal. “Place an order,” “Generate a report,” and “Register a customer” all describe observable outcomes. “Call the save method” and “Update the data transfer object (DTO)” describe implementation steps.

For the **Place an order** use case, the primary actor is the shopper.

1. The shopper adds items to the cart.
2. The store calculates the total.
3. The shopper enters a delivery address and selects a payment method.
4. The store creates the order.
5. The shopper receives confirmation.

Document what happens if an item sells out, the payment provider declines the payment, or the address fails validation. These exceptions can change the process even when the shopper’s goal stays the same.

### Features of a mobile banking app

A feature tree lets the team distinguish required capabilities from optional ones. This example leaves three features unclassified.

```text
Mobile banking app
├── Authentication (mandatory)
│   └── Biometric sign-in (optional)
├── Transaction history
├── Transfers
└── Push notifications
```

Every configuration must support authentication. A configuration without biometric sign-in needs another way to authenticate users.

### Choosing a diagram

Requirements define what the team is designing. Use a use case for a user goal, an activity diagram or BPMN for a process, an ER diagram for stored data, and a deployment diagram for infrastructure.

## Practice

Sketch the checkout activity diagram. Assume the store creates an order only after payment approval. Add a branch for a declined payment and let the shopper choose another payment method.

> [!question]- Check your answer
> Trace a decline followed by an approval. The flow should visit payment selection twice, create exactly one order, and send one confirmation.

---

[[03_Software_Architecture_UML_Modeling|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[05_Software_Architecture_Behavior_Modeling|Next lesson]]
