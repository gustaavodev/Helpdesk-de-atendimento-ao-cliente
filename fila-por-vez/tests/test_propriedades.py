"""Teste de propriedade: o computador gera as sequencias e tenta quebrar a regra.

Caso escrito a mao cobre o caminho que eu lembrei. Sequencia gerada cobre a
que eu nao lembrei, que e onde o defeito mora.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from fila_por_vez import (
    EQUIPE,
    Estado,
    Evento,
    TransicaoInvalida,
    aplicar,
    de_quem_e_a_vez,
    esta_na_fila_ativa,
)

eventos = st.lists(st.sampled_from(list(Evento)), min_size=1, max_size=12)


def _percorrer(sequencia: list[Evento]) -> Estado:
    estado = Estado.AGUARDANDO_EQUIPE
    for evento in sequencia:
        try:
            estado = aplicar(estado, evento)
        except TransicaoInvalida:
            continue
    return estado


@given(sequencia=eventos)
def test_nenhuma_sequencia_leva_a_estado_desconhecido(sequencia: list[Evento]) -> None:
    assert _percorrer(sequencia) in set(Estado)


@given(sequencia=eventos)
def test_so_a_propria_equipe_tira_o_chamado_da_fila_dela(sequencia: list[Evento]) -> None:
    """A invariante dos 37 chamados invisiveis, agora sobre qualquer sequencia.

    Enquanto a bola esta com a equipe, nenhum evento que nao seja dela pode
    fazer o chamado sair da fila ativa.
    """
    estado = Estado.AGUARDANDO_EQUIPE
    for evento in sequencia:
        antes = estado
        try:
            estado = aplicar(estado, evento)
        except TransicaoInvalida:
            continue
        saiu_da_fila = esta_na_fila_ativa(antes) and not esta_na_fila_ativa(estado)
        if saiu_da_fila:
            assert evento in (Evento.EQUIPE_RESPONDEU, Evento.EQUIPE_ENCERROU)


@given(sequencia=eventos)
def test_esta_na_fila_ativa_e_o_mesmo_que_ser_a_vez_da_equipe(sequencia: list[Evento]) -> None:
    estado = _percorrer(sequencia)
    assert esta_na_fila_ativa(estado) == (de_quem_e_a_vez(estado) == EQUIPE)


@given(sequencia=eventos)
def test_so_o_chamado_encerrado_nao_tem_dono(sequencia: list[Evento]) -> None:
    estado = _percorrer(sequencia)
    assert (de_quem_e_a_vez(estado) is None) == (estado is Estado.ENCERRADO)


@given(estado=st.sampled_from(list(Estado)), evento=st.sampled_from(list(Evento)))
def test_a_mesma_entrada_da_sempre_a_mesma_saida(estado: Estado, evento: Evento) -> None:
    try:
        primeiro = aplicar(estado, evento)
    except TransicaoInvalida:
        with pytest.raises(TransicaoInvalida):
            aplicar(estado, evento)
        return
    assert aplicar(estado, evento) is primeiro
