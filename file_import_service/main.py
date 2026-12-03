from fastapi import FastAPI

app = FastAPI(title="File Import Service")


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy", "service": "file-import-service"}
