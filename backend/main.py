from fastapi import FastAPI

app = FastAPI(title="ApexVisão API")

@app.get("/api/health_check")
def health_check():
    return {"status": "ok"}