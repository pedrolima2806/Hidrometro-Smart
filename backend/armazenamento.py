# Onde o backend guarda os dados: banco SQLite (veja schema.sql e banco.py).
# As rotas só usam estas funções; nenhuma outra parte do backend escreve SQL.

import sqlite3
from datetime import UTC, datetime

import banco
from modelos import Alerta, Leitura, Medidor, Usuario

#  Conversões 

def _para_unix(horario: datetime) -> int:
    return int(horario.timestamp())


def _de_unix(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, tz=UTC)


def _medidor(linha: sqlite3.Row) -> Medidor:
    return Medidor(
        id=linha["id"],
        nome=linha["nome"],
        local=linha["local"],
        litros_por_volta=linha["litros_por_volta"],
    )


def _leitura(linha: sqlite3.Row) -> Leitura:
    return Leitura(
        medidorId=linha["medidor_id"],
        horario=_de_unix(linha["ts"]),
        vazao_lpm=linha["vazao_lpm"],
        pulsos=linha["pulsos"],
        rpm=linha["rpm"],
    )


def _alerta(linha: sqlite3.Row) -> Alerta:
    return Alerta(
        id=linha["id"],
        medidorId=linha["medidor_id"],
        tipo=linha["tipo"],
        mensagem=linha["mensagem"],
        inicio=_de_unix(linha["inicio"]),
        fim=_de_unix(linha["fim"]) if linha["fim"] is not None else None,
    )


#  Medidores 

SELECT_MEDIDOR = """
    SELECT m.id, m.nome, l.nome AS local, m.litros_por_volta
    FROM medidores m
    JOIN locais l ON l.id = m.local_id
"""


def listar_medidores() -> list[Medidor]:
    with banco.transacao() as bd:
        linhas = bd.execute(SELECT_MEDIDOR + " ORDER BY m.id").fetchall()
    return [_medidor(linha) for linha in linhas]


def buscar_medidor(medidor_id: str) -> Medidor | None:
    with banco.transacao() as bd:
        linha = bd.execute(SELECT_MEDIDOR + " WHERE m.id = ?", (medidor_id,)).fetchone()
    return _medidor(linha) if linha is not None else None


#  Leituras 

def guardar_leitura(leitura: Leitura, chave: tuple[str, int, int]) -> bool:
    """Guarda a leitura. Devolve False se ela já tinha sido recebida (duplicada)."""
    medidor_id, ts, seq = chave
    with banco.transacao() as bd:
        cursor = bd.execute(
            """
            INSERT INTO leituras (medidor_id, ts, seq, pulsos, rpm, vazao_lpm, recebida_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (medidor_id, ts, seq) DO NOTHING
            """,
            (
                medidor_id,
                ts,
                seq,
                leitura.pulsos,
                leitura.rpm,
                leitura.vazao_lpm,
                _para_unix(datetime.now(UTC)),
            ),
        )
    return cursor.rowcount == 1


def listar_leituras(desde: datetime, medidor_id: str | None = None) -> list[Leitura]:
    """Leituras a partir de `desde`, da mais antiga para a mais nova."""
    sql = "SELECT * FROM leituras WHERE ts >= ?"
    parametros: list[str | int] = [_para_unix(desde)]
    if medidor_id is not None:
        sql += " AND medidor_id = ?"
        parametros.append(medidor_id)
    sql += " ORDER BY ts, seq"

    with banco.transacao() as bd:
        linhas = bd.execute(sql, parametros).fetchall()
    return [_leitura(linha) for linha in linhas]


def ultimas_leituras() -> list[Leitura]:
    """A leitura mais recente de cada medidor (medidores sem leitura ficam de fora)."""
    with banco.transacao() as bd:
        linhas = bd.execute(
            """
            SELECT * FROM (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY medidor_id ORDER BY ts DESC, seq DESC
                ) AS posicao
                FROM leituras
            )
            WHERE posicao = 1
            ORDER BY medidor_id
            """
        ).fetchall()
    return [_leitura(linha) for linha in linhas]


def ultima_leitura(medidor_id: str) -> Leitura | None:
    """A leitura mais recente de um medidor, ou None se ele nunca enviou nada."""
    with banco.transacao() as bd:
        linha = bd.execute(
            "SELECT * FROM leituras WHERE medidor_id = ? ORDER BY ts DESC, seq DESC LIMIT 1",
            (medidor_id,),
        ).fetchone()
    return _leitura(linha) if linha is not None else None


#  Alertas 

def alerta_aberto(medidor_id: str, tipo: str) -> Alerta | None:
    """O alerta em andamento desse tipo para esse medidor, se houver."""
    with banco.transacao() as bd:
        linha = bd.execute(
            "SELECT * FROM alertas WHERE medidor_id = ? AND tipo = ? AND fim IS NULL",
            (medidor_id, tipo),
        ).fetchone()
    return _alerta(linha) if linha is not None else None


