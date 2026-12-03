import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.imports.domain.exceptions import ImportNotFound
from src.imports.presentation.api.routes import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="File Import Service")
app.include_router(router)


@app.exception_handler(ImportNotFound)
async def import_not_found(request: Request, error: ImportNotFound):
    return JSONResponse({"detail": str(error)}, status_code=404)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy", "service": "file-import-service"}
