# /// script
# requires-python = ">=3.10"
# dependencies = ["fastapi>=0.115,<1", "pydantic>=2,<3", "uvicorn>=0.30,<1"]
# ///
"""Run with: uv run CORS_Demo.py
Or install FastAPI, Pydantic 2, and Uvicorn, then run: python CORS_Demo.py

Open http://127.0.0.1:5501/ and switch between the three pages.
Try GET on port 5502, then PATCH on 5503. Compare the server log with
what JavaScript can read. Stop with Ctrl+C. Products reset on restart.

Local teaching example only. No accounts, secrets, or persistent data.
The application has no authentication. CORS is a browser policy.
"""

from collections import deque
from contextlib import ExitStack
import socket

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.datastructures import Headers, MutableHeaders, QueryParams
import uvicorn


HOST = "127.0.0.1"
API_PORT = 8888
ORIGIN = f"http://{HOST}"
# Same UI on three ports. Each port gives the browser a different origin.
POLICIES = {
    5501: ("Full", ["GET", "POST", "PUT", "PATCH", "DELETE"]),
    5502: ("Blocked", []),
    5503: ("Limited", ["GET", "POST"]),
}

api = FastAPI(title="CORS demo", docs_url=None, redoc_url=None, openapi_url=None)


class Product(BaseModel):
    name: str = Field(min_length=1)
    price: float = Field(ge=0)


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    price: float | None = Field(default=None, ge=0)


products = {
    1: Product(name="Hydraulic breaker", price=120000),
    2: Product(name="Bucket", price=45000),
    3: Product(name="Chisel", price=9000),
}


def lookup(product_id: int) -> Product:
    if product_id not in products:
        raise HTTPException(404, "Product not found")
    return products[product_id]


@api.get("/products")
async def list_products():
    return products


@api.get("/products/{product_id}")
async def read_product(product_id: int):
    return lookup(product_id)


@api.post("/products", status_code=201)
async def create_product(product: Product):
    product_id = max(products, default=0) + 1
    products[product_id] = product
    return {"id": product_id, **product.model_dump()}


@api.put("/products/{product_id}")
async def replace_product(product_id: int, product: Product):
    lookup(product_id)
    products[product_id] = product
    return {"id": product_id, **product.model_dump()}


@api.patch("/products/{product_id}")
async def update_product(product_id: int, patch: ProductPatch):
    product = lookup(product_id)
    changes = patch.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(422, "Provide a name or a price")
    product = product.model_copy(update=changes)
    products[product_id] = product
    return {"id": product_id, **product.model_dump()}


@api.delete("/products/{product_id}")
async def delete_product(product_id: int):
    lookup(product_id)
    del products[product_id]
    return {"deleted_id": product_id}


# Standard middleware validates preflights and adds the response headers.
# A zero max age keeps OPTIONS visible during repeated experiments.
handlers = {
    f"{ORIGIN}:{port}": CORSMiddleware(
        api,
        allow_origins=[f"{ORIGIN}:{port}"],
        allow_methods=methods,
        allow_headers=["Content-Type"],
        max_age=0,
    )
    for port, (_, methods) in POLICIES.items()
    if methods
}
denied = CORSMiddleware(api, allow_origins=[], allow_methods=[], max_age=0)

# The demo's separate log contains only method, path, and status, never a
# response body. A run ID ties the browser's OPTIONS and actual request together.
events = deque(maxlen=100)


async def serve_api(scope, receive, send):
    origin = Headers(scope=scope).get("origin", "")
    handler = handlers.get(origin, denied)
    run_id = QueryParams(scope["query_string"]).get("run")

    async def record(message):
        if message["type"] == "http.response.start":
            headers = MutableHeaders(scope=message)
            headers["Cache-Control"] = "no-store"
            if "origin" not in headers.get("vary", "").lower():
                headers.add_vary_header("Origin")
            if run_id:
                event = f"{scope['method']} {scope['path']} → {message['status']}"
                events.append((origin, run_id, event))
        await send(message)

    await handler(scope, receive, record)


PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CORS lab · @MODE@</title>
<style>
  * {box-sizing:border-box}
  body {margin:0 auto;padding:36px 20px;max-width:940px;background:#f5f6f2;
        color:#192f34;font:16px/1.5 system-ui,sans-serif}
  h1 {margin:0;font-size:32px;letter-spacing:-1px}
  h2 {font-size:17px;margin:0}
  p {margin:10px 0 16px}
  nav,.row {display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}
  a,button {font:inherit;font-weight:600;border:1px solid #a4b9b9;padding:8px 12px;
            color:#14515b;background:white;text-decoration:none;cursor:pointer;border-radius:6px}
  a[aria-current],button:hover {background:#125860;color:white}
  button:disabled {opacity:.5}
  label {flex:1;min-width:110px;font-size:14px}
  input {display:block;padding:8px;width:100%;border:1px solid #a4b9b9;border-radius:5px;font:inherit}
  .panes {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(305px,100%),1fr));gap:12px}
  section {background:white;border:1px solid #d4dfdc;border-radius:8px;padding:16px;min-width:0}
  pre {white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}
  small {color:#45646a}
</style>
<h1>One API, three origins</h1>
<nav aria-label="Choose a page origin">@LINKS@</nav>
<p><b>Page</b> <code id="origin"></code> → <b>API</b> <code>@API@</code></p>
<p>@HINT@</p>
<div class="row">
  <label>Product ID<input id="pid" type="number" min="1" value="1" required></label>
  <label>Name<input id="name" value="New product" required></label>
  <label>Price<input id="price" type="number" min="0" step="any" value="1000" required></label>
</div>
<div class="row">
  <button data-method="GET" id="list">GET all</button>
  <button data-method="GET">GET by ID</button>
  <button data-method="POST">POST create</button>
  <button data-method="PUT">PUT replace</button>
  <button data-method="PATCH">PATCH price</button>
  <button data-method="DELETE">DELETE</button>
</div>
<div class="panes">
  <section><h2>What reached the API</h2>
    <small>Separate server log for this click</small>
    <pre id="log" aria-live="polite">Waiting for a request.</pre></section>
  <section><h2>What JavaScript could read</h2>
    <small>Result of the cross-origin fetch</small>
    <pre id="result" aria-live="polite">Try GET all.</pre></section>
</div>
<p><small>One shared in-memory catalog. Restart the script to reset it.
Open DevTools → Network to inspect the headers.</small></p>
<script>
const el = id => document.getElementById(id);
el("origin").textContent = location.origin;
const buttons = document.querySelectorAll("button");
for (const button of buttons) button.onclick = async () => {
  const method = button.dataset.method;
  const byId = button.id !== "list" && method !== "POST";
  if (byId && !el("pid").reportValidity()) return;
  const path = "/products" + (byId ? "/" + el("pid").value : "");
  const options = {method};
  if (["POST", "PUT", "PATCH"].includes(method)) {
    if (!el("price").reportValidity()) return;
    const product = {price: el("price").valueAsNumber};
    if (method !== "PATCH") {
      if (!el("name").reportValidity()) return;
      product.name = el("name").value;
    }
    options.headers = {"Content-Type": "application/json"};
    options.body = JSON.stringify(product);
  }
  buttons.forEach(b => b.disabled = true);
  const run = crypto.randomUUID();
  el("log").textContent = el("result").textContent = "Waiting…";
  try {
    const response = await fetch("@API@" + path + "?run=" + run, options);
    const data = await response.json();
    el("result").textContent = "HTTP " + response.status + "\n" + JSON.stringify(data, null, 2);
  } catch (err) {
    el("result").textContent = err.message + "\nCheck the browser console and the API log.";
  }
  try {
    const log = await fetch("/trace?run=" + run);
    el("log").textContent = (await log.json()).join("\n") || "No API request recorded.";
  } catch {
    el("log").textContent = "Server log unavailable.";
  } finally {
    buttons.forEach(b => b.disabled = false);
  }
};
</script>
</html>"""


def render_page(port):
    mode, methods = POLICIES[port]
    links = []
    for target, (label, _) in POLICIES.items():
        active = ' aria-current="page"' if target == port else ""
        links.append(f'<a href="{ORIGIN}:{target}/"{active}>{target} · {label}</a>')
    hint = {
        5501: "Try GET all, then PATCH price. Only the second needs an OPTIONS check.",
        5502: "Try GET all. The API replies, but the browser hides the result. Then try PATCH.",
        5503: "Compare POST create and PATCH price. Watch which OPTIONS check succeeds.",
    }[port]
    hint += " Allowed here: " + (", ".join(methods) or "none") + "."
    return (PAGE.replace("@MODE@", mode).replace("@HINT@", hint)
            .replace("@LINKS@", "".join(links)).replace("@API@", f"{ORIGIN}:{API_PORT}"))


async def app(scope, receive, send):
    # One Uvicorn process listens on four loopback sockets. No directory is served.
    if scope["type"] != "http":
        return await api(scope, receive, send)
    port = scope["server"][1]
    if port == API_PORT:
        return await serve_api(scope, receive, send)
    if scope["path"] == "/trace":
        run = QueryParams(scope["query_string"]).get("run")
        response = JSONResponse([msg for src, key, msg in events
                                 if src == f"{ORIGIN}:{port}" and key == run])
    elif scope["path"] == "/":
        response = HTMLResponse(render_page(port))
    else:
        response = HTMLResponse("", status_code=404)
    response.headers["Cache-Control"] = "no-store"
    await response(scope, receive, send)


if __name__ == "__main__":
    with ExitStack() as stack:
        sockets = []
        for port in [API_PORT, *POLICIES]:
            listener = stack.enter_context(socket.socket())
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                listener.bind((HOST, port))
            except OSError as error:
                raise SystemExit(f"Cannot use {HOST}:{port}: {error}") from error
            sockets.append(listener)
        print(f"Open {ORIGIN}:5501/ · Stop with Ctrl+C", flush=True)
        try:
            uvicorn.Server(uvicorn.Config(app, proxy_headers=False, ws="none")).run(sockets=sockets)
        except KeyboardInterrupt:
            pass
