# No M10, só o conteúdo destas funções muda para SQL; as rotas continuam iguais.

from modelos import Leitura, Medidor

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