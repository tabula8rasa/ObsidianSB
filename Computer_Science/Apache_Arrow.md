---
title: "Apache Arrow"
aliases:
  - "Arrow Columnar Format"
  - "Apache Arrow in Memory"
tags:
  - data-engineering
  - apache-arrow
  - python
---

# Apache Arrow
![[Pasted image 20270101202423.png|900]]
**Apache Arrow** defines a common way to lay out columns in memory. Libraries that understand the layout can work on the same data, even when one library is written in Python and another in C++.

## How much did customers spend?

Imagine four orders. The amount for order 3 has yet to arrive.

| id | region | amount |
| --- | --- | ---: |
| 1 | EU | 10 |
| 2 | EU | 20 |
| 3 | US | null |
| 4 | APAC | 130 |

The known amounts add up to **160**. To calculate that sum, a program needs only the amounts and a way to tell which ones are present. It can leave the order IDs and region names untouched.

Arrow stores each column separately. Values at the same position across columns belong to the same row. Keeping numbers next to each other lets the processor read them in sequence and often apply one instruction to several values at once.

## What a column looks like in memory

An Arrow **array** holds values of one type in one or more **buffers**, which are contiguous regions of memory. The type tells a reader how to interpret the bytes.

### Numbers and missing values

Suppose `amount` uses 64-bit integers (`int64`). Each value occupies eight bytes, so the fourth slot starts 24 bytes into the values buffer. A separate **validity bitmap** uses one bit per slot to mark whether the value is present.

```text
Slot                 0    1    2    3
Validity bit         1    1    0    1
Value               10   20    ?  130
```

The bits are shown in row order. The `?` stands for bytes the reader must ignore. Even if those bytes happen to encode zero, the validity bit says the amount is unknown.

The distinction changes the average. With three known amounts, the mean is about `53.33`. If order 3 were free, its amount would be a valid zero and the mean would be `40`.

### Strings of different lengths

For the standard Arrow `string` type, the region names share a buffer of UTF-8 bytes. Another buffer records where each string starts, plus one final offset for the end of the last string.

```text
Offsets     [0, 2, 4, 6, 10]
Data         E U E U U S A P A C
Byte index   0 1 2 3 4 5 6 7 8 9
```

To read the fourth region, take bytes from offset `6` up to, but excluding, `10`. That gives `APAC`. The reader can jump straight to those bytes without scanning the earlier names. Offsets count bytes, so a multi-byte character can advance the offset by more than one.

## Calculate the total with PyArrow

**PyArrow** is the Python library for Apache Arrow. Install it with `python -m pip install pyarrow` and run both examples in the same Python session.

A **record batch** groups arrays of equal length under a **schema** that names each field and specifies its type. Here the three arrays form one batch of four orders.

```python
import pyarrow as pa
import pyarrow.compute as pc

orders = pa.record_batch({
    "id": pa.array([1, 2, 3, 4]),
    "region": pa.array(["EU", "EU", "US", "APAC"]),
    "amount": pa.array([10, 20, None, 130], type=pa.int64()),
})

amount = orders.column("amount")
print(amount.null_count)
print(pc.sum(amount).as_py())
print(pc.sum(amount, skip_nulls=False).as_py())
```

```text
1
160
None
```

PyArrow converts Python's `None` to an Arrow null. By default, `sum` skips missing values and requires at least one valid value. Use `skip_nulls=False` when a missing amount makes the entire total unknown. The call to `as_py()` converts the result back to a Python value.

For a larger dataset, a reader can deliver one batch at a time. A PyArrow **Table** can also group batches with the same schema. Each column can retain its original arrays as chunks, so building the table need not copy them into one large buffer.

## Check whether a slice copies data

Suppose you need just the last two amounts. A **zero-copy slice** describes a range in the existing buffers. You can check this by comparing the memory addresses of the values buffers.

```python
last_two = amount.slice(2, 2)  # Start at index 2 and take two slots.
print(last_two.to_pylist())
print(last_two.offset)
print(last_two.buffers()[1].address == amount.buffers()[1].address)
```

```text
[None, 130]
2
True
```

For this integer array, `buffers()[0]` holds the validity bitmap and `buffers()[1]` holds the values. The slice shares the values buffer and starts two slots into it. Only the call to `to_pylist()` materializes the displayed values as a Python list.

> [!warning] A small slice can keep a large buffer alive
> If you retain two values from a million-row array, the original allocation can remain in memory for as long as the slice exists. When keeping a small result for a long time, copying those values into a new array can save memory.

## Where Arrow fits in a data pipeline

A sales report might read orders from [[Apache_Parquet|Apache Parquet]], compute totals in Arrow batches, and send the results to another process.

| Task                                           | Format or interface                           | What happens                                                                                             |                                                                                                    |
| ---------------------------------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Store months of orders                         | Parquet or [[Apache_ORC]]                     | The writer encodes and compresses columns for storage. A reader decodes selected data into memory.       |
| Share a batch between libraries in one process | Arrow C Data Interface                        | Compatible libraries exchange pointers to buffers and agree on when to release them.                     |                                                                                                    |
| Send batches to another process                | Arrow interprocess communication (IPC) stream | The sender writes a schema and a sequence of batches. The receiver can process each batch as it arrives. |                                                                                                    |
| Reopen a specific batch later                  | Arrow IPC file                                | A footer records batch locations so the reader can jump to a chosen batch.                               |                                                                                                    |

**Zero-copy applies to a particular step.** A reader can often use uncompressed Arrow IPC buffers directly from a memory-mapped file. Decompressing data or converting strings to Python objects requires additional memory. When estimating the cost of a pipeline, check where the data changes representation.

## Sources

- [Apache Arrow columnar format specification](https://arrow.apache.org/docs/format/Columnar.html)
- [PyArrow arrays, record batches, and tables](https://arrow.apache.org/docs/python/data.html)
- [PyArrow sum and null handling](https://arrow.apache.org/docs/python/generated/pyarrow.compute.sum.html)
- [Arrow C Data Interface](https://arrow.apache.org/docs/format/CDataInterface.html)
- [PyArrow IPC streams and files](https://arrow.apache.org/docs/python/ipc.html)
