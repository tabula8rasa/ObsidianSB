---
title: HDFS Architecture
aliases:
  - Hadoop Distributed File System
tags:
  - hadoop
  - hdfs
  - distributed-systems
---

# HDFS Architecture

> [!abstract] Overview
> **HDFS (Hadoop Distributed File System)** is a distributed file system for storing large files across a cluster of servers. Files are split into **blocks**. Each block is stored on **DataNodes** and can have multiple **replicas**. The **NameNode** manages metadata and block placement. File contents never pass through it.

![[Pasted image 20261018163714.png|700]]

## 1. Where HDFS fits in Hadoop

- **HDFS** stores data.
- **YARN** manages the cluster's computing resources.
- **MapReduce, Spark, and Tez** process data.
- **Hive** provides SQL access to data through an execution engine.
- **HBase** is a NoSQL database that uses HDFS for distributed storage.

HDFS neither executes SQL queries nor allocates CPU and RAM to jobs.

## 2. Master–worker architecture

| Component | Role |
|---|---|
| **NameNode (NN)** | Manages the namespace, metadata, permissions, block placement, and block state. |
| **DataNode (DN)** | Stores blocks on local disks, reads and writes data, and transfers replicas. |
| **HDFS client** | Creates files, requests blocks and replica locations from the NN, transfers data to DNs, and closes files. |
| **Secondary NameNode** | Creates metadata checkpoints. **It cannot take over if the NameNode fails.** |

```mermaid
flowchart TB
    C[HDFS Client]
    NN[NameNode: Metadata]
    D1[DataNode 1: Blocks]
    D2[DataNode 2: Blocks]
    D3[DataNode 3: Blocks]
    C <-->|Metadata requests and responses| NN
    C <-->|File contents| D1
    D1 <-->|Pipeline / replicas| D2
    D2 <-->|Pipeline / replicas| D3
    D1 -.->|Heartbeat / Block Report| NN
    D2 -.->|Heartbeat / Block Report| NN
    D3 -.->|Heartbeat / Block Report| NN
```

**Communication between components**

- **Client ↔ NameNode** — file creation and closure, block allocation, and DataNode addresses.
- **Client ↔ DataNode** — file contents.
- **DataNode ↔ DataNode** — block replicas.
- **DataNode → NameNode** — node status and block inventory.

**File contents never pass through the NameNode.**

### What the NameNode stores

- The hierarchy of directories and files (the *namespace*).
- Owners, permissions, attributes, and replication settings.
- A mapping from each file to its ordered list of blocks.
- A current mapping from blocks to DataNodes, based on reports from the DataNodes.

| Location | Contents |
|---|---|
| **NameNode RAM** | The working copy of the namespace and block map. |
| **FsImage on disk** | A saved snapshot of the namespace and file metadata. |
| **EditLog on disk** | A log of metadata changes since the saved snapshot. |

A **checkpoint** merges changes from the `EditLog` into the `FsImage` to limit the size of the log and simplify recovery. The NameNode uses DataNode reports to rebuild its map of physical replica locations.

A **DataNode** stores each block as a local file with accompanying metadata on the server's file system, such as ext4 or XFS. The NameNode tracks the original filename. The DataNode works with individual blocks.

## 3. What kinds of files can HDFS store?

HDFS can store **any sequence of bytes, regardless of file extension or format**, including `.csv`, `.json`, `.parquet`, `.orc`, `.txt`, `.pdf`, `.zip`, `.jpg`, `.mp4`, and `.bin`.

- HDFS **does not interpret the contents** of Parquet, CSV, or JSON files. Hive, Spark, and other tools do that.
- File format affects **processing**. HDFS can **store** all of these formats.
- HDFS is designed for **large files and streaming access**. Frequent updates to individual byte ranges are a poor fit.
- Large numbers of small files consume NameNode memory because each file requires metadata.
- The write model is **write once, read many**. HDFS supports appending to the end of a file (*append*) and shortening it (*truncate*). It does not support overwriting arbitrary bytes in the middle of a file.

> [!note] gzip and blocks
> HDFS **also splits a compressed `.gz` file into blocks**. The term *non-splittable* describes a limitation on processing the contents in parallel. It has no bearing on how HDFS stores the file.

## 4. Blocks and replication

![[Pasted image 20261018163754.png|500]]

An **HDFS block** is the logical unit HDFS uses to distribute a file across DataNodes. A typical block size is **128 MiB** and is configurable. The last block can be smaller.

The **replication factor (RF)** is the target number of copies of **each block**. With `RF = 3`, HDFS aims to store each block on three different DataNodes. It never places two replicas of the same block on one DataNode. The NN considers node availability and rack topology (*rack awareness*) when choosing targets.

