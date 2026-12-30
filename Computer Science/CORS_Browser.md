---
title: CORS and the Browser Request Lifecycle
aliases:
  - CORS
  - Cross-Origin Resource Sharing
  - CORS — Origin, SOP, and Browser Security
  - CORS — From Networking Basics to Browser Security
tags:
  - web
  - http
  - backend
  - security
  - browser
  - cors
---

# CORS and the Browser Request Lifecycle

**Cross-Origin Resource Sharing (CORS)** is a mechanism that lets a server use HTTP headers to tell a browser which other origins may read its responses.

A page at `https://frontend.com` calls `fetch("https://api.com/users")`. The API can return `200 OK` and the browser can still reject the promise. **Sending a request and letting JavaScript read the response are separate decisions.**

### CORS_Lab in Code_examples
Run script by `fish start.fish` from the **Code_examples/cors_lab** directory and check browser.


## Follow a request

- **Browser basics** · [[#1. How the browser sends a request|Network stack]] → [[#2. How the browser compares origins|Origin]] → [[#3. What the Same-Origin Policy protects|Same-Origin Policy]]
- **Worked examples** · [[#4. GET requests and response access|GET /users]] → [[#5. Preflight checks for a JSON POST|POST /users]] → [[#6. Cookies and cross-origin credentials|Bank session cookie]]
- **Troubleshooting** · [[#7. Why curl can read a blocked response|Browser vs. curl]] · [[#8. CORS header reference|Header reference]]

## 1. How the browser sends a request

Consider an application with two servers.

- `https://frontend.com` serves HTML, CSS, and JavaScript.
- `https://api.com` handles HTTP requests, runs the business logic, and returns data.

```mermaid
flowchart TD
    subgraph Browser["User's browser"]
        Doc["Document: frontend.com"]
        JS["Running JavaScript"]
        HTTP["Browser HTTP client"]
        Doc --> JS --> HTTP
    end
    Front["Frontend server<br/>frontend.com"]
    API["Backend server<br/>api.com"]
    DB[("PostgreSQL")]
    Front -->|"HTML + CSS + JS"| Doc
    HTTP -->|"GET /users"| API
    API -->|"HTTP response + JSON"| HTTP
    API <--> DB
```

### From page load to API response

1. The user visits `https://frontend.com`.
2. The browser sends an HTTP request to the frontend server.
3. The frontend returns HTML, CSS, and JavaScript or links to the corresponding files.
4. The browser builds the page's document and runs the JavaScript.
5. JavaScript can use browser functions such as `fetch()` to make HTTP requests.
6. The backend processes the request, interacts with the database, and returns an HTTP response.
7. The browser decides whether to give JavaScript access to the response.

### How JavaScript uses the browser's network stack

```javascript
fetch("https://api.com/users")
```

JavaScript calls a browser API. The browser handles the HTTP exchange, manages cookies, sets the required headers, and enforces its security policies. JavaScript has no direct control over the network stack.

CORS operates at the application layer. The server declares permissions in HTTP headers, and the browser enforces them. Authentication, authorization, and filtering Transmission Control Protocol (TCP) connections are separate concerns.

## 2. How the browser compares origins

Three components determine the **origin** of a web document.

```text
https://example.com:443
  │         │        │
scheme     host     port
```

- **Scheme** — the URL scheme, such as `http` or `https`.
- **Host** — the host name, such as `example.com`.
- **Port** — the port number, such as `443`.

The default port is 443 for HTTPS and 80 for HTTP.

If any one of these three components differs, the origins are different.

### Comparing URLs

Compare each URL below with `https://example.com`.

| URL | Same origin? | Why? |
|---|---|---|
| `https://example.com/users` | Yes | Only the path changed. |
| `https://example.com/accounts?id=10` | Yes | The path and query parameters are outside the origin. |
| `https://example.com:443` | Yes | 443 is the default HTTPS port. |
| `http://example.com` | No | Different scheme. |
| `https://api.example.com` | No | Different host. |
| `https://example.com:8080` | No | Different port. |
| `https://api.com` | No | Different host. |

### A same-origin request

Suppose the page at `https://frontend.com` makes this request.

```javascript
fetch("https://frontend.com/users")
```

The page and the requested resource share the same origin, so the browser can skip the CORS check.

JavaScript can process the response, update the page through the Document Object Model (DOM), submit forms, and communicate with the server. Authentication, authorization, Content Security Policy (CSP), and other independent controls still apply.

### Which origin does an external script use?

Suppose an HTML document loaded from `https://frontend.com` includes this script.

```html
<script src="https://cdn.com/script.js"></script>
```

Once the browser loads this classic external script, it runs in the context of the document at `https://frontend.com`. The address `https://cdn.com` tells the browser where to download the file.

Suppose the script makes the following call.

```javascript
fetch("https://api.com/users")
```

The browser uses the document's origin in the request.

```http
Origin: https://frontend.com
```

## 3. What the Same-Origin Policy protects

The **Same-Origin Policy (SOP)** is a browser security policy that isolates origins. It restricts access to data and documents from other origins.

### Why a banking session needs protection

- A user is signed in to `https://bank.com`.
- The browser stores the bank's session cookie.
- The user opens `https://evil.com` in another tab.
- JavaScript on the malicious site tries to retrieve the user's banking information.

```mermaid
flowchart LR
    Evil["JS: evil.com"] -->|"Request via the browser"| Bank["bank.com"]
    Bank -->|"HTTP response"| Browser["Browser"]
    Browser -->|"SOP/CORS: access denied"| Block["JavaScript cannot read the data"]
```

If the request carries valid credentials and the browser lets any website read cross-origin responses, the malicious site can access the user's confidential data.

SOP restricts the malicious page’s access to the response. The [[#6. Cookies and cross-origin credentials|bank session example]] shows when the browser can still send the cookie.

### Where CORS comes in

Modern applications often serve the frontend and backend from separate origins.

```text
https://frontend.com  →  https://api.com
```

The two origins differ, yet the frontend needs to read the backend's responses.

**CORS lets a server selectively allow cross-origin reads that SOP would otherwise restrict.**

SOP still allows many cross-origin requests. A page can submit an HTML form, load an image, or send certain JavaScript requests to another origin. Sending a request and reading the response are separate operations.

## 4. GET requests and response access

### The request from frontend.com

The following JavaScript requests the user list and logs the result.

```javascript
fetch("https://api.com/users")
    .then(response => response.json())
    .then(data => console.log(data))
    .catch(error => console.error(error))
```

The browser builds an HTTP request. Here is a simplified HTTP/1.1 representation.

```http
GET /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
```

- `Host` identifies the target HTTP server.
- `Origin` identifies the origin of the context that initiated the request.

### Allowed origin

The server returns the following response.

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://frontend.com

{"users": ["Alex", "John"]}
```

The browser checks this header.

```http
Access-Control-Allow-Origin: https://frontend.com
```

If the CORS checks pass, JavaScript receives a `Response` object and can read the response body.

### Missing permission

The server returns the same data.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"users": ["Alex", "John"]}
```

This time the `Access-Control-Allow-Origin` header is missing.

The backend processed the request and returned `200 OK`. The browser received the response but withheld it from JavaScript. The `fetch()` promise rejects with a `TypeError`, which looks like a network error to the caller.

The browser can make this decision as soon as it checks the headers. It can stop processing the response before downloading and storing the entire body.

### What JavaScript sees

```mermaid
sequenceDiagram
    participant JS as JavaScript
    participant B as Browser
    participant API as Backend
    JS->>B: fetch(URL)
    B->>API: GET + Origin
    API-->>B: 200 OK + HTTP headers
    alt CORS check passes
        B-->>JS: Response
    else CORS check fails
        B-->>JS: TypeError / network error
    end
```

> [!important] CORS errors and HTTP errors are separate
> The server can process a request successfully and return 200 OK while JavaScript receives no response. Conversely, if the CORS checks pass, JavaScript can read a response with an HTTP status of 401, 403, or 500. The status of the actual response alone does not determine whether it passes CORS.

## 5. Preflight checks for a JSON POST

In the previous example, the browser sent the GET request immediately. For some cross-origin requests, the browser first checks permissions through a **preflight** request.

### When the browser can skip preflight

Under the standard rules, a cross-origin `fetch()` request can skip preflight when all of the following conditions hold.

- The method is GET, HEAD, or POST.
- The headers set by the application meet the rules for CORS-safelisted request headers.
- If the application sets `Content-Type`, its media type must be one of the following.
  - `application/x-www-form-urlencoded`
  - `multipart/form-data`
  - `text/plain`
- No other condition triggers a preflight. For example, a streaming request body would require one.

These requests are often called **simple requests**.

### What triggers preflight

- Cross-origin PUT, PATCH, and DELETE requests.
- An `Authorization` header set by JavaScript.
- A custom header such as `X-Request-ID`.
- A POST request with `Content-Type: application/json`.

### Why this POST needs permission

Suppose JavaScript sends a POST request with a JSON body.

```javascript
fetch("https://api.com/users", {
    method: "POST",
    headers: {
        "Content-Type": "application/json"
    },
    body: JSON.stringify({ name: "Alex" })
})
```

The media type `application/json` falls outside the list of content types allowed for a simple request.

### Step 1. Check permissions with OPTIONS

The browser first sends this request.

```http
OPTIONS /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: content-type
```

The server responds with the permissions it grants.

```http
HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Methods: POST
Access-Control-Allow-Headers: Content-Type
Access-Control-Max-Age: 600
```

The browser can store a successful preflight result in a dedicated cache. `Access-Control-Max-Age` specifies how long the permission lasts in seconds. The browser may impose a shorter upper limit.

### Step 2. Send the POST and check its response

Once the preflight succeeds, the browser sends the actual request.

```http
POST /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
Content-Type: application/json

{"name":"Alex"}
```

The server returns the following response.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Access-Control-Allow-Origin: https://frontend.com

{"name":"Alex"}
```

The actual response must also pass the CORS check.

### What happens if a check fails

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as Backend
    B->>API: OPTIONS /users + Origin + Method + Headers
    API-->>B: Allow-Origin + Allow-Methods + Allow-Headers
    alt Preflight succeeds
        B->>API: POST /users + JSON
        API-->>B: 201 Created + CORS headers
        Note over B: Check the actual response
    else Preflight fails
        Note over B: POST is never sent
    end
```

| Where the check fails | Did the server receive the actual request? | What JavaScript sees |
|---|---|---|
| Response to a simple `GET` | Yes. The browser sent it immediately. | A rejected `fetch()` promise. |
| Response to `OPTIONS` | No. Only the preflight reached the server. | A rejected `fetch()` promise. |
| Response to `POST` after a successful preflight | Yes. The server may already have created Alex’s record. | A rejected `fetch()` promise. |

## 6. Cookies and cross-origin credentials

**CORS controls whether JavaScript can read the response. Cookie policies control how the browser uses cookies.**

### How the bank sets a session cookie

Suppose a user signs in to `https://bank.com`.

The server sets a cookie in its response.

```http
HTTP/1.1 200 OK
Set-Cookie: session_id=abc123; HttpOnly; Secure; SameSite=None; Path=/
```

The browser stores the cookie's name, value, and attributes.

On a subsequent request that meets the cookie's conditions, the browser sends the following headers.

```http
GET /accounts HTTP/1.1
Host: bank.com
Cookie: session_id=abc123
```

The backend uses the session ID to identify the user.

The browser uses attributes such as `HttpOnly`, `Secure`, and `SameSite` to decide how to store and send the cookie. It does not send those attributes back in the `Cookie` header.

### How fetch chooses credentials

| Value | Behavior |
|---|---|
| `omit` | Omit credentials that the browser would otherwise attach automatically and ignore `Set-Cookie` in the response. |
| `same-origin` | Use credentials for same-origin requests only. This is the default. |
| `include` | Allow credentials on cross-origin requests as well, subject to other browser policies. |

### Can evil.com read the bank’s cookie?

Not directly. A page on the unrelated domain `evil.com` cannot read the bank's cookie through `document.cookie`.

Two separate actions matter here.

1. **JavaScript reads the cookie value.**
2. **The browser automatically includes the cookie in an HTTP request.**

JavaScript on the malicious site can initiate a request to the bank.

```javascript
fetch("https://bank.com/accounts", {
    credentials: "include"
})
```

The `credentials: "include"` option allows the browser to use eligible credentials in a cross-origin request.

If the cookie meets the domain, path, `Secure`, `SameSite`, and other browser policy requirements, the browser adds it to the request.

```http
GET /accounts HTTP/1.1
Host: bank.com
Origin: https://evil.com
Cookie: session_id=abc123
```

This example assumes that the browser's cookie policies permit the cookie to be sent. Third-party cookie restrictions and other browser rules can prevent it from being sent independently of CORS.

```mermaid
sequenceDiagram
    participant JS as JS on evil.com
    participant B as Browser
    participant Bank as bank.com
    JS->>B: fetch(accounts, credentials: include)
    Note over B: Check whether the cookie is eligible
    B->>Bank: GET + eligible session cookie
    Note over Bank: Validate the session
    Bank-->>B: HTTP response
    Note over B: Check CORS
    B-->>JS: Error if permission is missing
```

The attacker never read the cookie. The browser included it in the request automatically.

### Can evil.com read the account data?

If the bank returns account data without granting CORS permission to `evil.com`, the malicious page's JavaScript cannot read that data.

To let a trusted page at `https://frontend.com` read a cross-origin response with `credentials: "include"`, the server must return both headers below.

```http
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Credentials: true
```

These headers cannot force the browser to send cookies. Separate rules govern that decision, including the credentials mode and the cookie's attributes.

## 7. Why curl can read a blocked response

You can call the same API directly.

```bash
curl -i https://api.com/users
```

You can receive JSON even when the server returns no CORS headers.

| HTTP client | Enforces the browser's CORS policy? |
|---|---|
| Chrome / Firefox | Yes |
| JavaScript using the browser's `fetch()` | Yes |
| curl | No |
| Python requests / httpx | No |
| Postman Desktop | No |
| Server-side application | No, unless it implements similar restrictions itself. |

### Can a client forge the Origin header?

Yes. A standalone HTTP client can construct a request like this one.

```bash
curl -i https://api.com/users \
  -H "Origin: https://frontend.com"
```

The server receives the `Origin` header supplied by the sender.

- `Origin` cannot prove a client's identity.
- `Origin` cannot serve as an authorization token.
- CORS does not prevent arbitrary HTTP clients from contacting the server.
- The server must never grant access to private data solely because the `Origin` header matches an entry in its allowlist.

## 8. CORS header reference

### Headers the browser sends

| Header | Purpose |
|---|---|
| `Origin` | Identifies the origin that initiated the request. |
| `Access-Control-Request-Method` | Names the method the browser intends to use after preflight. |
| `Access-Control-Request-Headers` | Lists the request headers the browser needs permission to send. |

### Headers the server returns

| Header | Purpose |
|---|---|
| `Access-Control-Allow-Origin` | Specifies one allowed origin or a wildcard for eligible requests without credentials. |
| `Access-Control-Allow-Methods` | Lists allowed methods. |
| `Access-Control-Allow-Headers` | Lists allowed request headers. |
| `Access-Control-Allow-Credentials` | Allows JavaScript to read the response when the request includes credentials. Its value must be `true`. |
| `Access-Control-Expose-Headers` | Lists additional response headers that JavaScript may read. |
| `Access-Control-Max-Age` | Specifies how long the browser may cache the preflight result, in seconds. |

### When a wildcard works

```http
Access-Control-Allow-Origin: *
```

For a CORS request whose credentials mode is anything other than `include`, this header allows any origin to read the response.

With `credentials: "include"`, the server must specify the exact origin instead of `*` and explicitly allow credentials.

```http
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Credentials: true
```

### How to allow several origins

`Access-Control-Allow-Origin` cannot contain a comma-separated list of origins. A server that allows several origins checks the incoming `Origin` and returns the single matching value. When the response depends on that header, the server should use `Vary: Origin` so HTTP caches can distinguish responses for different origins.
