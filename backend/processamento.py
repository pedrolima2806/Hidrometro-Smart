from datetime import datetime, timedelta, timezone

import armazenamento
from modelos import Leitura, LeituraEntrada

TOLERANCIA_FUTURO = timedelta(minutes=5)


def calcular_vazao_lpm(pulsos: int, ppv: int, intervalo_ms: int, litros_por_volta: float) -> float:
    voltas = pulsos / ppv
    minutos = intervalo_ms / 60_000
    return round(voltas * litros_por_volta / minutos, 2)


def converter(entrada: LeituraEntrada, agora: datetime | None = None) -> Leitura:
    """Converte o envio da ESP em Leitura. Levanta ValueError se não der para aceitar."""
    agora = agora or datetime.now(timezone.utc)

    medidor = armazenamento.buscar_medidor(entrada.id)
    if medidor is None:
        raise ValueError(f"medidor {entrada.id} não cadastrado")

    horario = datetime.fromtimestamp(entrada.ts, tz=timezone.utc)
    if horario > agora + TOLERANCIA_FUTURO:
        raise ValueError("ts está no futuro (relógio da ESP errado?)")

    return Leitura(
        medidorId=medidor.id,
        horario=horario,
        vazao_lpm=calcular_vazao_lpm(
            entrada.pulsos, entrada.ppv, entrada.intervalo_ms, medidor.litros_por_volta
        ),
        pulsos=entrada.pulsos,
        rpm=entrada.rpm,
    )