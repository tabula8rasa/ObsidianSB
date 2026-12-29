---
title: "Types of API Testing"
aliases:
  - "API Testing Types"
  - "API Testing"
tags:
  - api
  - testing
  - api-testing
---

# Types of API Testing

**API testing** checks how an application programming interface (API) behaves when a client sends a request. Choose the test by asking what could go wrong.

Suppose `POST /orders` returns `201 Created`. The order might still have the wrong total, the payment might be missing, or another customer might be able to read the receipt. Each failure calls for a different check.

![[Pasted image 20260812112424.png|1000]]

## Choosing a test

| Test type | Question to answer | Evidence to check |
| --- | --- | --- |
| Smoke | Is the deployed service ready for basic requests? | Health status and a critical endpoint |
| Functional | Did the customer pay the right amount? | An independently calculated total |
| Contract | Can the client still interpret the response? | Required fields, types, status codes, and errors |
| Integration | Did the services agree on the order? | Reservation, payment, stored order, and notification |
| Regression | Did the latest change break an existing workflow? | Results of previously passing scenarios |
| Load | Can the API sustain expected traffic? | Latency, throughput, and error rate at the target load |
| Stress | What happens beyond capacity? | First signs of overload and recovery time |
| Security | Can customers access only their own orders? | Access decisions and the data actually returned |
| Fuzz | How does the API handle unexpected input? | Bounded responses and unchanged state after rejection |

These categories overlap. A test that checks a discount calculation is a **functional test**. Run it after every pricing change and it also serves as a **regression test**.

## Checking a release

### Smoke testing

Run a small set of fast checks immediately after deployment. Start with the health endpoint.

```http
GET /health HTTP/1.1
Host: shop.example
```

For this service, a healthy instance responds with `200 OK`. Then request a known product with `GET /products/123` and check that the response contains product `123`.

A health endpoint might only report that the process is running. The product lookup also exercises routing and the catalog dependency. If either check times out or returns a server error, investigate the deployment before running the longer suite.

### Regression testing

Suppose a release changes how discounts work. Rerun the existing tests for full-price orders, discounted orders, payments, refunds, and order history. Include workflows that share the changed pricing logic.

For example, an order placed before the release should still show its original total in the customer's history. Recalculating it with today's discount rules would change a past transaction. Keep this scenario in the automated regression suite.

## Checking an order from request to receipt

### Contract testing

A **contract** defines what a consumer can send and what it can expect from the provider. For `GET /products/{id}`, assume the contract requires an integer `id`, a string `name`, and a numeric `price` on a successful response.

```json
{
  "id": 123,
  "name": "Keyboard",
  "price": 100
}
```

Changing `price` to `"100"` breaks the agreed type. Changing it to `110` still satisfies the type constraint. To catch an incorrect price, the test also needs an independent source for the expected value.

Check the method, path, request parameters, required fields, successful responses, and documented errors. For example, verify that an unknown product returns the agreed status and error body.

OpenAPI can describe HTTP operations and responses. JSON Schema can describe the structure of a JSON body. Other systems may define their messages with Protocol Buffers, an [[Apache_Avro|Avro schema]], or the [[Apache Thrift|Thrift interface definition language]]. Check the parts of the agreement the client actually depends on.

### Functional testing

A **functional test** checks a business rule against a known result. For this example, the product costs 100 US dollars per unit, the customer has a 10% discount, and the shop charges 5% tax on the discounted subtotal.

```http
POST /orders HTTP/1.1
Host: shop.example
Content-Type: application/json

{
  "product_id": 123,
  "quantity": 2,
  "discount_code": "SAVE10"
}
```

Calculate the expected amount independently of the service's pricing code.

| Step | Calculation | Result (USD) |
| --- | --- | ---: |
| Subtotal | 2 × 100 | 200.00 |
| Discount | 200 × 10% | 20.00 |
| Taxable amount | 200 − 20 | 180.00 |
| Tax | 180 × 5% | 9.00 |
| Total | 180 + 9 | **189.00** |

Expect `201 Created`, an order ID, and a total of `189.00` in US dollars. Retrieve the order by its ID and check that the saved quantity, total, and status match the checkout result.

