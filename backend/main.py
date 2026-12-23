from datetime import UTC, datetime, timedelta
from typing import Annotated

import armazenamento
import processamento
from fastapi import Body, FastAPI, HTTPException, Query
from modelos import Alerta, Leitura, LeituraEntrada, Medidor, Rejeicao, RespostaEnvio
from pydantic import ValidationError

app = FastAPI(title="ApexVisão API")

MAX_POR_LOTE = 30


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


@app.post("/api/leituras", response_model=RespostaEnvio)
def receber_leituras(corpo: Annotated[dict | list[dict], Body()]):
    itens = corpo if isinstance(corpo, list) else [corpo]
    if len(itens) > MAX_POR_LOTE:
        raise HTTPException(status_code=413, detail=f"Envie no máximo {MAX_POR_LOTE} leituras por vez")

    resposta = RespostaEnvio()

    for indice, item in enumerate(itens):
        try:
            entrada = LeituraEntrada.model_validate(item)
            leitura = processamento.converter(entrada)
        except ValidationError as erro:
            motivo = "; ".join(
                f"{'.'.join(str(parte) for parte in e['loc'])}: {e['msg']}" for e in erro.errors()
            )
            resposta.rejeitadas.append(Rejeicao(indice=indice, motivo=motivo))
            continue
        except ValueError as erro:
            resposta.rejeitadas.append(Rejeicao(indice=indice, motivo=str(erro)))
            continue

        chave = (entrada.id, entrada.ts, entrada.seq)
        if armazenamento.guardar_leitura(leitura, chave):
            resposta.aceitas += 1
            processamento.avaliar_fluxo(leitura)
        else:
            resposta.duplicadas += 1

    return resposta


@app.get("/api/leituras", response_model=list[Leitura])
def listar_leituras(
    minutos: Annotated[int, Query(ge=1, le=24 * 60)] = 120,
    medidor: str | None = None,
):
    desde = datetime.now(UTC) - timedelta(minutes=minutos)
    return armazenamento.listar_leituras(desde, medidor)


@app.get("/api/leituras/ultimas", response_model=list[Leitura])
def ultimas_leituras():
    return armazenamento.ultimas_leituras()


@app.get("/api/alertas", response_model=list[Alerta])
def listar_alertas():
    processamento.avaliar_sem_sinal()
    return armazenamento.listar_alertas()