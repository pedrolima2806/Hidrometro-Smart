from datetime import UTC, datetime, timedelta

import armazenamento
import banco
import processamento
import pytest
import seguranca
from fastapi.testclient import TestClient
from main import app
from modelos import LeituraEntrada

cliente = TestClient(app)

MEDIDORES = ("M01", "M02", "M03", "M04")
CHAVES: dict[str, str] = {}
EMAIL, SENHA = "sindico@teste.com", "senha-de-teste"


@pytest.fixture(autouse=True)
def banco_limpo():
    """Cada teste usa um banco novo, em memória, e cada medidor ganha uma chave de ESP."""
    banco.usar(banco.conectar(":memory:"))
    for medidor in MEDIDORES:
        CHAVES[medidor] = seguranca.nova_chave()
        armazenamento.salvar_chave_dispositivo(medidor, seguranca.hash_chave(CHAVES[medidor]))
    # e o cliente de teste entra no site com um usuário
    armazenamento.criar_usuario(EMAIL, "Síndico", seguranca.hash_senha(SENHA))
    cliente.cookies.clear()
    assert cliente.post("/api/login", json={"email": EMAIL, "senha": SENHA}).status_code == 200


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


def enviar(corpo, chave=None):
    """POST /api/leituras como a ESP faz: com a chave do medidor da (primeira) leitura."""
    if chave is None:
        primeira = corpo[0] if isinstance(corpo, list) else corpo
        chave = CHAVES[primeira["id"]]
    return cliente.post("/api/leituras", json=corpo, headers={"Authorization": f"Bearer {chave}"})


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


# ---------- Chave da ESP (R33) ----------


def test_recusa_envio_sem_chave():
    resposta = cliente.post("/api/leituras", json=leitura())
    assert resposta.status_code == 401


def test_recusa_chave_invalida():
    assert enviar(leitura(), chave="chave-inventada").status_code == 401


def test_chave_so_vale_para_o_proprio_medidor():
    # a chave do M01 não pode enviar leituras do M02
    resposta = enviar(leitura(medidor="M02"), chave=CHAVES["M01"]).json()
    assert resposta["aceitas"] == 0
    assert "chave" in resposta["rejeitadas"][0]["motivo"]


def test_trocar_a_chave_invalida_a_antiga():
    antiga = CHAVES["M01"]
    armazenamento.salvar_chave_dispositivo("M01", seguranca.hash_chave(seguranca.nova_chave()))
    assert enviar(leitura(), chave=antiga).status_code == 401


def test_banco_guarda_so_o_hash_da_chave():
    with banco.transacao() as bd:
        guardado = bd.execute("SELECT token_hash FROM dispositivos WHERE medidor_id = 'M01'").fetchone()[0]
    assert guardado != CHAVES["M01"]
    assert guardado == seguranca.hash_chave(CHAVES["M01"])


# ---------- Login no site (R33) ----------


def test_consultas_exigem_login():
    anonimo = TestClient(app)
    for rota in ["/api/medidores", "/api/leituras", "/api/leituras/ultimas", "/api/alertas", "/api/eu"]:
        assert anonimo.get(rota).status_code == 401, rota
    assert anonimo.get("/api/health_check").status_code == 200


def test_login_com_senha_errada():
    anonimo = TestClient(app)
    resposta = anonimo.post("/api/login", json={"email": EMAIL, "senha": "errada"})
    assert resposta.status_code == 401
    assert anonimo.get("/api/medidores").status_code == 401


def test_email_nao_diferencia_maiusculas():
    anonimo = TestClient(app)
    resposta = anonimo.post("/api/login", json={"email": EMAIL.upper(), "senha": SENHA})
    assert resposta.status_code == 200


def test_eu_mostra_quem_esta_logado():
    assert cliente.get("/api/eu").json()["email"] == EMAIL


def test_logout_encerra_a_sessao():
    assert cliente.post("/api/logout").status_code == 204
    assert cliente.get("/api/medidores").status_code == 401


def test_senha_nao_e_guardada():
    with banco.transacao() as bd:
        guardado = bd.execute("SELECT senha_hash FROM usuarios").fetchone()[0]
    assert SENHA not in guardado
    assert seguranca.conferir_senha(SENHA, guardado)
    assert not seguranca.conferir_senha("outra", guardado)


def test_trocar_senha_encerra_sessoes():
    armazenamento.trocar_senha(EMAIL, seguranca.hash_senha("senha-nova-123"))
    assert cliente.get("/api/medidores").status_code == 401


# ---------- POST /api/leituras ----------


def test_aceita_e_ignora_duplicada():
    corpo = leitura()
    primeira = enviar(corpo)
    segunda = enviar(corpo)

    assert primeira.status_code == 200
    assert primeira.json() == {"aceitas": 1, "duplicadas": 0, "rejeitadas": []}
    assert segunda.json()["duplicadas"] == 1


def test_lote_rejeita_so_as_leituras_ruins():
    lote = [leitura(), leitura(pulsos=-3, seq=2), leitura(medidor="X9")]
    resposta = enviar(lote).json()

    assert resposta["aceitas"] == 1
    assert [r["indice"] for r in resposta["rejeitadas"]] == [1, 2]


def test_recusa_lote_grande_demais():
    lote = [leitura(seq=i) for i in range(31)]
    assert enviar(lote).status_code == 413


# ---------- GET /api/leituras ----------


def test_historico_vem_em_ordem_de_horario():
    # enviadas fora de ordem, como num reenvio depois de queda de rede
    enviar([leitura(minutos_atras=1), leitura(minutos_atras=5)])
    historico = cliente.get("/api/leituras").json()

    horarios = [item["horario"] for item in historico]
    assert horarios == sorted(horarios)


def test_ultimas_leituras_uma_por_medidor():
    enviar([leitura(minutos_atras=5), leitura(minutos_atras=1)])
    enviar(leitura(medidor="M02"))
    ultimas = {item["medidorId"]: item for item in cliente.get("/api/leituras/ultimas").json()}

    historico_m01 = cliente.get("/api/leituras", params={"medidor": "M01"}).json()

    assert set(ultimas) == {"M01", "M02"}
    assert ultimas["M01"] == historico_m01[-1]  # a mais recente, não a última enviada


# ---------- Alertas ----------


def test_fluxo_anormal_abre_e_fecha():
    enviar(leitura(minutos_atras=3, pulsos=700))  # 45,5 L/min
    enviar(leitura(minutos_atras=2, pulsos=720))  # continua alto
    abertos = cliente.get("/api/alertas").json()
    assert len(abertos) == 1
    assert abertos[0]["tipo"] == "fluxo-anormal"
    assert abertos[0]["fim"] is None

    enviar(leitura(minutos_atras=1, pulsos=180))  # voltou ao normal
    assert cliente.get("/api/alertas").json()[0]["fim"] is not None


def test_leitura_antiga_reenviada_nao_fecha_alerta():
    enviar(leitura(minutos_atras=1, pulsos=700))
    enviar(leitura(minutos_atras=30, pulsos=180))
    assert cliente.get("/api/alertas").json()[0]["fim"] is None


def test_sem_sinal_abre_e_fecha():
    enviar(leitura(medidor="M03", minutos_atras=15))
    alertas = cliente.get("/api/alertas").json()
    assert [(a["medidorId"], a["tipo"], a["fim"]) for a in alertas] == [("M03", "sem-sinal", None)]

    enviar(leitura(medidor="M03"))
    assert cliente.get("/api/alertas").json()[0]["fim"] is not None
