"""A regra: o que cada evento faz com o chamado.

A tabela abaixo e a fonte unica. Par que nao esta na tabela nao acontece, e
tentar aplicar levanta TransicaoInvalida em vez de devolver o estado antigo
calado. Um chamado que muda de estado sozinho some da fila de alguem, e
chamado que some nao gera reclamacao: ele so para de ser trabalhado.
"""

from .estados import Estado, Evento, TransicaoInvalida

EQUIPE = "equipe"
CLIENTE = "cliente"

_TRANSICOES: dict[tuple[Estado, Evento], Estado] = {
    # a bola esta com a equipe
    (Estado.AGUARDANDO_EQUIPE, Evento.EQUIPE_RESPONDEU): Estado.AGUARDANDO_CLIENTE,
    (Estado.AGUARDANDO_EQUIPE, Evento.CLIENTE_ESCREVEU): Estado.AGUARDANDO_EQUIPE,
    (Estado.AGUARDANDO_EQUIPE, Evento.EQUIPE_ENCERROU): Estado.ENCERRADO,
    # a bola esta com o cliente
    (Estado.AGUARDANDO_CLIENTE, Evento.CLIENTE_ESCREVEU): Estado.AGUARDANDO_EQUIPE,
    (Estado.AGUARDANDO_CLIENTE, Evento.EQUIPE_RESPONDEU): Estado.AGUARDANDO_CLIENTE,
    (Estado.AGUARDANDO_CLIENTE, Evento.EQUIPE_ENCERROU): Estado.ENCERRADO,
    (Estado.AGUARDANDO_CLIENTE, Evento.PRAZO_ESTOUROU): Estado.ENCERRADO,
    # encerrado, e o cliente volta a escrever
    (Estado.ENCERRADO, Evento.CLIENTE_ESCREVEU): Estado.AGUARDANDO_EQUIPE,
}


def aplicar(estado: Estado, evento: Evento) -> Estado:
    """Devolve o estado depois do evento. Levanta se o par nao existe."""
    try:
        return _TRANSICOES[(estado, evento)]
    except KeyError:
        raise TransicaoInvalida(estado, evento) from None


def de_quem_e_a_vez(estado: Estado) -> str | None:
    """Quem esta devendo resposta. None quando o chamado esta encerrado."""
    if estado is Estado.AGUARDANDO_EQUIPE:
        return EQUIPE
    if estado is Estado.AGUARDANDO_CLIENTE:
        return CLIENTE
    return None


def esta_na_fila_ativa(estado: Estado) -> bool:
    """Se aparece na tela de quem atende.

    Chamado esperando o cliente sai da fila ativa de proposito: e trabalho que
    a equipe nao pode fazer agora, e fila cheia de coisa que nao da para fazer
    e fila que a equipe aprende a ignorar.
    """
    return estado is Estado.AGUARDANDO_EQUIPE
