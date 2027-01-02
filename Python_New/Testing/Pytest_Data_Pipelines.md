---
title: "Testing Data Pipelines with Pytest"
aliases:
  - "ETL Regression Tests"
  - "Pipeline Idempotency"
tags:
  - python
  - testing
  - pytest
  - data-engineering
---

# Testing Data Pipelines with Pytest

A pipeline test should check both **what the batch writes** and **what happens if the same batch runs again**. A small dataset with a duplicate and a late event often reveals more than a large random sample.

## Replay a batch

Here the target keeps the newest version for each order. The ordering key is an integer event version. Equal versions must carry identical data under this source contract.

```python
def load(target, batch):
    for key, version, total in batch:
        if key not in target or version > target[key][0]:
            target[key] = (version, total)

def test_replay_and_late_arrival():
    target = {}
    batch = [(7, 2, 50), (7, 2, 50), (8, 1, 10)]
    load(target, batch)
    assert target == {7: (2, 50), 8: (1, 10)}
    load(target, batch)
    load(target, [(7, 1, 20)])
    assert target == {7: (2, 50), 8: (1, 10)}
```

A replay leaves the target unchanged. The older event cannot overwrite the newer total. Add a separate test for failure halfway through a write, then retry against the actual destination to verify its commit behavior.

## Choose checks by boundary

| Boundary | What to verify |
|---|---|
| Incremental extraction | Records at, before and after the watermark, including late arrivals |
| Transformations | Empty input, nulls, duplicates, unmatched join keys and invalid rows |
| pandas | `pandas.testing.assert_frame_equal` for values, index, columns and dtypes |
| PySpark 3.5+ | `assertDataFrameEqual` and `assertSchemaEqual` plus explicit checks for required nullability, precision and time zones |
| Parquet | Round-trip a small dataset under `tmp_path` and compare its schema |
| Object storage | Destination key, metadata and error handling with a stub or test bucket |
| Airflow and dbt | DAG import and task dependencies, uniqueness, relationships and business rules |

When row order is irrelevant, sort both sides by a deterministic key that breaks ties. Converting to a set can silently hide duplicates. Keep Spark test inputs small enough to collect locally.

See [testing PySpark](https://spark.apache.org/docs/latest/api/python/getting_started/testing_pyspark.html), [[Pytest_Fixtures|temporary files]] and [[Pytest_Database_Testing|database integration tests]].

[[00_Pytest_Index|Pytest reference]]
