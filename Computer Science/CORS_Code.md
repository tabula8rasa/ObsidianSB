## Пример реализации CORS на FastAPI

Команды для запуска сервера и клиентов в 4 разных терминалах через `uvicorn`

```bash
python -m uvicorn backend:app --port 8888
```

```bash
python -m http.server 5501
```

```bash
python -m http.server 5502
```

```bash
python -m http.server 5503
```

---

### Backend

```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

api = FastAPI(title="CORS demo: products")

# Разные правила CORS для разных фронтендов.
# CORSMiddleware сам обрабатывает OPTIONS (preflight) и CORS-заголовки.
CORS_CONFIG = {
    "http://localhost:5501": ["GET", "POST", "PUT", "PATCH", "DELETE"],
    "http://localhost:5503": ["GET", "POST"],
}


class CorsByOrigin:
    """Выбирает CORSMiddleware по Origin; сам CORS не реализует."""

    def __init__(self, fastapi_app: FastAPI):
        self.fastapi_app = fastapi_app
        self.handlers = {
            origin: CORSMiddleware(
                app=fastapi_app,
                allow_origins=[origin],
                allow_methods=methods,
                allow_headers=["Content-Type"],
                max_age=600,
            )
            for origin, methods in CORS_CONFIG.items()
        }

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.fastapi_app(scope, receive, send)

        # Origin автоматически отправляет браузер. curl может его подделать:
        # CORS не является авторизацией на сервере.
        headers = dict(scope.get("headers", []))
        origin = headers.get(b"origin", b"").decode("latin-1")
        handler = self.handlers.get(origin, self.fastapi_app)
        return await handler(scope, receive, send)


class Product(BaseModel):
    name: str
    price: float = Field(ge=0)


class ProductPatch(BaseModel):
    name: str | None = None
    price: float | None = Field(default=None, ge=0)


products = {
    1: {"name": "Гидромолот", "price": 120000},
    2: {"name": "Ковш", "price": 45000},
    3: {"name": "Пика", "price": 9000},
}


def get_product(product_id: int):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return products[product_id]


@api.get("/products")
def list_products():
    return products


@api.get("/products/{product_id}")
def read_product(product_id: int):
    return get_product(product_id)


@api.post("/products", status_code=201)
def create_product(product: Product):
    product_id = max(products, default=0) + 1
    products[product_id] = product.model_dump()
    return {"id": product_id, **products[product_id]}


@api.put("/products/{product_id}")
def replace_product(product_id: int, product: Product):
    get_product(product_id)
    products[product_id] = product.model_dump()
    return {"id": product_id, **products[product_id]}


@api.patch("/products/{product_id}")
def update_product(product_id: int, patch: ProductPatch):
    existing = get_product(product_id)
    existing.update(patch.model_dump(exclude_unset=True))
    return {"id": product_id, **existing}


@api.delete("/products/{product_id}")
def delete_product(product_id: int):
    get_product(product_id)
    del products[product_id]
    return {"deleted_id": product_id}


# Сохраняем прежнюю команду запуска: uvicorn backend:app --port 8000
app = CorsByOrigin(api)
```

### Fronend_All

```html
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Frontend A — полный доступ</title>
  <style>
    body { font: 16px/1.5 system-ui, sans-serif; max-width: 700px; margin: 40px auto; padding: 0 16px; }
    input { padding: 8px; width: 130px; margin: 4px; }
    button { padding: 9px 13px; margin: 4px; cursor: pointer; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f1f2f5; color: #222; padding: 16px; border-radius: 8px; min-height: 90px; }
    .note { padding: 12px; border-left: 4px solid #2b9d68; background: #f1f2f5; color: #222; }
  </style>
</head>
<body>
  <h1>Frontend A — полный доступ</h1>
  <p class="note">Разрешены GET, POST, PUT, PATCH, DELETE.</p>
  <p>Текущий Origin: <strong id="origin"></strong></p>
  <label>ID <input id="id" type="number" min="1" value="1"></label>
  <label>Название <input id="name" value="Новый товар"></label>
  <label>Цена <input id="price" type="number" min="0" value="1000"></label>
  <div>
    <button onclick="request('GET', '/products')">GET все</button>
    <button onclick="request('GET', '/products/' + idValue())">GET по ID</button>
    <button onclick="request('POST', '/products')">POST создать</button>
    <button onclick="request('PUT', '/products/' + idValue())">PUT заменить</button>
    <button onclick="request('PATCH', '/products/' + idValue())">PATCH изменить цену</button>
    <button onclick="request('DELETE', '/products/' + idValue())">DELETE удалить</button>
  </div>
  <h3>Результат fetch()</h3>
  <pre id="result">Нажми любую кнопку. Ошибки CORS смотри также в DevTools → Console / Network.</pre>
  <script>
    const API = 'http://localhost:8888';
    document.getElementById('origin').textContent = location.origin;
    const idValue = () => document.getElementById('id').value;
    const payload = () => ({
      name: document.getElementById('name').value,
      price: Number(document.getElementById('price').value)
    });

    async function request(method, path) {
      const output = document.getElementById('result');
      output.textContent = `${method} ${path} → запрос...`;
      const options = { method };
      if (['POST', 'PUT', 'PATCH'].includes(method)) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(method === 'PATCH' ? { price: payload().price } : payload());
      }
      try {
        const response = await fetch(API + path, options);
        const text = await response.text();
        output.textContent = `${method} ${path}
HTTP ${response.status}
${text}`;
      } catch (error) {
        output.textContent = `${method} ${path}
