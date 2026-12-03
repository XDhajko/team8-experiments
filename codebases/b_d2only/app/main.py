from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from .katalog.routes import router as catalog
from .objednavky.routes import router as orders
from .platby.routes import router as payments
from .sklad.routes import router as stock
from .uctovnictvo.routes import router as accounting
from .web import ApiError, api_error, invalid_request

app = FastAPI()
app.add_exception_handler(ApiError, api_error)
app.add_exception_handler(RequestValidationError, invalid_request)

for router in (catalog, stock, orders, payments, accounting):
    app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
