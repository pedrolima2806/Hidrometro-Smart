"""Comandos de administração do backend.

Uso (dentro de backend/, com a venv ativada):
    python gerenciar.py chave M01           # cria (ou troca) a chave da ESP do medidor M01
    python gerenciar.py chaves-simulador    # cria chaves para todos os medidores e salva em
                                            # chaves_simulador.json (usado pelo simulador)
"""

import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Administração do ApexVisão.")
    comandos = parser.add_subparsers(dest="comando", required=True)

    cmd_chave = comandos.add_parser("chave", help="cria ou troca a chave da ESP de um medidor")
    cmd_chave.add_argument("medidor_id")

    comandos.add_parser("chaves-simulador", help="cria chaves para o simulador")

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


if __name__ == "__main__":
    main()