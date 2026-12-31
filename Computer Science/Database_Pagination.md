---
title: "Efficient Database Pagination"
aliases:
  - "Database Pagination"
  - "Efficient Pagination"
  - "Offset and Keyset Pagination"
tags:
  - databases
  - postgresql
  - pagination
---

# Efficient Database Pagination

**Pagination** retrieves an ordered result set in small batches. Choose the method based on how users navigate. An administrator may need page 200 directly, while a feed reader usually wants the next 20 posts.

| Method | Best fit | Main cost |
| --- | --- | --- |
| Offset | Numbered pages in a modest result set | The database must skip earlier rows on every request. |
| Keyset | Feeds, logs, and sequential browsing | Each request needs the previous page boundary to continue. |
| Hybrid | Occasional jumps followed by sequential browsing | The initial jump still pays the offset cost. |

## 1. Define a stable order

Suppose a PostgreSQL feed shows the newest posts first. Each post has a unique primary key `id` and a non-null `created_at` timestamp. Use `id` to break ties when several posts share a timestamp.

```sql
SELECT id, title, created_at
FROM posts
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

Without the tie-breaker, two posts created at noon could swap places between requests. A matching index lets PostgreSQL read rows in the requested order.

```sql
CREATE INDEX idx_posts_created_id
ON posts (created_at DESC, id DESC);
```

## 2. Jump to a page with OFFSET

For one-based page numbers, calculate `offset = (page - 1) * page_size`. Page 3 skips 40 posts and returns up to 20.

```sql
SELECT id, title, created_at
FROM posts
ORDER BY created_at DESC, id DESC
LIMIT 20 OFFSET 40;
```

An index can avoid a separate sort, but PostgreSQL still has to walk past the skipped entries. At page 200, that means skipping 3,980 entries to return 20.

## 3. Continue with keyset pagination

**Keyset pagination**, also called *seek pagination*, resumes from the last row returned. For `ORDER BY id ASC`, a page ending at ID 120 would continue with `WHERE id > 120`.

For the feed, use the first query above to fetch page 1. Suppose it ends at post 500 at noon. The cursor must include **both sort keys**.

```json
{
  "created_at": "2024-01-10T12:00:00",
  "id": 500
}
```

### Next page

```sql
SELECT id, title, created_at
FROM posts
WHERE (created_at, id) < ('2024-01-10 12:00:00', 500)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

The strict comparison excludes post 500. It includes post 499 at noon and all earlier timestamps, even if an older post has a higher ID. Filtering on the timestamp alone would skip post 499. With the composite index, PostgreSQL can start scanning at the boundary.

### Previous page

Use the **first** row of the current page as the boundary. If that row is post 499 at noon, reverse both the comparison and the sort order.

```sql
SELECT id, title, created_at
FROM posts
WHERE (created_at, id) > ('2024-01-10 12:00:00', 499)
ORDER BY created_at ASC, id ASC
LIMIT 20;
```

Reverse the returned rows in the application to display the newest post first. The ascending query selects the 20 nearest newer posts.

## 4. Combine both methods

For a hybrid interface, fetch page 200 with `OFFSET 3980`. Use its last row to request page 201 by keyset and its first row to request page 199. Each direct jump still requires an offset unless you already have a suitable cursor.

## 5. Account for changing data

Imagine a new post arrives at the top after you read page 1. With `OFFSET 20`, the former twentieth post now appears again at the start of page 2. Deleting a post from page 1 can cause the opposite problem and skip a row.

A keyset cursor keeps its position through those changes. It does **not** freeze the result set. Editing a post’s timestamp can move it across the boundary, so prefer sort keys that rarely change.

## 6. Design the API response

Set a default page size, such as 20, and enforce a maximum, such as 100.

| Navigation | Response fields |
| --- | --- |
| Numbered pages | `items`, `page`, `page_size`, optional `total` |
| Cursor navigation | `items`, `next_cursor`, `prev_cursor`, `has_more` |

For a 20-item page, fetch 21 rows. If row 21 exists, set `has_more` to true and return only the first 20. **Build the next cursor from row 20.** Using row 21 would skip it on the next request.

Preserve timestamp precision when encoding the cursor. Validate it against the active filters and sort order. Base64 provides encoding only. Sign the cursor if the server needs to detect changes.

An exact `COUNT(*)` can cost more than fetching the page. If users only need a Next button, `has_more` is enough.

## 7. Check the query plan

Run each read query with `EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL. Compare shallow and deep pages at the same position using both methods. Look at the rows processed below `Limit`, buffer reads, sort steps, and execution time. For keyset queries, check whether the boundary appears in `Index Cond`.

## Source

[Original video on database pagination](https://www.youtube.com/watch?v=Ug-ECKePR-o) (in Russian). The original vault note adds practical guidance on indexes, changing data, and API design.