### Worked example

The following example uses the same file throughout the write process.

- File `/data/example.bin` — **640 MiB**.
- Block size — **128 MiB**.
- Number of blocks — **5** (`B1`–`B5`).
- Cluster size — **4 DataNodes** (`DN1`–`DN4`).
- Replication factor — **3**.
- Once the cluster reaches RF = 3, it holds **15 physical replicas** containing **1,920 MiB** of data in total, excluding storage overhead.

One possible placement for the five blocks is shown below.

| Block | Write pipeline | Final replica locations |
|---|---|---|
| B1 | DN1 → DN2 → DN3 | DN1, DN2, DN3 |
| B2 | DN2 → DN3 → DN4 | DN2, DN3, DN4 |
| B3 | DN3 → DN4 → DN1 | DN3, DN4, DN1 |
| B4 | DN4 → DN1 → DN2 | DN4, DN1, DN2 |
| B5 | DN1 → DN2 → DN4 | DN1, DN2, DN4 |

This placement is **illustrative**. The NameNode selects DataNodes dynamically.

The NameNode knows the **filename and block order**. DataNodes store individual blocks rather than the entire file as a single object.

## 5. Who splits the file into blocks?

The **HDFS client**, a library running on the application side, handles the split.

- The application passes a stream of bytes to the HDFS client.
- The client determines logical block boundaries as it writes.
- The client **does not need to create separate block files** on its own disk first.
- The NameNode **does not need to know the block count** or the final file size in advance.
- For each new block, the client requests an allocation from the NameNode through `addBlock()`.

The NameNode therefore **does not have to allocate all five blocks** when the client creates the file.

## 6. Creating and writing a file

### 6.1. Creating an entry in the namespace

1. **Application → HDFS client** — `create("/data/example.bin")`.
2. **Client → NameNode** — a remote procedure call (RPC) to create the file with parameters including `RF = 3`.
3. **NameNode → Client** — success. The file is now **under construction**, and the client holds a write *lease*. The file may still have no blocks.

### 6.2. The first block B1 in detail

Each request, response, and acknowledgment (ACK) appears separately below. The transfer shows **one packet**. A real block contains many packets.

**Block allocation**

1. **Client → NameNode** — `addBlock(file, previous=null)`.
2. **NameNode → Client** — `B1` and the list `[DN1, DN2, DN3]`.

**Setting up the write pipeline**

3. **Client → DN1** — `WRITE_BLOCK B1`, with downstream nodes `[DN2, DN3]`.
4. **DN1 → DN2** — `WRITE_BLOCK B1`, with `DN3` as the next node.
5. **DN2 → DN3** — `WRITE_BLOCK B1` reaches the last node in the pipeline.
6. **DN3 → DN2** — pipeline setup succeeded.
7. **DN2 → DN1** — pipeline setup succeeded.
8. **DN1 → Client** — pipeline setup succeeded.

**Transmitting and acknowledging a packet**

9. **Client → DN1** — `DATA B1, Packet #1`.
10. **DN1 → DN2** — `DATA B1, Packet #1`.
11. **DN2 → DN3** — `DATA B1, Packet #1`.
12. **DN3 → DN2** — `ACK Packet #1`.
13. **DN2 → DN1** — `ACK Packet #1`.
14. **DN1 → Client** — `ACK Packet #1`.
15. **Repeat steps 9–14** for the remaining packets of B1, including the final packet.

**How the pipeline works**

- The **client sends the block only to the first DataNode** in the pipeline.
- Replication **starts during the write**. DN1 forwards packets to DN2, which forwards them to DN3.
- Each DataNode stores its own copy of the block.
- An ACK travels back **for each packet**. The client receives multiple acknowledgments over the course of a block transfer.
- Packets move through the pipeline concurrently. Different packets of the same block can be on different links at the same time.

### 6.3. The remaining four blocks

- For **B2**, the client calls `addBlock(file, previous=B1)` and receives `[DN2, DN3, DN4]`.
- For **B3**, it calls `addBlock(file, previous=B2)` and receives `[DN3, DN4, DN1]`.
- For **B4**, it calls `addBlock(file, previous=B3)` and receives `[DN4, DN1, DN2]`.
- For **B5**, it calls `addBlock(file, previous=B4)` and receives `[DN1, DN2, DN4]`.
- The client writes **each block** through its own pipeline using the same sequence as for B1.

### 6.4. Closing the file