A total of `190.00` is a useful clue. Applying tax to the original subtotal would produce `10.00` in tax instead of `9.00`.

### Integration testing

An **integration test** follows the order across component boundaries. Assume this shop reserves inventory before confirming payment and sends the receipt asynchronously.

```text
POST /orders
    ↓
Order service → Inventory service     Reserve 2 keyboards
    ↓
Payment service                      Confirm USD 189.00
    ↓
Order database                       Store the paid order
    ↓
Notification service                 Send the receipt
```

Use the same order ID to match the reservation, payment, stored order, and receipt. For the asynchronous step, wait up to the agreed delivery deadline and check the test inbox.

Exercise the failure path too. If the payment provider declines the charge, verify that the shop releases the reservation, leaves the order unpaid, and sends no success receipt.

## Measuring performance

### Load testing

A **load test** reproduces expected traffic for a sustained period. Model the mix of product lookups, checkouts, and order history requests that the service normally handles.

Two common ways to describe workload are **1,000 concurrent users** and **5,000 requests per second**. The first describes how many users are active. The second describes how often requests arrive. The request rate depends on how frequently those users send requests and how long they wait between actions.

Use a tool such as k6, JMeter, Gatling, or Locust. Define the pass criteria before the run. For example, at 5,000 requests per second for 15 minutes, require checkout latency below 300 ms at the 95th percentile and an error rate below 1%.

| Metric | How to interpret it |
| --- | --- |
| `p50`, `p95`, `p99` latency | The median and the response times at the 95th and 99th percentiles. A fast median can hide slow checkouts. |
| Throughput | Requests completed per second. Compare this with the arrival rate to spot a growing backlog. |
| Error rate | Fraction of requests that fail the agreed checks. Include timeouts. |
| Resource use | Check CPU, memory, database connections, and downstream latency to locate bottlenecks. |

Measure checkout separately. A large volume of fast catalog requests can hide a slow order service in the overall figures.

### Stress testing

A **stress test** pushes traffic beyond the expected peak in a controlled test environment. Increase the rate in stages and then return to normal traffic.

```text
1,000 → 3,000 → 5,000 → 10,000 → 1,000 requests/s
```

At each stage, record when latency rises, throughput stops increasing, or the database connection pool fills up. Distinguish deliberate rate limiting (`429 Too Many Requests`) from timeouts and server errors (`5xx`).

After the rate drops, measure how long the backlog takes to drain. Check that accepted orders are still present and that retries did not create duplicate charges. Recovery is part of the result.

## Checking access and input handling

### Security testing

**Authentication** establishes who made the request. **Authorization** determines which actions that identity may perform.

Use two test accounts, A and B, with separate orders. First confirm that B can read B's orders. Then repeat the request as A.

```http
GET /users/B/orders HTTP/1.1
Host: shop.example
```

If the access policy specifies `403 Forbidden`, assert that status and verify that the body contains no details of B's orders. Check that A cannot change B's orders either. A follow-up read as B should show the original state.

Cover missing and expired credentials, role permissions, input validation, and sensitive data in errors. A denial status alone cannot tell you whether the response leaked private fields.

### Fuzz testing

**Fuzz testing** generates many variations of an input and checks properties that should hold across all of them. Start with the valid order request above. Vary field presence, types, lengths, numeric ranges, and nesting. Include malformed JSON.

For example, change only the quantity and keep the rest of the request valid.

```json
{
  "product_id": 123,
  "quantity": -1,
  "discount_code": "SAVE10"
}
```

The shop requires a positive quantity. Expect the documented validation error, no new order, no inventory reservation, and no charge. Across the full run, watch for crashes, hangs, sustained memory growth, or internal details in error responses.

A single hand-written negative quantity case is a validation test. Fuzzing automates the search across many inputs. When a generated case exposes a defect, save the smallest input that reproduces it as a regression test.

## Key takeaways

- Start with the failure you care about. A correct response shape, a correct total, and a completed payment require different evidence.
- Check side effects as well as responses. A rejected order should leave inventory and payments unchanged.
- Define expected traffic and pass criteria before measuring performance. After overload, verify recovery and the integrity of accepted orders.
