# Conexão com o banco SQLite.
# O arquivo no caminho da variável APEX_BANCO e com tabelas criadas na primeira conexão pelo schema.sql.

import os
import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

PASTA = Path(__file__).parent
CAMINHO_PADRAO = PASTA / "apexvisao.db"
ESQUEMA = PASTA / "schema.sql"

_conexao: sqlite3.Connection | None = None
_trava = threading.Lock()


def conectar(caminho: str | Path | None = None) -> sqlite3.Connection:
    """Abre o banco, liga as chaves estrangeiras e garante que as tabelas existem."""
    caminho = caminho or os.environ.get("APEX_BANCO") or CAMINHO_PADRAO
    conexao = sqlite3.connect(caminho, check_same_thread=False)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript(ESQUEMA.read_text(encoding="utf-8"))
    return conexao


def usar(conexao: sqlite3.Connection) -> None:
    """Troca a conexão usada pelo backend (os testes usam um banco em memória)."""
    global _conexao
    _conexao = conexao


@contextmanager
def transacao() -> Generator[sqlite3.Connection, None, None]:
    """Uso: `with banco.transacao() as bd: bd.execute(...)`.

    Salva tudo no fim do bloco (commit) ou desfaz tudo se der erro (rollback).
    A trava garante que só uma requisição mexe no banco por vez.
    """
    global _conexao
    with _trava:
        if _conexao is None:
            _conexao = conectar()
        with _conexao:
            yield _conexao