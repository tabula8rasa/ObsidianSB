---
title: "Oracle Architecture and Recovery"
aliases:
  - "Oracle RAC, multitenant and redo"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Architecture and Recovery

Identify the service, instance and container before diagnosing a missing table. Two connections can reach the same physical database and still see different application schemas.

[[00_Oracle_Index|Oracle interview guide]]

## 83. Multitenant databases

A container database (CDB) includes a root container (`CDB$ROOT`) and can host multiple pluggable databases (PDBs). Each PDB exposes a separate logical database with its own application objects. Authorized sessions can switch using `ALTER SESSION SET CONTAINER = ...`.

[[Oracle_Quiz_Architecture#83. Multitenant databases|Try question 83]]

## 84. Real Application Clusters

Greenplum uses massively parallel processing (MPP) with data distributed across segments. Oracle Real Application Clusters (RAC) lets multiple instances access **one shared database**.

Cache Fusion coordinates access to cached blocks across instances. Look for `gc` waits and interconnect traffic. Cluster-wide `GV$` views include `INST_ID` to identify the reporting instance.

[[Oracle_Quiz_Architecture#84. Cluster caches|Try question 84]]

## 85. Oracle Net connections

The listener receives connection requests and routes them to registered handlers. `SERVICE_NAME` names the logical service requested by a client. The system identifier (`SID`) identifies an instance on a host. One service can run on several instances.

[[Oracle_Quiz_Architecture#85. Oracle Net|Try question 85]]

## 86. Distributed queries and commits

Greenplum's Platform Extension Framework (PXF) raises a familiar question about remote work. Where should the query run? In Oracle, the `DRIVING_SITE` hint can influence the execution site of a distributed query between Oracle databases.

If a transaction writes to several databases, two-phase commit (2PC) coordinates their prepare and commit decisions. This is separate from where a read executes.

[[Oracle_Quiz_Architecture#86. Distributed queries|Try question 86]]

## 87. SCN, redo and recovery tools

| Component | Role |
| --- | --- |
| System change number (SCN) | Logical position used for consistency and recovery |
| Redo log | Records changes needed to recover the database |
| Archived redo logs | Retain older redo for recovery and standby use |
| Log writer (LGWR) | Writes redo to online redo logs |
| Database writer (DBWR) | Writes modified buffer cache blocks to data files |
| Recovery Manager (RMAN) | Manages backups, restores and recovery |
| Data Guard | Transports and applies redo to maintain standby databases |

[[Oracle_Quiz_Architecture#87. Logging and recovery|Try question 87]]

## 88. NOLOGGING and recovery

`NOLOGGING` can reduce redo for eligible bulk operations. After media loss, replaying redo from an older backup may leave the loaded blocks unrecoverable. Check force logging, standby requirements and the backup plan before choosing this optimization.

[[Oracle_Quiz_Architecture#88. Reduced logging|Try question 88]]
