# No M10, só o conteúdo destas funções muda para SQL; as rotas continuam iguais.

from datetime import datetime

from modelos import Alerta, Leitura, Medidor

# Calibração provisória: o valor real de litros por volta vem do M1 (MEC).
LITROS_POR_VOLTA_PROVISORIO = 0.13

_medidores: dict[str, Medidor] = {
    m.id: m
    for m in [
        Medidor(id="M01", nome="Bloco A", local="Torre 1 - subsolo", litros_por_volta=LITROS_POR_VOLTA_PROVISORIO),
        Medidor(id="M02", nome="Bloco B", local="Torre 2 - subsolo", litros_por_volta=LITROS_POR_VOLTA_PROVISORIO),
        Medidor(id="M03", nome="Piscina", local="Área de lazer", litros_por_volta=LITROS_POR_VOLTA_PROVISORIO),
        Medidor(id="M04", nome="Jardim", local="Entrada principal", litros_por_volta=LITROS_POR_VOLTA_PROVISORIO),
    ]
}


def listar_medidores() -> list[Medidor]:
    return list(_medidores.values())


def buscar_medidor(medidor_id: str) -> Medidor | None:
    return _medidores.get(medidor_id)


#  Leituras 

_leituras: list[Leitura] = []
_chaves_recebidas: set[tuple[str, int, int]] = set()


def guardar_leitura(leitura: Leitura, chave: tuple[str, int, int]) -> bool:
    """Guarda a leitura. Devolve False se ela já tinha sido recebida (duplicada)."""
    if chave in _chaves_recebidas:
        return False
    _chaves_recebidas.add(chave)
    _leituras.append(leitura)
    return True


def listar_leituras(desde: datetime, medidor_id: str | None = None) -> list[Leitura]:
    """Leituras a partir de `desde`, da mais antiga para a mais nova."""
    resultado = [
        leitura
        for leitura in _leituras
        if leitura.horario >= desde and (medidor_id is None or leitura.medidorId == medidor_id)
    ]
    return sorted(resultado, key=lambda leitura: leitura.horario)


def ultimas_leituras() -> list[Leitura]:
    """A leitura mais recente de cada medidor (medidores sem leitura ficam de fora)."""
    ultimas: dict[str, Leitura] = {}
    for leitura in _leituras:
        atual = ultimas.get(leitura.medidorId)
        if atual is None or leitura.horario > atual.horario:
            ultimas[leitura.medidorId] = leitura
    return list(ultimas.values())



def ultima_leitura(medidor_id: str) -> Leitura | None:
    """A leitura mais recente de um medidor, ou None se ele nunca enviou nada."""
    do_medidor = [leitura for leitura in _leituras if leitura.medidorId == medidor_id]
    return max(do_medidor, key=lambda leitura: leitura.horario, default=None)


#  Alertas 

_alertas: list[Alerta] = []


def alerta_aberto(medidor_id: str, tipo: str) -> Alerta | None:
    """O alerta em andamento desse tipo para esse medidor, se houver."""
    for alerta in _alertas:
        if alerta.medidorId == medidor_id and alerta.tipo == tipo and alerta.fim is None:
            return alerta
    return None


def abrir_alerta(medidor_id: str, tipo: str, mensagem: str, inicio: datetime) -> Alerta:
    alerta = Alerta(
        id=len(_alertas) + 1,
        medidorId=medidor_id,
        tipo=tipo,
        mensagem=mensagem,
        inicio=inicio,
    )
    _alertas.append(alerta)
    return alerta


def fechar_alerta(alerta: Alerta, fim: datetime) -> None:
    alerta.fim = fim


def listar_alertas() -> list[Alerta]:
    """Todos os alertas, do mais recente para o mais antigo."""
    return sorted(_alertas, key=lambda alerta: alerta.inicio, reverse=True)