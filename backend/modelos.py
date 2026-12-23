from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

#  Entrada: o que a ESP envia (docs/contrato-leitura) 

class LeituraEntrada(BaseModel):
    v: Literal[1] = 1                       # versão do formato
    id: str = Field(min_length=1)           # id do medidor, ex.: "M01"
    ts: int = Field(gt=0)                   # fim da medição, Unix em segundos (UTC)
    intervalo_ms: int = Field(gt=0)         # duração real da janela de contagem
    pulsos: int = Field(ge=0)               # pulsos contados na janela
    ppv: int = Field(default=2, gt=0)       # pulsos por volta (2 ímãs = 2)
    rpm: float = Field(ge=0)                # calculado pela ESP, só para conferência
    seq: int = Field(ge=0)                  # contador de envios da ESP
    fw: str | None = None                   # versão do firmware (opcional)


#  Saída: o que o site recebe (mesmo formato da api/ do frontend) 

class Medidor(BaseModel):
    id: str
    nome: str
    local: str
    litros_por_volta: float                 # calibração da hélice (vem do M1/MEC)


class Leitura(BaseModel):
    medidorId: str
    horario: datetime
    vazao_lpm: float
    pulsos: int
    rpm: float


class Alerta(BaseModel):
    id: int
    medidorId: str
    tipo: Literal["fluxo-anormal", "sem-sinal"]
    mensagem: str
    inicio: datetime
    fim: datetime | None = None             # None = em andamento


#  Resposta para a ESP 

class Rejeicao(BaseModel):
    indice: int
    motivo: str


class RespostaEnvio(BaseModel):
    aceitas: int = 0
    duplicadas: int = 0
    rejeitadas: list[Rejeicao] = []


#  Acesso ao site 

class Usuario(BaseModel):
    id: int
    email: str
    nome: str


class LoginEntrada(BaseModel):
    email: str = Field(min_length=3)
    senha: str = Field(min_length=1)