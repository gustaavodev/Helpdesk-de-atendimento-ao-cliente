"""Os estados de um chamado e os eventos que o movem.

A pergunta que o sistema precisa responder o tempo todo nao e "quando esse
chamado foi aberto", e sim "esse chamado esta parado esperando a gente, ou
esperando o cliente". Todo o resto sai dai.
"""

from enum import Enum


class Estado(str, Enum):
    AGUARDANDO_EQUIPE = "aguardando_equipe"
    AGUARDANDO_CLIENTE = "aguardando_cliente"
    ENCERRADO = "encerrado"


class Evento(str, Enum):
    CLIENTE_ESCREVEU = "cliente_escreveu"
    EQUIPE_RESPONDEU = "equipe_respondeu"
    EQUIPE_ENCERROU = "equipe_encerrou"
    PRAZO_ESTOUROU = "prazo_estourou"


class TransicaoInvalida(Exception):
    """Levantada quando o evento nao faz sentido no estado atual.

    E de proposito que isso estoure em vez de ser ignorado em silencio: evento
    que nao faz sentido quase sempre e sinal de bug em quem chamou, e bug que
    passa calado some do radar.
    """

    def __init__(self, estado: Estado, evento: Evento) -> None:
        super().__init__(f"nao da para aplicar {evento.value} em {estado.value}")
        self.estado = estado
        self.evento = evento
