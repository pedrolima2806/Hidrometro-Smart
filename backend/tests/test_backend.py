from datetime import UTC, datetime, timedelta

import armazenamento
import processamento
import pytest
from fastapi.testclient import TestClient
from main import app
from modelos import LeituraEntrada

cliente = TestClient(app)


@pytest.fixture(autouse=True)
def memoria_limpa():
    # cada teste começa com a memória vazia
    armazenamento._leituras.clear()
    armazenamento._chaves_recebidas.clear()
    armazenamento._alertas.clear()


def leitura(medidor="M01", minutos_atras=0, pulsos=186, seq=None):
    ts = int((datetime.now(UTC) - timedelta(minutes=minutos_atras)).timestamp())
    return {
        "id": medidor,
        "ts": ts,
        "intervalo_ms": 60000,
        "pulsos": pulsos,
        "rpm": 93,
        "seq": seq if seq is not None else ts // 60,
    }


# ---------- Conversão ----------


def test_calcula_vazao():
    # 186 pulsos / 2 por volta = 93 voltas em 1 min; 93 x 0,13 L = 12,09 L/min
    assert processamento.calcular_vazao_lpm(186, 2, 60000, 0.13) == 12.09


def test_vazao_usa_a_duracao_real_da_janela():
    # os mesmos pulsos em 30 s dão o dobro da vazão
    assert processamento.calcular_vazao_lpm(186, 2, 30000, 0.13) == 24.18


def test_recusa_medidor_desconhecido():
    entrada = LeituraEntrada(**leitura(medidor="X9"))
    with pytest.raises(ValueError, match="não cadastrado"):
        processamento.converter(entrada)


def test_recusa_horario_no_futuro():
    entrada = LeituraEntrada(**leitura(minutos_atras=-60))
    with pytest.raises(ValueError, match="futuro"):
        processamento.converter(entrada)


# ---------- POST /api/leituras ----------


def test_aceita_e_ignora_duplicada():
    corpo = leitura()
    primeira = cliente.post("/api/leituras", json=corpo)
    segunda = cliente.post("/api/leituras", json=corpo)

    assert primeira.status_code == 200
    assert primeira.json() == {"aceitas": 1, "duplicadas": 0, "rejeitadas": []}
    assert segunda.json()["duplicadas"] == 1


def test_lote_rejeita_so_as_leituras_ruins():
    lote = [leitura(), leitura(pulsos=-3, seq=2), leitura(medidor="X9")]
    resposta = cliente.post("/api/leituras", json=lote).json()

    assert resposta["aceitas"] == 1
    assert [r["indice"] for r in resposta["rejeitadas"]] == [1, 2]


def test_recusa_lote_grande_demais():
    lote = [leitura(seq=i) for i in range(31)]
    assert cliente.post("/api/leituras", json=lote).status_code == 413


# ---------- GET /api/leituras ----------


def test_historico_vem_em_ordem_de_horario():
    # enviadas fora de ordem, como num reenvio depois de queda de rede
    cliente.post("/api/leituras", json=[leitura(minutos_atras=1), leitura(minutos_atras=5)])
    historico = cliente.get("/api/leituras").json()

    horarios = [item["horario"] for item in historico]
    assert horarios == sorted(horarios)


def test_ultimas_leituras_uma_por_medidor():
    cliente.post(
        "/api/leituras",
        json=[leitura(minutos_atras=5), leitura(minutos_atras=1), leitura(medidor="M02")],
    )
    ultimas = {item["medidorId"]: item for item in cliente.get("/api/leituras/ultimas").json()}

    historico_m01 = cliente.get("/api/leituras", params={"medidor": "M01"}).json()

    assert set(ultimas) == {"M01", "M02"}
    assert ultimas["M01"] == historico_m01[-1]  # a mais recente, não a última enviada


# ---------- Alertas ----------


def test_fluxo_anormal_abre_e_fecha():
    cliente.post("/api/leituras", json=leitura(minutos_atras=3, pulsos=700))  # 45,5 L/min
    cliente.post("/api/leituras", json=leitura(minutos_atras=2, pulsos=720))  # continua alto
    abertos = cliente.get("/api/alertas").json()
    assert len(abertos) == 1
    assert abertos[0]["tipo"] == "fluxo-anormal"
    assert abertos[0]["fim"] is None

    cliente.post("/api/leituras", json=leitura(minutos_atras=1, pulsos=180))  # voltou ao normal
    assert cliente.get("/api/alertas").json()[0]["fim"] is not None


def test_leitura_antiga_reenviada_nao_fecha_alerta():
    cliente.post("/api/leituras", json=leitura(minutos_atras=1, pulsos=700))
    cliente.post("/api/leituras", json=leitura(minutos_atras=30, pulsos=180))
    assert cliente.get("/api/alertas").json()[0]["fim"] is None


def test_sem_sinal_abre_e_fecha():
    cliente.post("/api/leituras", json=leitura(medidor="M03", minutos_atras=15))
    alertas = cliente.get("/api/alertas").json()
    assert [(a["medidorId"], a["tipo"], a["fim"]) for a in alertas] == [("M03", "sem-sinal", None)]

    cliente.post("/api/leituras", json=leitura(medidor="M03"))
    assert cliente.get("/api/alertas").json()[0]["fim"] is not None
