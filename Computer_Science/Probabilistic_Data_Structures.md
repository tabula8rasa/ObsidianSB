---
title: "Probabilistic Data Structures"
aliases:
  - "Probabilistic Data Structures and Where to Find Them"
tags:
  - data-structures
  - algorithms
  - redis
---

# Probabilistic Data Structures

**Probabilistic data structures** use compact summaries to answer questions about large datasets. The memory savings come with a specific kind of uncertainty that depends on the question.

Probabilistic data structures are used where an exact answer is either too expensive or unnecessary. Instead of a strict "yes / no" or an exact number, they provide an answer with a controlled margin of error: for example, "the element is definitely not present," "the element is possibly present," "there are roughly this many unique values," or "this item has appeared at least N times." Their main purpose is to significantly save memory and processing time on large data streams and event arrays.

---

Suppose a website records five visits in order, each identified by a visitor ID.

```text
A → B → A → C → A
```

There are three distinct visitors, and visitor `A` accounts for three visits. Those two counts happen to match. One more visit from `A` would change only the second count.

| Question | Structure | How to interpret the answer |
| --- | --- | --- |
| Has `D` visited? | Bloom filter | A negative answer rules out a visit. A positive answer needs confirmation. |
| How many distinct visitors came? | HyperLogLog | The estimate can fall above or below the true count. |
| How often did `A` visit? | Count-Min Sketch | With increments only, the estimate is an upper bound on the true count. |

## Bloom filter

### How membership checks work

A **Bloom filter** starts with $m$ bits set to zero. Each of $k$ hash functions maps a visitor ID to a position between $0$ and $m-1$.

![[Pasted image 20260324134714.png]]

To record a visit, set all $k$ positions for that ID to one. Recording the same ID again leaves those bits unchanged.

![[Pasted image 20260324134851.png|700]]

To check an ID, inspect the same positions. **One zero is enough to rule out membership** because inserting the ID would have set every one of its bits.

Suppose two hash functions select positions `1, 4` for `A`, `4, 6` for `B`, and `0, 3` for `C`. After the five visits, the filter looks like this.

```text
Position   0 1 2 3 4 5 6 7
Bit        1 1 0 1 1 0 1 0
```

If `D` maps to `1, 6`, both bits are set. The filter reports a possible match even though `D` never visited. This **false positive** occurs because `A` set bit `1` and `B` set bit `6`.

### Why a negative answer helps

Imagine that the full visit log lives on disk. A negative result lets the application skip a disk read, provided the filter covers the entire log. A possible match sends the application to the log for confirmation. The filter saves the most work when many lookups would otherwise find nothing.

### Where it is used

- PostgreSQL's `bloom` index stores a bit signature for each indexed row. It can narrow the search for equality conditions on different combinations of columns. PostgreSQL rechecks candidate rows against the actual values.
- Apache HBase uses Bloom filters to skip files that cannot contain a requested row key. Row-based filters have been enabled by default since HBase 0.96.

### Limitations

As more distinct IDs fill a fixed array, false positives become more likely. The bits alone cannot tell you which IDs set them.

Clearing both bits for `A` would also clear bit `4`, which `B` still needs. A **counting Bloom filter** supports deletion by tracking how many insertions contributed to each position. Delete only entries known to have been inserted.

## HyperLogLog

### How rare bit patterns reveal the distinct count
![[Pasted image 20260324135127.png]]
**HyperLogLog** estimates cardinality, the number of distinct values. It is useful when an exact `COUNT(DISTINCT visitor_id)` would require too much memory.

Assume that distinct IDs produce uniformly distributed hashes. Each of the eight possible three-bit endings is equally likely.

```text
000  001  010  011  100  101  110  111
```

Only one ends in three zeros. More generally, the probability that the last $k$ bits are all zero is $2^{-k}$. We expect about one such pattern per $2^k$ distinct IDs. Repeated visits from `A` always produce the same hash, so they give us no new chances to see a rare pattern.

A rough estimator could track the longest run of trailing zeros and use $2^k$ as a guess. A single unusual hash can double that guess from $2^{30}$ to $2^{31}$. HyperLogLog reduces the influence of such outliers by tracking many separate maxima.

### From one hash to many registers

