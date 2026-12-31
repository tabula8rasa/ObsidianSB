---
title: "Oracle Quiz on Architecture and Recovery"
aliases:
  - "Oracle Architecture and Recovery Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Architecture and Recovery

Identify the component responsible for routing a connection, coordinating a cluster or recovering changes.

[[00_Oracle_Index|Oracle interview guide]]

## 83. Multitenant databases

What is a PDB?

- A. A cluster node
- B. A pluggable database inside a container database
- C. A tablespace
- D. A Data Guard standby

> [!success]- Answer
> **B.** A pluggable database (PDB) exposes its own user objects inside a container database (CDB). The root is `CDB$ROOT`. Authorized users can switch containers with `ALTER SESSION SET CONTAINER = ...`.

[[Oracle_Review_Architecture#83. Multitenant databases|Review topic 83]]

## 84. Cluster caches

What does Cache Fusion provide in Oracle Real Application Clusters (RAC)?

- A. Data compression
- B. Redo replication to a standby
- C. Coordinated block access across instances
- D. Partitioning

> [!success]- Answer
> **C.** RAC instances share one database. Greenplum distributes data among separate segments for massively parallel processing. Inspect `GV$` views by `INST_ID` and look for `gc` waits in RAC.

[[Oracle_Review_Architecture#84. Real Application Clusters|Review topic 84]]

## 85. Oracle Net

Which process accepts incoming Oracle Net client connections?

- A. Listener
- B. LGWR
- C. DBWR
- D. PX coordinator

> [!success]- Answer
> **A.** Clients usually specify `SERVICE_NAME`. Some connections use a system identifier (`SID`) to address a particular instance.

[[Oracle_Review_Architecture#85. Oracle Net connections|Review topic 85]]

## 86. Distributed queries

Which hint influences where a query spanning Oracle databases executes?

- A. `PQ_DISTRIBUTE`
- B. `LEADING`
- C. `USE_HASH`
- D. `DRIVING_SITE`

> [!success]- Answer
> **D.** `DRIVING_SITE` requests an execution site. Two-phase commit (2PC) coordinates a transaction that changes data in multiple databases.

[[Oracle_Review_Architecture#86. Distributed queries and commits|Review topic 86]]

## 87. Logging and recovery

What does the log writer (LGWR) do?

- A. Writes changed blocks from the buffer cache to disk
- B. Writes redo to the online redo log
- C. Creates backups
- D. Parses SQL

> [!success]- Answer
> **B.** The database writer (DBWR) writes changed data blocks. A system change number (SCN) marks logical database time. Recovery Manager (RMAN) manages backups. Data Guard transports and applies redo to standby databases.

[[Oracle_Review_Architecture#87. SCN, redo and recovery tools|Review topic 87]]

## 88. Reduced logging

What risk can `NOLOGGING` introduce for a qualifying bulk load?

- A. The table becomes unreadable immediately
- B. The table stays locked forever
- C. Media recovery may fail to restore the loaded data
- D. Undo is disabled for the whole database

> [!success]- Answer
> **C.** When redo omits loaded data, media recovery from an older backup may leave affected blocks unusable. Plan backups and standby protection alongside the load.

[[Oracle_Review_Architecture#88. NOLOGGING and recovery|Review topic 88]]
