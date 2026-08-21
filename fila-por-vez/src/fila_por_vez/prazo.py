"""Quando o chamado pode fechar sozinho.

Regra unica: o relogio so corre contra quem esta devendo resposta. Se a
equipe e que deve, o chamado nao encerra por prazo nenhum, porque encerrar
ali seria a equipe apagando o proprio atraso.
"""

from datetime import datetime, timedelta

from .estados import Estado, Evento

LIMITE_PADRAO_DIAS = 7


def _exigir_com_fuso(nome: str, quando: datetime) -> None:
    """Datetime sem fuso e a origem silenciosa de erro de prazo.

    O servidor roda em UTC e a equipe pensa no horario local. Comparar um
    valor sem fuso com outro com fuso levanta TypeError no meio do job
    noturno, quando ninguem esta olhando. Melhor recusar na entrada.
    """
    if quando.tzinfo is None or quando.tzinfo.utcoffset(quando) is None:
        raise ValueError(f"{nome} precisa vir com fuso horario")


def dias_parado(ultima_mensagem_em: datetime, agora: datetime) -> float:
    _exigir_com_fuso("ultima_mensagem_em", ultima_mensagem_em)
    _exigir_com_fuso("agora", agora)
    return (agora - ultima_mensagem_em) / timedelta(days=1)


def deve_encerrar_por_prazo(
    estado: Estado,
    ultima_mensagem_em: datetime,
    agora: datetime,
    limite_dias: int = LIMITE_PADRAO_DIAS,
) -> bool:
    if estado is not Estado.AGUARDANDO_CLIENTE:
        return False
    return dias_parado(ultima_mensagem_em, agora) >= limite_dias


def evento_do_prazo(
    estado: Estado,
    ultima_mensagem_em: datetime,
    agora: datetime,
    limite_dias: int = LIMITE_PADRAO_DIAS,
) -> Evento | None:
    """O evento a aplicar, ou None quando nao ha o que fazer.

    Devolve o evento em vez de aplicar sozinho: quem decide o que fazer com o
    chamado e a maquina de estado, num lugar so.
    """
    if deve_encerrar_por_prazo(estado, ultima_mensagem_em, agora, limite_dias):
        return Evento.PRAZO_ESTOUROU
    return None
