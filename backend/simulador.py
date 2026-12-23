"""Simulador de ESP32: envia leituras falsas para o backend, como os medidores reais fariam.

Uso (com o backend rodando, dentro de backend/ e com a venv ativada):
    python gerenciar.py chaves-simulador  # uma vez: cria as chaves das ESP falsas
    python simulador.py                 # 2 h de histórico + 1 leitura por minuto
    python simulador.py --sem-historico # só as leituras ao vivo
    python simulador.py --intervalo 10  # envia a cada 10 s (teste rápido)

Comportamento de cada medidor falso:
    M01  consumo normal, oscilando entre ~9 e ~15 L/min
    M02  normal, mas com picos acima do limite a cada 30 min (abre e fecha alerta)
    M03  consumo baixo e estável
    M04  parou de enviar há 30 min (fica "Sem sinal")
"""

import argparse
import json
import math
import time
import urllib.error
import urllib.request
from pathlib import Path

LITROS_POR_VOLTA = 0.13  # o mesmo valor provisório do armazenamento.py
PULSOS_POR_VOLTA = 2
JANELA_S = 60            # cada leitura conta os pulsos de 1 minuto
MAX_POR_LOTE = 30
ARQUIVO_CHAVES = Path(__file__).parent / "chaves_simulador.json"


def vazao_lpm(medidor_id: str, ts: int) -> float:
    minuto = ts / 60
    if medidor_id == "M01":
        return 12 + 3 * math.sin(minuto / 20)
    if medidor_id == "M02":
        if int(minuto) % 30 < 8:          # 8 min de pico a cada 30 min
            return 45 + 3 * math.sin(minuto)
        return 14 + 4 * math.sin(minuto / 20 + 1)
    if medidor_id == "M03":
        return 6 + 1.5 * math.sin(minuto / 20 + 2)
    return 8 + 2 * math.sin(minuto / 20 + 3)  # M04


def montar_leitura(medidor_id: str, ts: int) -> dict:
    voltas_por_minuto = vazao_lpm(medidor_id, ts) / LITROS_POR_VOLTA
    pulsos = round(voltas_por_minuto * PULSOS_POR_VOLTA * JANELA_S / 60)
    return {
        "v": 1,
        "id": medidor_id,
        "ts": ts,
        "intervalo_ms": JANELA_S * 1000,
        "pulsos": pulsos,
        "ppv": PULSOS_POR_VOLTA,
        "rpm": round(voltas_por_minuto, 1),
        "seq": ts // 60,  # derivado do horário: reenviar a mesma leitura vira duplicada
        "fw": "simulador",
    }


def esta_enviando(medidor_id: str, ts: int, agora: int) -> bool:
    if medidor_id == "M04":
        return agora - ts >= 30 * 60  # o M04 parou há 30 min
    return True


def carregar_chaves() -> dict[str, str]:
    if not ARQUIVO_CHAVES.exists():
        raise SystemExit(
            "Arquivo chaves_simulador.json não encontrado. Rode antes: python gerenciar.py chaves-simulador"
        )
    return json.loads(ARQUIVO_CHAVES.read_text())


def enviar(url: str, leituras: list[dict], chaves: dict[str, str]) -> None:
    """Envia as leituras agrupadas por medidor, cada grupo com a chave da sua ESP."""
    por_medidor: dict[str, list[dict]] = {}
    for leitura in leituras:
        por_medidor.setdefault(leitura["id"], []).append(leitura)
    for medidor_id, do_medidor in por_medidor.items():
        enviar_lote(url, do_medidor, chaves[medidor_id])


def enviar_lote(url: str, leituras: list[dict], chave: str) -> None:
    corpo = json.dumps(leituras).encode()
    pedido = urllib.request.Request(
        url,
        data=corpo,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {chave}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=5) as resposta:
            resultado = json.loads(resposta.read())
    except urllib.error.HTTPError as erro:
        if erro.code == 401:
            print("  ! chave recusada (401). Rode de novo: python gerenciar.py chaves-simulador")
        else:
            print(f"  ! o backend respondeu {erro.code}")
        return
    except urllib.error.URLError as erro:
        print(f"  ! falha ao enviar ({erro}). O backend está rodando?")
        return
    print(
        f"  {len(leituras)} enviadas: {resultado['aceitas']} aceitas, "
        f"{resultado['duplicadas']} duplicadas, {len(resultado['rejeitadas'])} rejeitadas"
    )
    for rejeicao in resultado["rejeitadas"]:
        print(f"    rejeitada [{rejeicao['indice']}]: {rejeicao['motivo']}")


def minuto_cheio(ts: float) -> int:
    return int(ts // 60) * 60


def main() -> None:
    parser = argparse.ArgumentParser(description="Simula as ESP32 enviando leituras.")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/leituras")
    parser.add_argument("--medidores", default="M01,M02,M03,M04")
    parser.add_argument("--intervalo", type=int, default=60, help="segundos entre envios")
    parser.add_argument("--sem-historico", action="store_true", help="não envia as últimas 2 h")
    args = parser.parse_args()

    medidores = args.medidores.split(",")
    chaves = carregar_chaves()
    agora = int(time.time())

    if not args.sem_historico:
        print("Enviando as últimas 2 horas de histórico...")
        fim = minuto_cheio(agora) - 60
        leituras = [
            montar_leitura(m, ts)
            for ts in range(fim - 2 * 60 * 60, fim + 1, 60)
            for m in medidores
            if esta_enviando(m, ts, agora)
        ]
        for medidor_id in medidores:
            do_medidor = [leitura for leitura in leituras if leitura["id"] == medidor_id]
            for i in range(0, len(do_medidor), MAX_POR_LOTE):
                enviar_lote(args.url, do_medidor[i : i + MAX_POR_LOTE], chaves[medidor_id])

    print(f"Enviando ao vivo a cada {args.intervalo} s (Ctrl+C para parar)...")
    try:
        while True:
            agora = int(time.time())
            ts = minuto_cheio(agora) if args.intervalo >= 60 else agora
            leituras = [montar_leitura(m, ts) for m in medidores if esta_enviando(m, ts, agora)]
            print(time.strftime("%H:%M:%S"))
            enviar(args.url, leituras, chaves)
            time.sleep(args.intervalo)
    except KeyboardInterrupt:
        print("\nSimulador parado.")


if __name__ == "__main__":
    main()
