from fastapi import FastAPI

app = FastAPI()

@app.get("/api/health")
async def example():
    return {"status": "ok"}