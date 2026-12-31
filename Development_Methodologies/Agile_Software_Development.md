---
title: Agile Software Development
aliases:
  - Agile Approaches to Software Development
tags:
  - agile
  - scrum
  - kanban
  - scrumban
---

# Agile Software Development

**Agile** is a set of principles for building software in small, usable increments. Teams show working software to users, learn from their feedback, and adjust priorities.

Imagine a team building a product catalog. It adds search by product name, then learns that users struggle with typos. Adding search is **incremental** development because it gives users a new capability. Improving how search handles typos is **iterative** development because it refines an existing capability.

## How feedback shapes the plan

1. Choose a result that users value.
2. Build a working version and show it to users.
3. Collect feedback and revise priorities. For the catalog team, fixing missed matches may now take priority over adding filters.

![[Pasted image 20260723122657.png|800]]

Short feedback cycles help teams test ideas and catch errors early. They also require customer involvement and team discipline. As priorities shift, fixing both the entire scope and the budget in advance becomes harder.

The **Agile Manifesto** expresses the four values behind these decisions.

- **Individuals and interactions** over processes and tools.
- **Working software** over comprehensive documentation.
- **Customer collaboration** over contract negotiation.
- **Responding to change** over following a plan.

## Choosing between Scrum, Kanban, and Scrumban

Agile leaves teams free to choose how to organize their work. A useful starting point is how often urgent requests interrupt planned work.

| Decision | Scrum | Kanban | Scrumban |
| --- | --- | --- | --- |
| How does work move? | Fixed-length Sprints | Continuous flow | Continuous flow with regular reviews |
| Who defines roles and events? | The framework specifies them | No prescribed roles or events | The team chooses which to keep |
| Are work in progress (WIP) limits used? | Optional | Central to the method | Yes |
| When does planning happen? | Every Sprint | As needed | Regularly or when the queue runs low |
| Where does it fit best? | Product development with a clear goal | Support, incidents, and small requests | Feature development alongside urgent fixes |

## Scrum

**Scrum** organizes product development into fixed-length **Sprints** of one month or less. Frequent, unexpected requests can make it hard to stay focused on a Sprint Goal.

![[Pasted image 20260723122945.png|700]]

### Who is accountable for what?

- The **Product Owner** is accountable for product value, sets priorities, and orders the Product Backlog.
- The **Scrum Master** helps the team apply Scrum and remove obstacles. The role carries no managerial authority over the team.
- **Developers** include everyone who creates the usable result. They plan their own work and take responsibility for quality.

### What does the team plan and deliver?

| Artifact | Contents | Commitment |
| --- | --- | --- |
| Product Backlog | Ordered list of work on the product | **Product Goal** defines the outcome the team is working toward. |
| Sprint Backlog | Sprint Goal, selected items, and a plan for delivering them | **Sprint Goal** explains why this Sprint matters. |
| Increment | A usable addition to the product | **Definition of Done (DoD)** sets the quality standards every Increment must meet. |

### How a Sprint unfolds

Throughout development, the team clarifies, splits, and estimates Product Backlog items. This ongoing activity is called **backlog refinement**. It has no prescribed Scrum event of its own.

1. **Sprint Planning** brings the team together to agree on why the Sprint matters, what it can deliver, and how to do the work. The team establishes the Sprint Goal and builds the Sprint Backlog.
2. **During the Sprint**, Developers build the Increment. Each working day, they use the 15-minute **Daily Scrum** to check progress toward the Sprint Goal and adjust their plan.
3. **Sprint Review** gives the team and stakeholders a chance to inspect the Increment together and reconsider priorities.
4. **Sprint Retrospective** closes the Sprint. The team decides how to improve its way of working. The next Sprint starts immediately.

### How to describe and measure work

A **user story** connects a request to its purpose. The usual template is “As a **[role]**, I want **[action]** so that **[benefit]**.”

> As a shopper, I want to search by product name so that I can find an item without browsing the entire catalog.

**Acceptance criteria** describe what a specific feature must do. For example, searching for an exact product name must return that product. The **Definition of Done** applies across features and sets the shared quality standard.

