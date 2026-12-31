---
title: "Lesson 1. Software Architecture Fundamentals"
aliases:
  - "Introduction to Software Architecture"
tags:
  - software-architecture
---

# Lesson 1. Software Architecture Fundamentals

**Software architecture** is the set of decisions that shape how a system is organized. Learn to identify which requirements drive those decisions and how to check whether the code still follows them as the system evolves.

Imagine a reporting tool that reads records, filters them, and writes a report. If a second application needs the same filters, the team must decide whether to share a library or run a separate service. That choice affects who can deploy changes and what happens when a dependency fails.

## Why make decisions early?

Before writing code, a team can break the work into tasks, estimate the schedule and cost, and assess properties such as performance and reliability. These decisions evolve throughout the software life cycle.

A small tool may be easy to write directly. At millions of lines of code, developers need a shared understanding of how the pieces fit together. The lecture suggests that architecture becomes critical above **10,000 lines** and that good design can cut coding costs by a factor of **6 to 10**. Treat these figures as lecture estimates. They give no universal threshold or guaranteed savings.

## From a program to a system

The lecture compares three stages of development. Each cost estimate uses the original program as its baseline.

| Stage | What the team delivers | Relative cost |
| --- | --- | --- |
| Program | Code that works on the author's machine. Customers rarely pay for it in this form. | 1× |
| Software product | A tested, documented, supported program that other users can run. | 3× |
| Integrated software product | A product that also works as part of a larger system. | 9× |

Architecture matters especially at the third stage. Once several applications depend on the reporting tool, changing the report format can break a downstream application even when the tool itself works correctly.

## What an architect does

An architect analyzes requirements, selects designs, and reviews the implementation against those decisions. **Communication** is central to the role. The architect helps customers and developers understand how technical choices affect each other’s goals.

The lecture describes the architect as a technical generalist who can weigh the strengths and limitations of technologies such as Java, C++, and their libraries without mastering every detail. It recommends building on development experience and continuing to read code so that architectural reviews reflect what the team actually ships.

## Which requirements shape the design?

| Input | Question | Reporting tool example |
| --- | --- | --- |
| Functional requirement | What must the system do? | Filter records and generate a report. |
| Nonfunctional requirement | What level of security, scalability, or usability must it deliver? | Keep each customer's records private as usage grows. |
| Constraint | What limits the budget, schedule, or technology choices? | Use the team's existing Java stack. |

In the lecture's examples, functional requirements have the least influence on the architecture. Quality requirements and constraints narrow the options most. They can also conflict. Optimizing a filter for speed may make the code harder to read and maintain.

## Architectural views and styles

Different **views** answer different questions about the same system. A static view shows modules and their dependencies. A dynamic view shows how they interact at runtime. For the reporting tool, a static view can show which applications import the filter library. A dynamic view can trace one record from input to output.

An **architectural style** is a recurring way to organize a system. A layered architecture groups responsibilities into layers. A pipes-and-filters architecture passes data through successive processing steps, as in the reporting tool.

Several styles can fit the same problem. Team experience, personal preferences, and trends also influence the choice. The changing popularity of monoliths and microservices illustrates how those preferences shift.

## How architecture erodes

The **prescribed architecture** records the intended design. The **actual architecture** consists of the dependencies and interactions in the code. Quick fixes and workarounds can cause the two to drift apart. When changes undermine the original design constraints, the architecture erodes.

The lecture cites Hadoop as an example. It describes the dependencies in the code as tens of times more complex and tangled than the official diagrams suggested. In the extreme, a system becomes a **Big Ball of Mud**, with so few clear boundaries that the documentation no longer helps developers predict the effects of a change.

## Practice

The reporting tool should send every record through the privacy filter before the writer receives it. A developer adds a shortcut that sends large batches straight from the reader to the writer. Sketch the two runtime paths and identify the decision the shortcut undermines.

> [!question]- Check your answer
> The intended path is `reader → privacy filter → writer`. The shortcut `reader → writer` bypasses the privacy check. Reviewing that dependency reveals a risk to customer data even if both paths produce a valid report. Keeping such decisions visible helps the team manage complexity beyond a single release.

---

[[00_Software_Architecture_Index|Course index]] · [[02_Software_Architecture_Decomposition_And_Object_Oriented_Design|Next lesson]]
