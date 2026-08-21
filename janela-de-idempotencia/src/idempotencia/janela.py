"""Duas vezes o mesmo pedido, em segundos, e um pedido so.

Limitar a QUANTIDADE de chamados abertos por pessoa nao resolve isto, e essa
foi a confusao que deixou o defeito vivo: o limite existia e mesmo assim
nasciam pares identicos. Limite de quantidade responde "quantos voce pode ter
abertos". Duplicata responde "voce acabou de mandar isto duas vezes".
"""

from datetime import datetime, timedelta

from .assinatura import Pedido, PedidoIncompleto, assinatura_do_pedido

JANELA_PADRAO_SEG = 90


def _criado_em(chamado: Pedido) -> datetime:
    """A data de criacao precisa ser data, e nao o que veio no dicionario.

    Sem essa checagem, um chamado com data faltando ou vinda como texto
    quebraria a comparacao la dentro, no meio do laco, com erro de tipo.
    """
    valor = chamado.get("criado_em")
    if not isinstance(valor, datetime):
        raise PedidoIncompleto("chamado aberto sem data de criacao")
    return valor


def duplicata_recente(
    pedido: Pedido,
    abertos: list[Pedido],
    agora: datetime,
    janela_seg: int = JANELA_PADRAO_SEG,
) -> Pedido | None:
    """Devolve o chamado ja existente, ou None.

    Devolver o existente em vez de criar outro deixa a segunda tentativa
    parecer sucesso para quem enviou, que e o comportamento certo: a pessoa
    tocou duas vezes porque achou que a primeira nao foi.
    """
    alvo = assinatura_do_pedido(pedido)
    limite = timedelta(seconds=janela_seg)
    candidatos = [
        aberto
        for aberto in abertos
        if assinatura_do_pedido(aberto) == alvo and agora - _criado_em(aberto) <= limite
    ]
    if not candidatos:
        return None
    return min(candidatos, key=_criado_em)