| Question | Measure or chart |
| --- | --- |
| How complex and uncertain is this item compared with others? | **Story points** express a relative estimate. They have no fixed conversion to hours. |
| How much did the team finish in a Sprint? | **Velocity** counts completed work, often in story points. |
| How much work remains? | A **burndown chart** tracks remaining work over time. |
| Did the team finish more work, or did the scope change? | A **burnup chart** shows completed work alongside total scope. |

## Kanban

**Kanban** makes work visible and limits work in progress to reduce delays. Teams can use it without Sprints or special roles.

```text
Backlog → Ready → Development → Review → Testing → Done
```

### How work moves across the board

A **WIP limit** caps the number of items in a stage. If `Review` has a limit of two and both slots are full, the team helps finish a review before moving another item into that stage.

This is a **pull system**. The next stage takes work when it has capacity. In a **push system**, new items can arrive regardless of the receiving team's workload.

Make the rules for moving, completing, and handling blocked items explicit. Regularly inspect queues, bottlenecks, and items sent back for rework, then adjust the process. Without WIP limits and shared rules, the board can become a simple task list.

### Which request should move next?

| Class of service | When to use it |
| --- | --- |
| `Standard` | Routine work |
| `Expedite` | Critical requests that need immediate attention |
| `Fixed Date` | Work that must finish by a particular date |
| `Intangible` | Preventive work that reduces future risks |

### Where does time go?

| Measure | What it tells the team |
| --- | --- |
| **Lead time** | How long the requester waits from submission to completion |
| **Cycle time** | How long an item takes from the start of work to completion |
| **Throughput** | How many items the team completes per period |
| **WIP** | How many items are currently in progress |
| **Cumulative flow diagram** | How items are distributed across stages over time. A growing queue can reveal a bottleneck. |

If a search fix waits three days before work starts and takes two more days to finish, its lead time is five days and its cycle time is two. The difference shows how much time the request spent waiting to start.

## Scrumban

**Scrumban** combines Scrum goals, a backlog, reviews, and retrospectives with Kanban's continuous flow, WIP limits, and pull system. There is no single mandatory standard.

A team that develops catalog features and handles urgent search bugs could use this routine.

1. Keep a queue of items in `Ready`.
2. Pull the next item when capacity becomes available.
3. Replenish the queue when it reaches the **reorder point**, the threshold the team sets for adding more items.
4. Hold regular reviews to reconsider priorities and retrospectives to improve the process.

## Other approaches and practices

### Organizing development

| Approach | Main idea |
| --- | --- |
| Extreme Programming (XP) | Use pair programming, test-driven development, refactoring, and frequent integration to maintain engineering discipline. |
| Lean | Eliminate waste so useful changes reach users sooner. |
| Feature-Driven Development (FDD) | Organize development around small features. |
| Dynamic Systems Development Method (DSDM) | Set fixed time limits and use MoSCoW priorities (Must have, Should have, Could have, Won't have this time). |
| Crystal | Adapt the process to the team. |

### Defining expected behavior

Teams can use these engineering practices within different management frameworks.

- **Test-driven development (TDD)** follows `Red → Green → Refactor`. Write a failing test, make it pass, then improve the code.
- **Behavior-driven development (BDD)** describes behavior through `Given → When → Then`. State the starting conditions, the action, and the expected result.
- **Acceptance test-driven development (ATDD)** defines acceptance criteria and tests before implementation.

### Testing product ideas

**Dual-Track Agile** runs two activities in parallel. In **Discovery**, the team investigates user needs. In **Delivery**, it builds solutions. **Lean Startup** uses the `Build → Measure → Learn` cycle to test hypotheses.

## Coordinating multiple teams

When several teams work on the same product, they need to coordinate dependencies, architecture, and releases.

| Approach | How teams coordinate |
| --- | --- |
| Scaled Agile Framework (SAFe) | Align planning across multiple levels. |
| Large-Scale Scrum (LeSS) | Share one Product Backlog and keep additional roles to a minimum. |
| Nexus | Focus on integrating the work of several Scrum teams. |
| Scrum@Scale | Connect Scrum teams in a network. |
| Spotify model | Combine autonomous teams with communities of practice. |
