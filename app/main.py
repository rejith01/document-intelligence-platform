from fastapi import FastAPI
app = FastAPI(title="Document Intelligence Platform")

@app.get("/health")
async def health():
    return {"status": "ok"}
