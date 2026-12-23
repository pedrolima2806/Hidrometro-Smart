import armazenamento
from fastapi import FastAPI, HTTPException
from modelos import Medidor

app = FastAPI(title="ApexVisão API")


@app.get("/api/health_check")
def health_check():
    return {"status": "ok"}


@app.get("/api/medidores", response_model=list[Medidor])
def listar_medidores():
    return armazenamento.listar_medidores()


@app.get("/api/medidores/{medidor_id}", response_model=Medidor)
def buscar_medidor(medidor_id: str):
    medidor = armazenamento.buscar_medidor(medidor_id)
    if medidor is None:
        raise HTTPException(status_code=404, detail=f"Medidor {medidor_id} não encontrado")
    return medidor