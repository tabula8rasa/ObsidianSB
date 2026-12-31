---
title: "Lesson 10. Architectural Styles"
aliases:
  - "Software Architecture Styles"
  - "Architectural Styles and Patterns"
tags:
  - software-architecture
  - architectural-styles
---

# Lesson 10. Architectural Styles

Learn to identify an **architectural style** by the constraints it places on the whole system. For example, an order service can publish an `OrderCreated` event without knowing which services will receive it.

## Lecture notes

### User interaction and control

| Pattern | How responsibilities are divided |
| --- | --- |
| Three-tier architecture | A client presents the user interface (UI), a middle tier runs the business logic, and a database stores the data. In the lecture's example the UI is stateless, and the business logic is independent of the display format. |
| Model–View–Controller (MVC) | The model manages data, the view displays it, and the controller handles input. |
| Sense–Compute–Control | A robot repeatedly reads its sensors, computes a response, and sends commands to its actuators. |

Two variations on MVC are **Model–View–Presenter (MVP)** and **Model–View–ViewModel (MVVM)**. In MVVM, a view model exposes data for the view to bind to. Windows Presentation Foundation (WPF) and Android applications can use this approach.

### Structural styles

| Style | Rule for interactions |
| --- | --- |
| Layered architecture | A layer may use only lower layers. Strict layering permits calls only to the layer immediately below. Relaxed layering allows calls to any lower layer. |
| Client–server | In the basic model, clients communicate only with the server. The server stores data and can serve a varying number of clients without knowing their number in advance. |
| Hexagonal architecture (ports and adapters) | The domain model sits at the center. Incoming requests pass through adapters to the core. The core uses ports to reach external systems such as databases through other adapters. |
| Clean Architecture | A controller receives input, a use case interactor runs the application logic, and a presenter prepares the output. Source code dependencies point inward toward the business rules. |

### Data processing

- **Batch processing** runs programs in sequence. Each program writes a file that the next program reads once the batch is complete.
- The **pipes and filters** style connects independent processing stages through streams. Each filter knows only its input and output formats. Linux pipes illustrate how a downstream stage can start before the upstream stage finishes. Stages can run in parallel, but an interactive exchange is harder to express as a pipeline.
- **Blackboard** gives independent problem solvers a shared data structure. For example, compiler optimization rules can inspect and modify a common representation of a program.

### Events and distributed systems

**Publish–subscribe (pub-sub)** decouples senders from recipients. A publisher sends an event to an event bus, and the bus delivers it to interested subscribers. **Event sourcing** answers a separate question about storage. The system reconstructs state by replaying a log of recorded events. A system can use both techniques together.

In a **peer-to-peer (P2P)** network such as BitTorrent, each peer can both request and supply data. Replication across peers lets the network tolerate individual failures as long as the remaining peers can supply all the required data.

## Additional commentary

### Choosing a style

A style defines how to divide a system, how the parts communicate, and where each responsibility ends. These conventions affect decisions across the system. An enterprise business application, an Internet of Things (IoT) device, a data pipeline, a high-traffic web service, and a desktop application can each have different priorities.

### Isolating order rules

A common four-layer approach to domain-driven design (DDD) makes dependencies easy to trace.

```text
Presentation (UI) → Application → Domain → Infrastructure
```

With strict layering, the UI has to go through the application layer to reach the domain. It cannot write an order directly to the database.

In a hexagonal design, the order model can accept requests from a web application programming interface (API) based on Representational State Transfer (REST) or a command-line interface (CLI). Other adapters connect the core to a database and a message queue. If the ports stay stable, the team can replace the database adapter without rewriting the order rules.

Layered, hexagonal, and Clean Architecture all help isolate business logic. Choose among them by deciding which dependencies the team needs to control.

### Distributing order events

When the order service publishes `OrderCreated`, the payment, notification, and analytics services each receive the event independently. Pub-sub works well when several consumers need the same event. Use pipes and filters when each stage transforms the output of the previous stage.

## Practice

A reporting team wants to receive `OrderCreated` and then validate, anonymize, and aggregate the incoming records. Sketch the connections. Which part should use pub-sub and which part should use pipes and filters?

> [!question]- Check your answer
> Reporting subscribes alongside payments, notifications, and analytics. Within reporting, records flow through `validate → anonymize → aggregate`. The order service needs no reporting-specific code, and the aggregation stage receives only anonymized records.

---

[[09_Software_Architecture_Antipatterns|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[11_Software_Architecture_Domain_Driven_Design|Next lesson]]
