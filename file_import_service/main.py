import logging

from fastapi import FastAPI

from src.imports.presentation.api.error_handlers import register_error_handlers
from src.imports.presentation.api.routes import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="File Import Service")
app.include_router(router)
register_error_handlers(app)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy", "service": "file-import-service"}
