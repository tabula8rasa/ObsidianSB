---
title: "BFF — Backend for Frontend"
aliases:
  - "BFF"
  - "Backend for Frontend"
  - "Backends for Frontends"
tags:
  - architecture
  - patterns
  - backend
  - api
  - microservices
---

# BFF — Backend for Frontend

A **Backend for Frontend (BFF)** is a server-side component that gives one client experience its own application programming interface (API). The team building the client usually owns its BFF, so it can change a screen and the data that screen receives together.

Consider a shopping app. Its mobile home screen shows a name and avatar, the three latest orders, and five recommendations. The desktop site also shows delivery estimates and a longer order history. Both clients use the same order service. Which component should decide how many orders to fetch and which fields to return?

## Where the client-specific work belongs

Without a BFF, each client might call three services, combine the results, and decide what to show when one call fails. A change to the profile service's data format can then require updates to several clients, including mobile versions already installed on users' phones.

A mobile BFF can expose a single `GET /api/home` endpoint. The web team can evolve its own endpoint independently. A partner integration may need a separate API if its workflow and release schedule differ substantially.

```mermaid
flowchart LR
    Web[Web app] --> WB[Web BFF]
    Mobile[Mobile app] --> MB[Mobile BFF]
    Partners[Partners] --> PB[Partner API]
    WB --> Users[Users service]
    WB --> Orders[Orders service]
    MB --> Users
    MB --> Orders
    MB --> Recs[Recommendations service]
    PB --> Orders
    PB --> Catalog[Catalog service]
```

The BFF can select fields, rename them, combine responses, and apply timeouts or caching rules for its client. **Domain services own the business rules.** For example, the orders service decides whether an order can be cancelled. The BFF can forward a `canCancel` flag so the app knows when to show the button. The orders service must still enforce the rule when it receives a cancellation request.

## One request for the mobile home screen

The mobile client sends one request over the network. The BFF starts three independent reads in parallel using the signed-in user's ID.

| Service | Data requested | What the mobile client receives |
| --- | --- | --- |
| Users | Current profile | Display name and avatar URL |
| Orders | Three latest orders | ID, title, and status for each order |
| Recommendations | Five suggested products | Cards for the recommendation panel |

### Express route in TypeScript

This example assumes that authentication middleware has validated the session and that each service client enforces a timeout. The screen can render each panel independently.

```ts
app.get("/api/home", async (req, res) => {
  const userId = req.session.userId;

  const [user, orders, recs] = await Promise.allSettled([
    usersApi.get(userId),
    ordersApi.latest(userId, { limit: 3 }),
    recsApi.forUser(userId, { limit: 5 }),
  ]);

  res.json({
    user: user.status === "fulfilled"
      ? { name: user.value.name, avatar: user.value.avatarUrl }
      : null,
    orders: orders.status === "fulfilled"
      ? orders.value.map(({ id, title, status }) => ({ id, title, status }))
      : [],
    recommendations: recs.status === "fulfilled" ? recs.value : [],
  });
});
```

Suppose the user has one order and the recommendations service times out. The client receives the following response.

```json
{
  "user": {"name": "Ilya", "avatar": "/avatars/42.png"},
  "orders": [{"id": 731, "title": "Keyboard", "status": "shipped"}],
  "recommendations": []
}
```

The app can hide the recommendation panel and still show the order. The BFF also shields the app from the profile service's field name, `avatarUrl`.

### What a partial response means

`Promise.allSettled` waits for every call to finish or fail. If the profile takes 40 ms, orders take 80 ms, and recommendations time out after 500 ms, the response still takes roughly 500 ms plus overhead. Give optional calls a short deadline if the screen needs to appear sooner.

> [!warning] An empty list can hide a service failure.
> This handler returns `orders: []` both when the customer has no orders and when the orders service fails. If the app displays “You have no orders,” the second case misleads the customer. Return an explicit panel state such as `"ordersStatus": "unavailable"` or fail the request if orders are essential.

Use [[API_Testing_Types#Integration testing|integration tests]] to cover a successful load, an empty order history, and a dependency timeout. Record failures per dependency. The handler above can return `200 OK` even when all three calls fail.

## Browser sessions and OAuth

A web BFF can also keep OAuth access and refresh tokens on the server. This is useful even for a single-page application (SPA) that calls only one downstream API.

1. The browser starts sign-in through the BFF. The BFF handles the OAuth authorization code flow and can use OpenID Connect (OIDC) to establish the user's identity.
2. The BFF stores the tokens on the server and sets a session cookie containing an opaque identifier. Use `Secure` and `HttpOnly`. [RFC 10017](https://datatracker.ietf.org/doc/rfc10017/) recommends `SameSite=Strict` for the BFF session cookie.
3. The browser sends the cookie with a request to the BFF. The BFF looks up the session, attaches the appropriate access token to the downstream request, and returns the data to the browser.

This design keeps OAuth tokens out of browser JavaScript. Cross-site scripting (XSS) can still let malicious code make requests through the user's active session. Protect state-changing endpoints against cross-site request forgery (CSRF) and restrict the destinations to which the BFF forwards tokens.

## BFF and API gateway responsibilities

A request can pass through both components.

```text
Mobile app → API gateway → Mobile BFF → Domain services
```

| Decision | Typical owner | Example |
| --- | --- | --- |
| How should incoming traffic reach the application? | API gateway, operated by the platform team | Terminate TLS, route requests, enforce shared rate limits |
| What does this screen need? | BFF, operated by the client team | Fetch three orders and hide unavailable recommendations |
| Which actions are allowed on an order? | Orders service, operated by the domain team | Enforce cancellation rules and access permissions |

A gateway can host client-specific adaptation logic. If the mobile team has to coordinate every field change with the platform team, that arrangement loses a key benefit of the pattern.

## When a separate BFF is worth maintaining

Create a BFF when clients repeatedly need different workflows, response shapes, latency budgets, or session handling. Keep iOS and Android on the same BFF when they share those needs. A new screen usually needs a new endpoint at most.

A shared API can be enough for a simple client or several nearly identical ones. If clients mainly differ in which fields they display, consider [[Все типы API#4. GraphQL API|GraphQL]] for field selection.

Before adding a BFF, account for three costs.

- **Latency and traffic.** One mobile request still triggers three internal reads. Measure end-to-end latency, bound retries to safe operations, and scope personalized caches to the correct user.
- **Duplicated work.** Share stable infrastructure such as tracing and service clients. Keep screen-specific response models independent so teams can release separately.
- **Operations.** Each deployed BFF needs an owner for monitoring, alerts, and releases. Mobile teams may also need to support older app versions for months.

## Key takeaways

- Draw the boundary around a client experience that changes independently.
- Let the BFF decide how to present an order and the orders service decide what can happen to it.
- Define how each panel behaves when its dependency is slow, unavailable, or genuinely empty.

## Sources

- Sam Newman, [Backends for Frontends](https://samnewman.io/patterns/architectural/bff/)
- Phil Calçado, [The Back-end for Front-end Pattern at SoundCloud](https://philcalcado.com/2015/09/18/the_back_end_for_front_end_pattern_bff.html)
- IETF, [RFC 10017 — OAuth 2.0 for Browser-Based Applications](https://datatracker.ietf.org/doc/rfc10017/)
