---
title: "Lesson 14. Architectural Patterns for Distributed Systems"
aliases:
  - "Distributed System Patterns"
  - "Distributed Architecture Patterns"
tags:
  - software-architecture
  - distributed-systems
  - microservices
---

# Lesson 14. Architectural Patterns for Distributed Systems

Learn to choose a pattern by identifying where work accumulates and what happens when a dependency fails. For example, a web service can accept a large report upload immediately and leave the processing to a background worker.

## Lecture notes

### Matching a pattern to a workload

| Pattern | Workload | How it works |
| --- | --- | --- |
| Big Compute | A computationally intensive problem | Parallel algorithms divide the computation among potentially thousands of nodes. |
| Big Data | Large volumes of stored or incoming data | Process batches with Hadoop or streams with Spark Structured Streaming. A data lake can use **schema-on-read**, storing raw data and interpreting its structure when a query reads it. |
| Internet of Things (IoT) | Measurements from many devices | A field gateway collects sensor readings and forwards them to a cloud gateway for real-time processing. |
| Web-Queue-Worker | A slow task triggered by a web request | The web service enqueues a job. Workers take jobs from the queue and process them asynchronously. The team can scale the workers independently of the web service. |

### Microservices

A team can split a monolith into small, independently deployable services. Each service owns its data and can use its own database and technology stack. This lets the team scale a busy service separately and can contain the impact of a failure.

Calls between services add network traffic. Operators need to coordinate deployments, orchestrate services, and monitor requests across process boundaries. When an update spans multiple services, different parts of the system may temporarily show different values.

### Reliability and performance

- A **circuit breaker** acts as a proxy that temporarily blocks calls to a failing service. This gives the service time to recover and prevents pending requests from piling up.
- **Replication** creates redundant copies of data, potentially including an entire database. **Sharding** divides the data among machines. To retain redundancy, replicate each shard.
- **Command Query Responsibility Segregation (CQRS)** separates commands that change state from queries that read it. Each side can use a model optimized for its workload.

### Consistency during network failures

The **CAP theorem** concerns consistency (C), availability (A), and partition tolerance (P). The lecture summarizes the trade-off as “choose two of three.” The choice becomes critical when a network partition prevents groups of nodes from communicating.

- A **CP** design preserves a single consistent view of the data. Some requests may have to wait or fail.
- An **AP** design keeps serving requests on both sides of the partition. Clients may see stale or conflicting values.

The lecture contrasts the transaction guarantees of **ACID** (atomicity, consistency, isolation, and durability) with **BASE** (basically available, soft state, eventual consistency). These ideas can apply at different levels. A service can use local ACID transactions while updates propagate asynchronously to other services.

## Additional commentary

### When microservices justify their cost

Identify a concrete need for independent releases, fault isolation, or separate scaling before splitting a service. The team must also handle network failures, distributed transactions, and monitoring across services. This requires mature development and operations (DevOps) practices and infrastructure.

### Following a report through a queue

1. A user uploads a large report to the web service.
2. The service queues a processing job and acknowledges the upload.
3. A worker picks up the job and processes the report asynchronously.
4. The user retrieves the result later or receives a notification when it is ready.

An upload acknowledgment means the service accepted the job. Processing may still be underway.

### Protecting a payment service

If a payment service becomes unavailable, thousands of retries can consume resources without completing any payments. An open circuit breaker rejects calls quickly. After a delay, it can allow a trial request to see whether the service has recovered.

### Reading report status with CQRS

The command model enforces rules for changing a report's status. A separate read model can store exactly the fields the status page displays. This is useful when users check progress far more often than workers update it.

If the read model updates asynchronously, a worker may have finished while the page still shows `Processing`. This illustrates soft state. With eventual consistency, once updates stop and pending changes propagate, the views converge on `Complete`. Decide whether the user can tolerate this delay and what the page should show during a partition.

## Practice

During a surge in uploads, the web service responds quickly, but the queue grows. A user also sees `Processing` for several seconds after a worker records `Complete`. Which component would you scale first, and how would you check whether the status delay is expected?

> [!question]- Check your answer
> If the workers are at capacity, add workers and check that the queue drains. Compare the time the command model recorded completion with the time the read model received the update. A short delay followed by convergence is consistent with asynchronous propagation. If the status never changes, investigate the update path.

---

[[13_Software_Architecture_Distributed_Applications|Previous lesson]] · [[00_Software_Architecture_Index|Course index]]
