"""Linha de comando para ver a fila mudar de mao, sem ler o codigo.

Recebe uma sequencia de eventos e mostra o estado depois de cada um.

    python -m fila_por_vez equipe_respondeu cliente_escreveu
"""

import sys
from collections.abc import Sequence

from .estados import Estado, Evento, TransicaoInvalida
from .maquina import aplicar, de_quem_e_a_vez, esta_na_fila_ativa

LEGENDA = {
    Estado.AGUARDANDO_EQUIPE: "esperando a equipe",
    Estado.AGUARDANDO_CLIENTE: "esperando o cliente",
    Estado.ENCERRADO: "encerrado",
}


def _linha(estado: Estado) -> str:
    dono = de_quem_e_a_vez(estado) or "ninguem"
    fila = "na fila ativa" if esta_na_fila_ativa(estado) else "fora da fila ativa"
    return f"{LEGENDA[estado]:<22} vez: {dono:<8} {fila}"


def main(argv: Sequence[str] | None = None) -> int:
    nomes = list(argv if argv is not None else sys.argv[1:])
    if not nomes:
        print("uso: python -m fila_por_vez <evento> [evento ...]", file=sys.stderr)
        print(f"eventos: {', '.join(e.value for e in Evento)}", file=sys.stderr)
        return 2

    estado = Estado.AGUARDANDO_EQUIPE
    print(f"chamado aberto         {_linha(estado)}")

    for nome in nomes:
        try:
            evento = Evento(nome)
        except ValueError:
            print(f"evento desconhecido: {nome}", file=sys.stderr)
            return 2
        try:
            estado = aplicar(estado, evento)
        except TransicaoInvalida as erro:
            print(f"{nome:<22} recusado: {erro}", file=sys.stderr)
            return 1
        print(f"{nome:<22} {_linha(estado)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
