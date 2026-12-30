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
