---
title: Cross-Origin Resource Sharing (CORS)
aliases:
  - Cross-Origin Resource Sharing
tags:
  - web
  - http
  - browser
  - security
---

# Cross-Origin Resource Sharing (CORS)

**Cross-Origin Resource Sharing (CORS)** lets a server tell a browser which web pages may read its responses. The server declares the policy in HTTP headers. The browser enforces it.

Imagine opening a product catalog. The page loads, but the product list stays empty. The server log says **200 OK**. The browser reports **Failed to fetch**. Both can be correct.

## Who is talking to whom?

Three participants are involved in loading the catalog.

- The **frontend** is the page you opened. Its JavaScript asks for the product list.
- The **browser** runs that JavaScript, sends network requests, and decides which responses the script can read.
- The **backend** provides an application programming interface (API), a set of addresses where the frontend can request data or make changes.

The page and the API can run on the same computer and still have different **origins**. An origin consists of a **scheme**, a **host**, and a **port**. All three must match. The path after the port identifies a resource and has no effect on the origin.

| Page                  | Requested resource                | Same origin?                                       |
| --------------------- | --------------------------------- | -------------------------------------------------- |
| http://127.0.0.1:5501 | http://127.0.0.1:5501/products    | Yes. Only the path changes.                        |
| http://127.0.0.1:5501 | http://127.0.0.1:8888/products    | No. Different port.                                |
| http://127.0.0.1:5501 | http://localhost:5501/products    | No. Different host name, even on the same machine. |
| https://shop.example  | http://shop.example/products      | No. Different scheme.                              |
| https://shop.example  | https://api.shop.example/products | No. Different subdomain.                           |

The catalog example uses the second row. The page and the API share a host, but the browser treats them as separate origins because their ports differ.

## Why the browser checks the origin

Suppose you are signed in to webmail and open an unrelated website in another tab. If your browser sends your mail session cookie with a request from that site, the mail server may recognize you. Should the other site's JavaScript be able to read your inbox?

The **same-origin policy** normally prevents that read. It also explains why a legitimate shop page needs permission to read a separate catalog API, even when the same company owns both.

CORS lets the API grant that permission selectively. A public catalog may share prices with any website. A customer's order history needs tighter rules and a separate check that the customer owns those orders.

## Two questions the browser answers

1. **May I send the intended request immediately?** Some requests require a preliminary check called a *preflight*.
2. **May I give the response to this page's JavaScript?** The browser checks the actual response even after a successful preflight.

An HTTP **header** is a named piece of information sent alongside a request or response. The following two cases show when the browser reads those headers and what it does with them.

### Reading the catalog without a preflight

A page on port **5502** asks the API on port **8888** for the product list. The request uses GET with no custom headers.

1. The browser sends the GET immediately. The **Origin** header identifies the page on port 5502.
2. The API finds the products and returns **200 OK** with the list.
3. The browser checks **Access-Control-Allow-Origin** on the response. The API has not granted this page access.
4. JavaScript receives a network error. It cannot inspect the response body or even read the HTTP status.

This explains the empty catalog. The server completed its work, but the page could not use the result. If the same page were served from an allowed origin, the browser could expose the list.

### Changing a price with a preflight

A page on port **5503** asks to change the price of product 1 using PATCH. The browser first checks whether the API permits that kind of request from this page.

1. The browser sends **OPTIONS** to the product address. It identifies the page's origin, the intended PATCH method, and the request headers it plans to use. The new price stays in the browser for now.
2. The API allows this page to use GET and POST. Its preflight response does not approve PATCH.
3. The browser stops. **The API never receives the PATCH**, so the product's price stays unchanged.

On port **5501**, the API approves PATCH. The browser sends the price change, then checks the actual response before showing it to JavaScript.

| Page in the companion demo | Read products with GET | Create a product with a JSON POST | Change a price with PATCH |
| --- | --- | --- | --- |
| Port 5501 | Response readable | Allowed | Allowed |
| Port 5502 | Request arrives, response hidden | Preflight fails | Preflight fails |
| Port 5503 | Response readable | Allowed | Preflight fails |

The companion file **CORS_Demo.py** uses the same API on port 8888 for all three pages. Their different origins explain why the same operation produces different results.

> [!important] A CORS error alone cannot tell you whether the server changed anything.
> A failed preflight stops the intended request. A failed response check can hide the result of an operation that already succeeded. Check which request reached the server before retrying a change.

## What triggers a preflight?

