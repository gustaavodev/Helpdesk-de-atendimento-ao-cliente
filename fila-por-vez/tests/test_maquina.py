"""Os testes levam o nome do que quebrou de verdade em producao.

Nomear o teste pelo sintoma que o usuario viu faz o teste sobreviver a
refatoracao: daqui a um ano ninguem lembra do codigo, mas todo mundo lembra
que "sumiram 37 chamados".
"""

import pytest

from fila_por_vez import (
    CLIENTE,
    EQUIPE,
    Estado,
    Evento,
    TransicaoInvalida,
    aplicar,
    de_quem_e_a_vez,
    esta_na_fila_ativa,
)


def test_cliente_escreve_e_a_bola_passa_para_a_equipe():
    assert (
        aplicar(Estado.AGUARDANDO_CLIENTE, Evento.CLIENTE_ESCREVEU) is Estado.AGUARDANDO_EQUIPE
    )


def test_equipe_responde_e_a_bola_volta_para_o_cliente():
    assert (
        aplicar(Estado.AGUARDANDO_EQUIPE, Evento.EQUIPE_RESPONDEU) is Estado.AGUARDANDO_CLIENTE
    )


def test_chamado_que_espera_o_cliente_sai_da_fila_ativa():
    assert esta_na_fila_ativa(Estado.AGUARDANDO_EQUIPE) is True
    assert esta_na_fila_ativa(Estado.AGUARDANDO_CLIENTE) is False
    assert esta_na_fila_ativa(Estado.ENCERRADO) is False


def test_encerrado_nao_e_a_vez_de_ninguem():
    assert de_quem_e_a_vez(Estado.AGUARDANDO_EQUIPE) == EQUIPE
    assert de_quem_e_a_vez(Estado.AGUARDANDO_CLIENTE) == CLIENTE
    assert de_quem_e_a_vez(Estado.ENCERRADO) is None


# --- o bug dos 37 chamados invisiveis -------------------------------------
# Um chamado que ja tinha resposta do cliente voltava sozinho para "esperando
# o cliente" e sumia da fila. Ninguem reclamou, porque chamado que nao aparece
# nao gera reclamacao. Este teste varre TODOS os eventos para garantir que so
# a equipe tira da propria fila.


@pytest.mark.parametrize("evento", list(Evento))
def test_so_a_propria_equipe_tira_o_chamado_da_fila_da_equipe(evento):
    if evento in (Evento.EQUIPE_RESPONDEU, Evento.EQUIPE_ENCERROU):
        assert not esta_na_fila_ativa(aplicar(Estado.AGUARDANDO_EQUIPE, evento))
        return
    if evento is Evento.PRAZO_ESTOUROU:
        with pytest.raises(TransicaoInvalida):
            aplicar(Estado.AGUARDANDO_EQUIPE, evento)
        return
    assert esta_na_fila_ativa(aplicar(Estado.AGUARDANDO_EQUIPE, evento))


def test_prazo_nao_encerra_chamado_que_a_equipe_esta_devendo():
    with pytest.raises(TransicaoInvalida):
        aplicar(Estado.AGUARDANDO_EQUIPE, Evento.PRAZO_ESTOUROU)


# --- o bug das 56 mensagens duplicadas ------------------------------------
# Metade era duplo clique no botao de enviar, metade era o proprio cliente
# mandando de novo achando que nao tinha ido. Escrever duas vezes seguidas
# nao pode mover o chamado duas vezes.


def test_cliente_escrevendo_duas_vezes_nao_move_o_chamado_duas_vezes():
    depois = aplicar(Estado.AGUARDANDO_CLIENTE, Evento.CLIENTE_ESCREVEU)
    assert aplicar(depois, Evento.CLIENTE_ESCREVEU) is depois


def test_equipe_respondendo_duas_vezes_nao_move_o_chamado_duas_vezes():
    depois = aplicar(Estado.AGUARDANDO_EQUIPE, Evento.EQUIPE_RESPONDEU)
    assert aplicar(depois, Evento.EQUIPE_RESPONDEU) is depois


# --- reabertura -----------------------------------------------------------


def test_cliente_escrevendo_reabre_chamado_encerrado():
    assert aplicar(Estado.ENCERRADO, Evento.CLIENTE_ESCREVEU) is Estado.AGUARDANDO_EQUIPE


@pytest.mark.parametrize(
    "evento", [Evento.EQUIPE_RESPONDEU, Evento.EQUIPE_ENCERROU, Evento.PRAZO_ESTOUROU]
)
def test_so_o_cliente_reabre_chamado_encerrado(evento):
    with pytest.raises(TransicaoInvalida):
        aplicar(Estado.ENCERRADO, evento)


# --- invariantes da tabela inteira ----------------------------------------


@pytest.mark.parametrize("estado", list(Estado))
@pytest.mark.parametrize("evento", list(Evento))
def test_nenhum_par_devolve_estado_desconhecido(estado, evento):
    try:
        assert aplicar(estado, evento) in set(Estado)
    except TransicaoInvalida as erro:
        assert erro.estado is estado
        assert erro.evento is evento


@pytest.mark.parametrize("estado", list(Estado))
def test_todo_chamado_aberto_tem_dono(estado):
    assert (de_quem_e_a_vez(estado) is None) == (estado is Estado.ENCERRADO)
