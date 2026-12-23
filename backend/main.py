import os
from datetime import UTC, datetime, timedelta
from typing import Annotated

import armazenamento
import processamento
import seguranca
from fastapi import Body, Cookie, Depends, FastAPI, HTTPException, Query, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from modelos import (
    Alerta,
    Leitura,
    LeituraEntrada,
    LoginEntrada,
    Medidor,
    Rejeicao,
    RespostaEnvio,
    Usuario,
)
from pydantic import ValidationError

app = FastAPI(title="ApexVisão API")

MAX_POR_LOTE = 30


esquema_dispositivo = HTTPBearer(auto_error=False, description="Chave da ESP do medidor")


def dispositivo_autenticado(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(esquema_dispositivo)],
) -> str:
    """Confere a chave enviada pela ESP e devolve o id do medidor dono dela."""
    if credenciais is None:
        raise HTTPException(status_code=401, detail="Chave do dispositivo ausente")
    medidor_id = armazenamento.medidor_da_chave(seguranca.hash_chave(credenciais.credentials))
    if medidor_id is None:
        raise HTTPException(status_code=401, detail="Chave do dispositivo inválida")
    return medidor_id

#  Login no site

COOKIE_SESSAO = "apex_sessao"
DURACAO_SESSAO = timedelta(days=7)
# Em produção (HTTPS), rode com APEX_COOKIE_SEGURO=1 para o cookie só trafegar criptografado.
COOKIE_SEGURO = os.environ.get("APEX_COOKIE_SEGURO") == "1"


def usuario_logado(
    apex_sessao: Annotated[str | None, Cookie(include_in_schema=False)] = None,
) -> Usuario:
    """Confere o cookie de sessão e devolve o usuário. Sem sessão válida: 401."""
    if apex_sessao is None:
        raise HTTPException(status_code=401, detail="Faça login para continuar")
    usuario = armazenamento.usuario_da_sessao(seguranca.hash_chave(apex_sessao))
    if usuario is None:
        raise HTTPException(status_code=401, detail="Sessão expirada. Faça login de novo")
    return usuario


@app.post("/api/login", response_model=Usuario)
def login(dados: LoginEntrada, response: Response):
    encontrado = armazenamento.usuario_para_login(dados.email)
    if encontrado is None or not seguranca.conferir_senha(dados.senha, encontrado[1]):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
    usuario = encontrado[0]

    sessao = seguranca.nova_chave()
    armazenamento.criar_sessao(
        seguranca.hash_chave(sessao), usuario.id, datetime.now(UTC) + DURACAO_SESSAO
    )
    response.set_cookie(
        COOKIE_SESSAO,
        sessao,
        max_age=int(DURACAO_SESSAO.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=COOKIE_SEGURO,
    )
    return usuario


@app.post("/api/logout", status_code=204)
def logout(
    response: Response,
    apex_sessao: Annotated[str | None, Cookie(include_in_schema=False)] = None,
):
    if apex_sessao is not None:
        armazenamento.apagar_sessao(seguranca.hash_chave(apex_sessao))
    response.delete_cookie(COOKIE_SESSAO)


@app.get("/api/eu", response_model=Usuario)
def eu(usuario: Annotated[Usuario, Depends(usuario_logado)]):
    return usuario


LOGADO = [Depends(usuario_logado)]


#  Rotas 

@app.get("/api/health_check")
def health_check():
    return {"status": "ok"}


@app.get("/api/medidores", response_model=list[Medidor], dependencies=LOGADO)
def listar_medidores():
    return armazenamento.listar_medidores()


@app.get("/api/medidores/{medidor_id}", response_model=Medidor, dependencies=LOGADO)
def buscar_medidor(medidor_id: str):
    medidor = armazenamento.buscar_medidor(medidor_id)
    if medidor is None:
        raise HTTPException(status_code=404, detail=f"Medidor {medidor_id} não encontrado")
    return medidor


@app.post("/api/leituras", response_model=RespostaEnvio)
def receber_leituras(
    corpo: Annotated[dict | list[dict], Body()],
    medidor_id: Annotated[str, Depends(dispositivo_autenticado)],
):
    itens = corpo if isinstance(corpo, list) else [corpo]
    if len(itens) > MAX_POR_LOTE:
        raise HTTPException(status_code=413, detail=f"Envie no máximo {MAX_POR_LOTE} leituras por vez")

    resposta = RespostaEnvio()

    for indice, item in enumerate(itens):
        try:
            entrada = LeituraEntrada.model_validate(item)
            if entrada.id != medidor_id:
                raise ValueError(f"medidor {entrada.id} não corresponde à chave do dispositivo")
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


@app.get("/api/leituras", response_model=list[Leitura], dependencies=LOGADO)
def listar_leituras(
    minutos: Annotated[int, Query(ge=1, le=24 * 60)] = 120,
    medidor: str | None = None,
):
    desde = datetime.now(UTC) - timedelta(minutes=minutos)
    return armazenamento.listar_leituras(desde, medidor)


@app.get("/api/leituras/ultimas", response_model=list[Leitura], dependencies=LOGADO)
def ultimas_leituras():
    return armazenamento.ultimas_leituras()


@app.get("/api/alertas", response_model=list[Alerta], dependencies=LOGADO)
def listar_alertas():
    processamento.avaliar_sem_sinal()
    return armazenamento.listar_alertas()