For ordinary cross-origin requests, the browser can skip preflight when the method is **GET, HEAD, or POST** and the headers set by the page meet the browser's safelist rules. If the page specifies a content type, the permitted media types are plain text, URL-encoded form data, and multipart form data.

The useful distinction is between **sending JSON** and **receiving JSON**. JSON is a text format that web applications use to exchange structured data. A plain GET can receive JSON without a preflight. A POST that declares its request body as **application/json** normally triggers one. The browser makes that decision before it sees the response.

PUT, PATCH, DELETE, an explicit **Authorization** header, or a custom request header such as **X-Request-ID** also trigger preflight. Cookies alone do not.

A successful preflight requires a successful HTTP status and the applicable permissions. Browsers can cache that permission for a limited time, so a repeated request may skip OPTIONS. This cache stores permission to send a request, not the product data.

## What changes when the user signs in?

A session cookie lets an API recognize a returning user. Three separate decisions determine whether a web page can use that session across origins.

- **The page** must ask the browser to include credentials on a cross-origin fetch. By default, fetch includes them only for the same origin.
- **The browser** applies cookie rules, including domain, path, Secure, SameSite, and restrictions on third-party cookies. CORS cannot override these rules.
- **The API** must name the exact requesting origin in **Access-Control-Allow-Origin** and return **Access-Control-Allow-Credentials** with the value **true** for JavaScript to read a credentialed response. The wildcard ***** cannot grant this access.

A cross-origin preflight normally carries no session cookies. Requiring a signed-in session on OPTIONS can block the actual request before the user has a chance to authenticate it.

## Reading the headers

| Header | Sent by | Question it answers |
| --- | --- | --- |
| Origin | Browser | Which origin loaded the page? |
| Access-Control-Request-Method | Browser on preflight | Which method does the page intend to use? |
| Access-Control-Request-Headers | Browser on preflight | Which request headers need approval? |
| Access-Control-Allow-Origin | API | Which origin may read this response? |
| Access-Control-Allow-Methods | API on preflight | Which methods does the API approve? |
| Access-Control-Allow-Headers | API on preflight | Which request headers may the page send? |
| Access-Control-Max-Age | API on preflight | How many seconds may the browser remember the approval, subject to its own limit? |
| Access-Control-Allow-Credentials | API | May the browser expose the response when credentials are included? |
| Access-Control-Expose-Headers | API | Which additional response headers may JavaScript read? |
| Vary: Origin | API | Should a cache distinguish responses according to the requesting origin? |

**Allow-Headers** concerns what the page sends. **Expose-Headers** concerns what the page can read back. A page might receive the product list but still need explicit permission to read a custom response header containing the total number of products.

## What CORS does and does not protect

CORS also matters for web fonts, JavaScript modules, scripts using cross-origin integrity checks, and images used in canvas or WebGL. A browser can display a cross-origin image while preventing JavaScript from reading its pixels.

CORS governs browser access to responses. Native apps, command-line clients, and backend services can call the API directly and supply their own Origin header. The API must authenticate users and check their permissions on every protected operation.

**Cross-site request forgery (CSRF)** is a separate risk. A malicious page may cause a browser to submit a request with the user's cookies even if the page cannot read the reply. Cookie-based applications need appropriate CSRF defenses for state changes.

## Diagnosing a CORS error

Start in the browser's **Network** panel. The **Console** usually gives a more specific explanation than JavaScript receives.

| What you see | What to check |
| --- | --- |
| OPTIONS returns 401 or 405 | Authentication middleware or routing may be rejecting the preflight. |
| OPTIONS succeeds, but the intended request is missing | Check the allowed origin, method, and request headers, particularly Content-Type for JSON. |
| The API returns 200, but the page cannot read it | Compare the page's exact origin with the response header. Check the credentials policy. |
| The API returns 500, but the browser reports CORS | An error response may lack CORS headers. Inspect the server error first. |
| The wrong origin appears intermittently | A proxy or CDN may have reused another origin's response. Check Vary: Origin. |

An API that trusts several origins should check the incoming origin against its list and return **one matching origin**. Reflecting every origin while permitting credentials can expose private data. Avoid trusting the **null** origin by default. Unrelated local files and sandboxed pages can share that value.

The browser's **no-cors** mode produces an opaque response for cross-origin requests. JavaScript still cannot read the catalog.

## Sources

- [MDN — Cross-Origin Resource Sharing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)
- [WHATWG Fetch Standard — CORS protocol](https://fetch.spec.whatwg.org/#http-cors-protocol)