${error.name}: ${error.message}

Проверь DevTools → Console. Если сервер запущен, это может быть блокировка CORS.`;
      }
    }
  </script>
</body>
</html>
```
### Fronend_None

```html
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Frontend B — без доступа</title>
  <style>
    body { font: 16px/1.5 system-ui, sans-serif; max-width: 700px; margin: 40px auto; padding: 0 16px; }
    input { padding: 8px; width: 130px; margin: 4px; }
    button { padding: 9px 13px; margin: 4px; cursor: pointer; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f1f2f5; color: #222; padding: 16px; border-radius: 8px; min-height: 90px; }
    .note { padding: 12px; border-left: 4px solid #d94848; background: #f1f2f5; color: #222; }
  </style>
</head>
<body>
  <h1>Frontend B — без доступа</h1>
  <p class="note">CORS не разрешает ни один метод. GET может дойти до сервера, но браузер не отдаст ответ JavaScript.</p>
  <p>Текущий Origin: <strong id="origin"></strong></p>
  <label>ID <input id="id" type="number" min="1" value="1"></label>
  <label>Название <input id="name" value="Новый товар"></label>
  <label>Цена <input id="price" type="number" min="0" value="1000"></label>
  <div>
    <button onclick="request('GET', '/products')">GET все</button>
    <button onclick="request('GET', '/products/' + idValue())">GET по ID</button>
    <button onclick="request('POST', '/products')">POST создать</button>
    <button onclick="request('PUT', '/products/' + idValue())">PUT заменить</button>
    <button onclick="request('PATCH', '/products/' + idValue())">PATCH изменить цену</button>
    <button onclick="request('DELETE', '/products/' + idValue())">DELETE удалить</button>
  </div>
  <h3>Результат fetch()</h3>
  <pre id="result">Нажми любую кнопку. Ошибки CORS смотри также в DevTools → Console / Network.</pre>
  <script>
    const API = 'http://localhost:8888';
    document.getElementById('origin').textContent = location.origin;
    const idValue = () => document.getElementById('id').value;
    const payload = () => ({
      name: document.getElementById('name').value,
      price: Number(document.getElementById('price').value)
    });

    async function request(method, path) {
      const output = document.getElementById('result');
      output.textContent = `${method} ${path} → запрос...`;
      const options = { method };
      if (['POST', 'PUT', 'PATCH'].includes(method)) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(method === 'PATCH' ? { price: payload().price } : payload());
      }
      try {
        const response = await fetch(API + path, options);
        const text = await response.text();
        output.textContent = `${method} ${path}
HTTP ${response.status}
${text}`;
      } catch (error) {
        output.textContent = `${method} ${path}
${error.name}: ${error.message}

Проверь DevTools → Console. Если сервер запущен, это может быть блокировка CORS.`;
      }
    }
  </script>
</body>
</html>
```
### Fronend_partial

```html
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Frontend C — частичный доступ</title>
  <style>
    body { font: 16px/1.5 system-ui, sans-serif; max-width: 700px; margin: 40px auto; padding: 0 16px; }
    input { padding: 8px; width: 130px; margin: 4px; }
    button { padding: 9px 13px; margin: 4px; cursor: pointer; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f1f2f5; color: #222; padding: 16px; border-radius: 8px; min-height: 90px; }
    .note { padding: 12px; border-left: 4px solid #e3a122; background: #f1f2f5; color: #222; }
  </style>
</head>
<body>
  <h1>Frontend C — частичный доступ</h1>
  <p class="note">Разрешены только GET и POST. PUT, PATCH и DELETE блокируются браузером на preflight.</p>
  <p>Текущий Origin: <strong id="origin"></strong></p>
  <label>ID <input id="id" type="number" min="1" value="1"></label>
  <label>Название <input id="name" value="Новый товар"></label>
  <label>Цена <input id="price" type="number" min="0" value="1000"></label>
  <div>
    <button onclick="request('GET', '/products')">GET все</button>
    <button onclick="request('GET', '/products/' + idValue())">GET по ID</button>
    <button onclick="request('POST', '/products')">POST создать</button>
    <button onclick="request('PUT', '/products/' + idValue())">PUT заменить</button>
    <button onclick="request('PATCH', '/products/' + idValue())">PATCH изменить цену</button>
    <button onclick="request('DELETE', '/products/' + idValue())">DELETE удалить</button>
  </div>
  <h3>Результат fetch()</h3>
  <pre id="result">Нажми любую кнопку. Ошибки CORS смотри также в DevTools → Console / Network.</pre>
  <script>
    const API = 'http://localhost:8888';
    document.getElementById('origin').textContent = location.origin;
    const idValue = () => document.getElementById('id').value;
    const payload = () => ({
      name: document.getElementById('name').value,
      price: Number(document.getElementById('price').value)
    });

    async function request(method, path) {
      const output = document.getElementById('result');
      output.textContent = `${method} ${path} → запрос...`;
      const options = { method };
      if (['POST', 'PUT', 'PATCH'].includes(method)) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(method === 'PATCH' ? { price: payload().price } : payload());
      }
      try {
        const response = await fetch(API + path, options);
        const text = await response.text();
        output.textContent = `${method} ${path}
HTTP ${response.status}
${text}`;
      } catch (error) {
        output.textContent = `${method} ${path}
${error.name}: ${error.message}

Проверь DevTools → Console. Если сервер запущен, это может быть блокировка CORS.`;
      }
    }
  </script>
</body>
</html>
```