1. Hash the visitor ID once. Use the first $p$ bits to select one of $m = 2^p$ registers.
2. Count the leading zeros in the remaining bits and add one. This gives the **rank**. Counting from either end works for uniform bits if the convention stays consistent.
3. Keep the larger of the new rank and the register's previous value. Registers start at zero.

For example, with $p = 2$, the hash `10 000101` selects register `10` (index 2). The remaining bits start with three zeros, so the rank is 4. If the register held 2, it now holds 4. Another visit from the same ID leaves it at 4.

Let $R_j$ be the value of register $j$. The earlier LogLog algorithm combines the registers by averaging their ranks before exponentiating. Its basic estimate has the form

$$\huge
\widehat{n}_{\mathrm{LogLog}} = c_m \cdot m \cdot 2^{\frac{1}{m}\sum_{j=1}^{m}R_j}
$$

HyperLogLog instead uses the harmonic mean of the values $2^{R_j}$. Its raw estimate is

$$\huge
\widehat{n}_{\mathrm{HLL}} = \alpha_m \cdot \frac{m^2}{\sum_{j=1}^{m}2^{-R_j}}
$$

Here $c_m$ and $\alpha_m$ are calibration factors for the two estimators. A very large rank contributes a term close to zero in the second denominator, so a single exceptional hash has less influence. Implementations can apply further corrections, especially when many registers are still empty.

### Where it is used

Redis provides `PFADD` to record IDs, `PFCOUNT` to estimate the distinct count, and `PFMERGE` to combine summaries. To count weekly visitors, merge the daily summaries. Adding daily counts would count someone who visited on Monday and Tuesday twice. Merging takes the maximum for each corresponding register, so the same ID has the same effect as a single visit.

### Limitations

Redis uses up to about 12 KB per HyperLogLog and reports a standard error of about 0.81%. **Standard error describes typical variation across estimates.** An individual estimate can miss by more than 0.81%.

The registers cannot list the visitors or establish whether a particular visitor appeared.

## Count-Min Sketch

### How frequency estimates work

A **Count-Min Sketch** estimates how many times a given key appeared. It maintains $d$ rows of $w$ counters, initially zero. Each row has its own hash function that selects one column for a given key.

![[Pasted image 20260324140256.png|600]]

For every visit, increment the selected counter in each row. All three visits from `A` increment the same positions. A different visitor can also increment one of those counters if the two IDs hash to the same column in that row.

![[Pasted image 20260324140331.png|600]]

To query `A`, read its counters again. If the selected values are $f_1, \ldots, f_d$, the estimate is their minimum.

$$\large
\widehat{f}(A) = \min(f_1, \ldots, f_d)
$$

For example, suppose a three-row sketch gives the following readings after the five visits.

| Row | Visits counted in the selected cell | Counter |
| --- | --- | ---: |
| 1 | Three from `A` and one from `B` | 4 |
| 2 | Three from `A` | 3 |
| 3 | Three from `A` and one from `C` | 4 |

The minimum is 3. Every selected counter includes all visits from `A`. With increments only and no counter overflow, collisions can only add to that total. **The minimum gives the tightest upper bound** among the rows. If every row has a collision, even the minimum can be too high.

### Where it is used

A sketch can track requests per URL, word frequencies, or events per device. Redis supports creating a sketch, incrementing counters, querying a key, and merging compatible sketches. When servers handle separate visits, adding their corresponding counters preserves the total number of visits, including repeat visits from the same ID.

### Limitations

A few collisions can overwhelm the count for a rare key. Wider rows reduce collisions, and more independently hashed rows give the query more chances to find a counter with little extra traffic.

The sketch stores counters without a list of keys. To report the ten most frequent visitors, keep a separate set of candidate IDs or use a dedicated top-$k$ structure.

## Sources

- [Bloom filter overview](https://en.wikipedia.org/wiki/Bloom_filter), [PostgreSQL bloom indexes](https://www.postgresql.org/docs/current/bloom.html), and [Apache HBase Reference Guide](https://hbase.apache.org/book.html)
- [Flajolet et al., HyperLogLog analysis](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf) and [Redis HyperLogLog](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)
- [Redis Count-Min Sketch](https://redis.io/docs/latest/develop/data-types/probabilistic/count-min-sketch/)