def abrir_alerta(medidor_id: str, tipo: str, mensagem: str, inicio: datetime) -> Alerta:
    with banco.transacao() as bd:
        cursor = bd.execute(
            "INSERT INTO alertas (medidor_id, tipo, mensagem, inicio) VALUES (?, ?, ?, ?)",
            (medidor_id, tipo, mensagem, _para_unix(inicio)),
        )
    return Alerta(
        id=cursor.lastrowid,
        medidorId=medidor_id,
        tipo=tipo,
        mensagem=mensagem,
        inicio=inicio,
    )


def fechar_alerta(alerta: Alerta, fim: datetime) -> None:
    with banco.transacao() as bd:
        bd.execute("UPDATE alertas SET fim = ? WHERE id = ?", (_para_unix(fim), alerta.id))
    alerta.fim = fim


def listar_alertas() -> list[Alerta]:
    """Todos os alertas, do mais recente para o mais antigo."""
    with banco.transacao() as bd:
        linhas = bd.execute("SELECT * FROM alertas ORDER BY inicio DESC, id DESC").fetchall()
    return [_alerta(linha) for linha in linhas]


#  Dispositivos

def salvar_chave_dispositivo(medidor_id: str, chave_hash: str) -> None:
    """Cria ou troca a chave da ESP de um medidor (a chave antiga deixa de valer)."""
    with banco.transacao() as bd:
        bd.execute(
            """
            INSERT INTO dispositivos (medidor_id, token_hash, criado_em) VALUES (?, ?, ?)
            ON CONFLICT (medidor_id) DO UPDATE
                SET token_hash = excluded.token_hash, criado_em = excluded.criado_em
            """,
            (medidor_id, chave_hash, _para_unix(datetime.now(UTC))),
        )


def medidor_da_chave(chave_hash: str) -> str | None:
    """O medidor dono da chave, ou None se a chave não existe."""
    with banco.transacao() as bd:
        linha = bd.execute(
            "SELECT medidor_id FROM dispositivos WHERE token_hash = ?", (chave_hash,)
        ).fetchone()
    return linha["medidor_id"] if linha is not None else None



#  Usuários e sessões

def criar_usuario(email: str, nome: str, senha_hash: str) -> Usuario:
    with banco.transacao() as bd:
        cursor = bd.execute(
            "INSERT INTO usuarios (email, nome, senha_hash) VALUES (?, ?, ?)",
            (email, nome, senha_hash),
        )
    return Usuario(id=cursor.lastrowid, email=email, nome=nome)


def trocar_senha(email: str, senha_hash: str) -> bool:
    """Troca a senha e encerra as sessões abertas do usuário. False se o e-mail não existe."""
    with banco.transacao() as bd:
        cursor = bd.execute(
            "UPDATE usuarios SET senha_hash = ? WHERE email = ?", (senha_hash, email)
        )
        bd.execute(
            "DELETE FROM sessoes WHERE usuario_id = (SELECT id FROM usuarios WHERE email = ?)",
            (email,),
        )
    return cursor.rowcount == 1


def usuario_para_login(email: str) -> tuple[Usuario, str] | None:
    """O usuário ativo com esse e-mail e o hash da senha dele, ou None."""
    with banco.transacao() as bd:
        linha = bd.execute(
            "SELECT id, email, nome, senha_hash FROM usuarios WHERE email = ? AND ativo = 1",
            (email,),
        ).fetchone()
    if linha is None:
        return None
    usuario = Usuario(id=linha["id"], email=linha["email"], nome=linha["nome"])
    return usuario, linha["senha_hash"]


def criar_sessao(token_hash: str, usuario_id: int, expira_em: datetime) -> None:
    with banco.transacao() as bd:
        bd.execute(
            "INSERT INTO sessoes (token_hash, usuario_id, expira_em) VALUES (?, ?, ?)",
            (token_hash, usuario_id, _para_unix(expira_em)),
        )


def usuario_da_sessao(token_hash: str) -> Usuario | None:
    """O usuário dono de uma sessão ainda válida, ou None."""
    with banco.transacao() as bd:
        linha = bd.execute(
            """
            SELECT u.id, u.email, u.nome
            FROM sessoes s
            JOIN usuarios u ON u.id = s.usuario_id
            WHERE s.token_hash = ? AND s.expira_em > ? AND u.ativo = 1
            """,
            (token_hash, _para_unix(datetime.now(UTC))),
        ).fetchone()
    return Usuario(**dict(linha)) if linha is not None else None


def apagar_sessao(token_hash: str) -> None:
    with banco.transacao() as bd:
        bd.execute("DELETE FROM sessoes WHERE token_hash = ?", (token_hash,))