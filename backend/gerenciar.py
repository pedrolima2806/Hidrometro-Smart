"""Comandos de administração do backend.

Uso (dentro de backend/, com a venv ativada):
    python gerenciar.py chave M01           # cria (ou troca) a chave da ESP do medidor M01
    python gerenciar.py chaves-simulador    # cria chaves para todos os medidores e salva em
                                            # chaves_simulador.json (usado pelo simulador)
    python gerenciar.py usuario email@x.com "Nome"   # cria um usuário do site (pede a senha)
    python gerenciar.py senha email@x.com            # troca a senha de um usuário
"""

import argparse
import getpass
import json
from pathlib import Path

import armazenamento
import seguranca

ARQUIVO_SIMULADOR = Path(__file__).parent / "chaves_simulador.json"


def criar_chave(medidor_id: str) -> str:
    if armazenamento.buscar_medidor(medidor_id) is None:
        raise SystemExit(f"Medidor {medidor_id} não cadastrado.")
    chave = seguranca.nova_chave()
    armazenamento.salvar_chave_dispositivo(medidor_id, seguranca.hash_chave(chave))
    return chave


def pedir_senha() -> str:
    """Pede a senha duas vezes sem mostrar no terminal."""
    senha = getpass.getpass("Senha: ")
    if len(senha) < 8:
        raise SystemExit("A senha precisa ter pelo menos 8 caracteres.")
    if getpass.getpass("Repita a senha: ") != senha:
        raise SystemExit("As senhas não conferem.")
    return senha


def main() -> None:
    parser = argparse.ArgumentParser(description="Administração do ApexVisão.")
    comandos = parser.add_subparsers(dest="comando", required=True)

    cmd_chave = comandos.add_parser("chave", help="cria ou troca a chave da ESP de um medidor")
    cmd_chave.add_argument("medidor_id")

    comandos.add_parser("chaves-simulador", help="cria chaves para o simulador")

    cmd_usuario = comandos.add_parser("usuario", help="cria um usuário do site")
    cmd_usuario.add_argument("email")
    cmd_usuario.add_argument("nome")

    cmd_senha = comandos.add_parser("senha", help="troca a senha de um usuário do site")
    cmd_senha.add_argument("email")

    args = parser.parse_args()

    if args.comando == "chave":
        chave = criar_chave(args.medidor_id)
        print(f"Chave da ESP do medidor {args.medidor_id} (anote, ela não será mostrada de novo):")
        print(chave)
        print("A chave anterior deste medidor, se havia, deixou de valer.")

    elif args.comando == "chaves-simulador":
        chaves = {m.id: criar_chave(m.id) for m in armazenamento.listar_medidores()}
        ARQUIVO_SIMULADOR.write_text(json.dumps(chaves, indent=2))
        print(f"Chaves de {len(chaves)} medidores salvas em {ARQUIVO_SIMULADOR.name}.")

    elif args.comando == "usuario":
        if armazenamento.usuario_para_login(args.email) is not None:
            raise SystemExit(f"Já existe um usuário com o e-mail {args.email}.")
        usuario = armazenamento.criar_usuario(
            args.email, args.nome, seguranca.hash_senha(pedir_senha())
        )
        print(f"Usuário {usuario.nome} <{usuario.email}> criado.")

    elif args.comando == "senha":
        if not armazenamento.trocar_senha(args.email, seguranca.hash_senha(pedir_senha())):
            raise SystemExit(f"Não existe usuário com o e-mail {args.email}.")
        print("Senha trocada. As sessões abertas desse usuário foram encerradas.")


if __name__ == "__main__":
    main()