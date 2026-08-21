from datetime import UTC, datetime, timedelta, timezone

import pytest

from fila_por_vez import (
    Estado,
    Evento,
    aplicar,
    deve_encerrar_por_prazo,
    evento_do_prazo,
)

AGORA = datetime(2026, 8, 21, 12, 0, tzinfo=UTC)


def dias(n: float) -> datetime:
    return AGORA - timedelta(days=n)


def test_chamado_parado_com_o_cliente_encerra_depois_do_limite():
    assert deve_encerrar_por_prazo(Estado.AGUARDANDO_CLIENTE, dias(7), AGORA) is True


def test_um_minuto_antes_do_limite_ainda_nao_encerra():
    quase = AGORA - timedelta(days=7) + timedelta(minutes=1)
    assert deve_encerrar_por_prazo(Estado.AGUARDANDO_CLIENTE, quase, AGORA) is False


# --- a regra que existe para proteger o cliente ----------------------------
# Se a equipe e que esta devendo resposta, encerrar por prazo seria a equipe
# apagando o proprio atraso. Nao importa quantos dias passem.


@pytest.mark.parametrize("parado_ha", [8, 30, 365])
def test_prazo_nunca_encerra_chamado_que_a_equipe_esta_devendo(parado_ha):
    assert deve_encerrar_por_prazo(Estado.AGUARDANDO_EQUIPE, dias(parado_ha), AGORA) is False


def test_chamado_ja_encerrado_nao_encerra_de_novo():
    assert deve_encerrar_por_prazo(Estado.ENCERRADO, dias(999), AGORA) is False


# --- o relogio zera quando o cliente volta a escrever ----------------------


def test_cliente_respondendo_devolve_o_chamado_e_para_o_relogio():
    estado = aplicar(Estado.AGUARDANDO_CLIENTE, Evento.CLIENTE_ESCREVEU)
    assert deve_encerrar_por_prazo(estado, dias(90), AGORA) is False


# --- fuso horario ---------------------------------------------------------
# O servidor roda em UTC e a equipe pensa no horario local. Datetime sem fuso
# quebra no job da madrugada, que e onde ninguem esta olhando.


def test_data_sem_fuso_e_recusada_na_entrada():
    # sem fuso DE PROPOSITO: e exatamente o que a funcao tem que recusar
    sem_fuso = datetime(2026, 8, 1, 12, 0)  # noqa: DTZ001
    with pytest.raises(ValueError, match="fuso"):
        deve_encerrar_por_prazo(Estado.AGUARDANDO_CLIENTE, sem_fuso, AGORA)


def test_o_mesmo_instante_em_outro_fuso_da_o_mesmo_resultado():
    em_sao_paulo = dias(7).astimezone(timezone(timedelta(hours=-3)))
    assert deve_encerrar_por_prazo(Estado.AGUARDANDO_CLIENTE, em_sao_paulo, AGORA) is True


# --- quem decide e a maquina ----------------------------------------------


def test_o_prazo_devolve_evento_e_quem_move_o_chamado_e_a_maquina():
    evento = evento_do_prazo(Estado.AGUARDANDO_CLIENTE, dias(10), AGORA)
    assert evento is Evento.PRAZO_ESTOUROU
    assert aplicar(Estado.AGUARDANDO_CLIENTE, evento) is Estado.ENCERRADO


def test_sem_nada_a_fazer_o_prazo_nao_inventa_evento():
    assert evento_do_prazo(Estado.AGUARDANDO_CLIENTE, dias(1), AGORA) is None