1. **Application → Client** — `close()`.
2. The client finishes sending data and receives the required ACKs.
3. **Client → NameNode** — `complete(file, last=B5)` with information about the last block.
4. **NameNode → Client** — `true` if the file meets the conditions for closure. If the blocks do not yet meet the requirements, the NameNode returns `false` and the client retries.
5. **Client → Application** — `close()` returns successfully.

The NameNode checks the **minimum replica count** required to complete the write. The `complete()` call can succeed before all three copies are present. HDFS creates any missing replicas afterward.

## 7. How the NameNode learns about written blocks

Three **distinct messages** carry different information.

| Message | Direction | Meaning |
|---|---|---|
| **ACK** | DataNode → … → Client | A data packet has passed through the pipeline. |
| **`complete()`** | Client → NameNode | The client has finished writing and asks to close the file. |
| **IBR / Block Report** | DataNode → NameNode | The DataNode reports which blocks it holds and their states. |

- DataNodes send **heartbeats** to indicate that they are available.
- A **Block Report** lists the blocks on a DataNode. An **Incremental Block Report (IBR)** reports changes, including newly received blocks.
- These notifications are **asynchronous** with respect to client writes. They have no single fixed position in the sequence of client requests.
- The NameNode never receives the file's data bytes.

## 8. Reading a file

1. **Client → NameNode** — request the locations of the file's blocks.
2. **NameNode → Client** — return the list of blocks and the DataNodes holding their replicas.
3. **Client → Selected DataNodes** — request the blocks, preferring nearby, available replicas.
4. **DataNodes → Client** — return the block contents.
5. **Client** — assemble the blocks into a single byte stream in the correct order.

The NameNode helps the client **locate blocks**. The client reads the file contents directly from DataNodes.

## 9. Failures and recovery

### If the client creates a file but sends no data

- **The client calls `close()` without writing.** HDFS creates an empty file (0 bytes).
- **The client neither writes nor calls `close()`.** The file remains `under construction`. The client holds the lease until it expires or HDFS recovers it.
- **The client crashes during a write.** HDFS performs *lease and block recovery*. Unacknowledged data may be lost.

### If a DataNode fails

1. The NameNode detects that the node is unavailable when heartbeats stop arriving.
2. It identifies blocks that now have too few available replicas.
3. It schedules the creation of replacement replicas on the remaining DataNodes.
4. DataNodes transfer blocks to one another until they restore the target RF, provided enough resources are available.

**Two modes of replication**

- **During a new write**, the pipeline creates replicas as packets travel through it.
- **After replicas are lost**, the NameNode coordinates background *re-replication*.

### If the NameNode fails

- Without high availability, namespace operations and new HDFS requests that require the NN stop until it recovers.
- The **Secondary NameNode cannot replace a failed NameNode**. Its job is to create checkpoints.
- A **high availability (HA)** setup uses an **Active NameNode**, a **Standby NameNode**, a shared edit log (often maintained by **JournalNodes**), and failover mechanisms such as ZooKeeper and the ZooKeeper Failover Controller (ZKFC).

## 10. Key questions at a glance

| Question | Answer |
|---|---|
| Which file extensions does HDFS support? | Any extension. HDFS stores bytes. |
| Who splits a file into blocks? | The HDFS client as it streams the data. |
| Does the NN need the file size in advance? | No. It allocates each new block as needed. |
| Who selects the DataNodes for a block? | The NameNode. |
| Does the client send a block directly to all three DataNodes? | No. It sends the block to the first DataNode in the pipeline. |
| When are replicas created? | As packets travel through the pipeline. |
| Who acknowledges each packet? | The DataNodes pass the ACK back along the pipeline to the client. |
| Who confirms that the file is complete? | The NameNode, after checking the conditions for closure during `complete()`. |
| How does the NN learn about replicas? | Through notifications and reports from DataNodes. |
| What happens if a DN fails? | The NameNode initiates re-replication of the affected blocks. |
| What if the application never closes the file? | The file remains under construction until lease recovery. |

> [!summary] Key takeaways
> **The NameNode knows where the blocks are. DataNodes store the bytes. The HDFS client manages reads and writes.** HDFS allocates blocks one at a time. Each block has its own pipeline, which transfers data and creates replicas concurrently. Successful packet delivery and successful file closure are separate events.

## Sources

- [Arenadata — HDFS Architecture](https://docs.arenadata.io/ru/ADH/current/concept/hdfs-core.html)
- [Apache Hadoop — HDFS Architecture](https://hadoop.apache.org/docs/stable/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html)
- [Apache Hadoop — HDFS Users Guide](https://hadoop.apache.org/docs/current/hadoop-project-dist/hadoop-hdfs/HdfsUserGuide.html)
