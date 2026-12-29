---
title: "MapReduce"
aliases:
  - "Hadoop MapReduce"
  - "MapReduce Programming Model"
tags:
  - hadoop
  - mapreduce
  - distributed-systems
  - data-processing
---

# MapReduce

**MapReduce** is a programming model for processing large datasets in parallel across a cluster. Google described it in 2004. The central idea is to let workers process input records independently, then bring together all the values that belong to the same **key**.

## How a word count works

Suppose we want to count every word in a collection of documents. Two workers read different parts of the input. Both encounter the word `cat`. How do their results become a single count?

### Split and map

Hadoop divides the input into logical **splits** and creates one map task per split. Each task reads records from its split. For this example, a record is a line of text.

The `map` function emits one `(word, 1)` pair for each occurrence.

```text
Map task A    "cat and dog"  →  (cat, 1)  (and, 1)  (dog, 1)
Map task B    "and cat"      →  (and, 1)  (cat, 1)
```

> [!note] Input splits and HDFS blocks
> An [[HDFS|HDFS block]] is a unit of storage. An input split defines the work assigned to a map task. Their boundaries often align, but a line can cross a block boundary. The record reader handles that boundary so the line is processed once.

### Shuffle and sort

The framework partitions the intermediate pairs by key. Each reducer fetches its partition from the map tasks. Sorting brings equal keys together so the reducer can process one group at a time.

One possible assignment with two reducers looks like this.

```text
Reducer 1    and → [1, 1]    from A and B
             dog → [1]       from A

Reducer 2    cat → [1, 1]    from A and B
```

**Both occurrences of `cat` reach the same reducer**, even though different workers read them. One reducer can handle many distinct keys.

### Reduce

The `reduce` function receives a key and its associated values. For a word count, it sums the values.

```text
Reducer 1    (and, 2)  (dog, 1)
Reducer 2    (cat, 2)
```

The two reducers can write separate output files. Together they contain the complete result. No final worker needs to collect every word.

## What Hadoop handles

- **Parallelism.** Hadoop schedules map and reduce tasks across the cluster. Adding machines lets more independent tasks run at once.
- **Data locality.** When possible, Hadoop runs a map task near an HDFS replica of its input. The shuffle may still transfer intermediate data across the network.
- **Fault tolerance.** If a worker fails, Hadoop can rerun its tasks elsewhere and regenerate lost intermediate results.

The developer chooses the keys and writes the processing logic. The framework handles scheduling, data transfer, grouping, and retries.

## When one job is not enough

A word count groups data by one key throughout the job. A sales report may need two different groupings.

1. **Group by product ID** to join orders with the catalog and attach a category to each sale.
2. **Group by country** to total revenue by category within each country and select the leading category.

In this design, changing the grouping key requires another shuffle and a second job. The first job writes its output to HDFS, and the second reads it back.

[[Data_Flow_in_MapReduce.html|Interactive walkthrough of both jobs]]

## Where MapReduce fits

MapReduce works well for large batch jobs. Repeated disk writes and job startup costs make long processing chains cumbersome, especially for iterative machine learning, low-latency queries, and real-time streams.

Apache Spark can keep reused data in memory across iterations. Apache Flink supports continuous stream processing. The same pattern of local processing, redistribution by key, and aggregation also appears in SQL execution plans in Hive and cloud data warehouses.

## Sources

- [Dean and Ghemawat, MapReduce — Simplified Data Processing on Large Clusters (2004)](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)
- [Apache Hadoop — MapReduce Tutorial](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)
