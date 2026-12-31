---
title: "Types of Software Testing"
aliases:
  - "Software Testing Types"
  - "Types of Software Tests"
tags:
  - testing
---

# Types of Software Testing

A **software test** compares observed behavior with an expected result. Tests can describe how much of the system a check covers, why you run it, or how you implement it.

Suppose a food delivery app offers \$5 off a \$25 order. The customer should pay \$20. Where would you look if the receipt showed \$25?

## Test scope

| Test | What it covers | What to check |
| --- | --- | --- |
| Unit | One piece of logic in isolation | The pricing function returns \$20. |
| Integration | Components working together | Save the discounted order to a real test database and read back a total of \$20. |
| End-to-end (E2E) | A complete user journey | Sign in, add food, apply the coupon, pay, and check the receipt. |

A unit test can check the calculation without starting the app. This example uses cents.

```python
def total(subtotal, discount):
    return subtotal - discount


def test_coupon():
    assert total(2500, 500) == 2000
```

If this passes but the receipt still shows \$25, check whether checkout passed the discount to the pricing function and saved the result.

## Test purpose

| Test | Question | Example |
| --- | --- | --- |
| Functional | Does the feature follow its rules? | Reject delivery orders without an address. |
| Regression | Did a change break existing behavior? | Rerun the coupon test after changing the cart. |
| Smoke | Is the build ready for deeper testing? | Open the menu and add an item to the cart. |
| Acceptance | Does the feature meet agreed criteria? | Confirm that customers can find past orders and see the amount paid for each one. |
| Performance | How fast and reliable is the system? | In a load test, measure response times and error rates with 1,000 concurrent shoppers. |

**One test can serve several purposes.** The coupon test is a unit test by scope. It checks a functional rule and provides regression coverage when rerun after changes.

## Testing techniques

### Mocks

A **mock** stands in for a dependency and records calls. This test checks that the app requests one receipt email. Actual delivery requires a separate check.

```python
from unittest.mock import Mock


def send_receipt(mailer, address):
    mailer.send(address, "Order confirmed")


def test_receipt_email():
    mailer = Mock()
    send_receipt(mailer, "alice@example.com")
    mailer.send.assert_called_once_with("alice@example.com", "Order confirmed")
```

### Reusable tests

A reusable test, sometimes called a *generic test*, checks the same behavior across implementations. Run this helper with both an in-memory store and a file-backed store.

```python
def check_order_storage(store):
    store.save("order-15", 2000)
    assert store.load("order-15") == 2000
```

For checks at the service boundary, see [[API_Testing_Types|Types of API Testing]].
