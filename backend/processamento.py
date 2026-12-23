from datetime import UTC, datetime, timedelta

import armazenamento
from modelos import Leitura, LeituraEntrada

TOLERANCIA_FUTURO = timedelta(minutes=5)


def calcular_vazao_lpm(pulsos: int, ppv: int, intervalo_ms: int, litros_por_volta: float) -> float:
    voltas = pulsos / ppv
    minutos = intervalo_ms / 60_000
    return round(voltas * litros_por_volta / minutos, 2)


def converter(entrada: LeituraEntrada, agora: datetime | None = None) -> Leitura:
    """Converte o envio da ESP em Leitura. Levanta ValueError se não der para aceitar."""
    agora = agora or datetime.now(UTC)

    medidor = armazenamento.buscar_medidor(entrada.id)
    if medidor is None:
        raise ValueError(f"medidor {entrada.id} não cadastrado")

    horario = datetime.fromtimestamp(entrada.ts, tz=UTC)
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



#  Alertas 

# Mesmos limites do frontend (frontend/src/estadoLeitura.js).
LIMITE_VAZAO_LPM = 30.0
LIMITE_SEM_SINAL = timedelta(minutes=10)


def avaliar_fluxo(leitura: Leitura) -> None:
    """Abre ou fecha o alerta de fluxo anormal a partir de uma leitura nova."""
    ultima = armazenamento.ultima_leitura(leitura.medidorId)
    if ultima is not None and leitura.horario < ultima.horario:
        return  # leitura antiga reenviada: não muda o estado atual

    aberto = armazenamento.alerta_aberto(leitura.medidorId, "fluxo-anormal")

    if leitura.vazao_lpm > LIMITE_VAZAO_LPM and aberto is None:
        armazenamento.abrir_alerta(
            leitura.medidorId,
            "fluxo-anormal",
            f"Vazão acima do limite ({leitura.vazao_lpm:.1f} L/min)",
            inicio=leitura.horario,
        )
    elif leitura.vazao_lpm <= LIMITE_VAZAO_LPM and aberto is not None:
        armazenamento.fechar_alerta(aberto, fim=leitura.horario)


def avaliar_sem_sinal(agora: datetime | None = None) -> None:
    """Abre ou fecha o alerta de sem sinal de cada medidor."""
    agora = agora or datetime.now(UTC)
    minutos = int(LIMITE_SEM_SINAL.total_seconds() // 60)

    for medidor in armazenamento.listar_medidores():
        ultima = armazenamento.ultima_leitura(medidor.id)
        if ultima is None:
            continue  # nunca enviou nada: ainda não foi instalado

        aberto = armazenamento.alerta_aberto(medidor.id, "sem-sinal")
        parado_ha = agora - ultima.horario

        if parado_ha > LIMITE_SEM_SINAL and aberto is None:
            armazenamento.abrir_alerta(
                medidor.id,
                "sem-sinal",
                f"Sem leituras há mais de {minutos} minutos",
                inicio=ultima.horario + LIMITE_SEM_SINAL,
            )
        elif parado_ha <= LIMITE_SEM_SINAL and aberto is not None:
            armazenamento.fechar_alerta(aberto, fim=ultima.horario)