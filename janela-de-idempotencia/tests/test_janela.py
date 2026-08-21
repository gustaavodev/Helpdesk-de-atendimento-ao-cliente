"""Os pares que existiam em producao tinham de 10 a 46 segundos de diferenca,
mesmo documento, mesmo endereco de rede e a mesma descricao. A janela nasce
desse intervalo medido, nao de um numero escolhido no chute.
"""

from datetime import UTC, datetime, timedelta

import pytest

from idempotencia import (
    PedidoIncompleto,
    assinatura_do_pedido,
    duplicata_recente,
)

AGORA = datetime(2026, 8, 21, 14, 0, tzinfo=UTC)


def pedido(documento="12345678909", descricao="Nao consigo acessar", formulario=1, email=None):
    return {
        "documento": documento,
        "email": email,
        "descricao": descricao,
        "formulario": formulario,
    }


def aberto(segundos_atras, **campos):
    return {
        **pedido(**campos),
        "id": segundos_atras,
        "criado_em": AGORA - timedelta(seconds=segundos_atras),
    }


# --- os pares reais -------------------------------------------------------


@pytest.mark.parametrize("segundos", [1, 10, 46, 89])
def test_o_mesmo_pedido_em_segundos_devolve_o_chamado_que_ja_existe(segundos):
    achado = duplicata_recente(pedido(), [aberto(segundos)], AGORA)
    assert achado is not None
    assert achado["id"] == segundos


def test_passada_a_janela_o_pedido_e_novo():
    assert duplicata_recente(pedido(), [aberto(300)], AGORA) is None


def test_na_borda_exata_da_janela_ainda_e_duplicata():
    assert duplicata_recente(pedido(), [aberto(90)], AGORA) is not None
    assert duplicata_recente(pedido(), [aberto(91)], AGORA) is None


# --- a confusao que deixou o defeito vivo ---------------------------------
# O sistema limitava chamados ativos por pessoa e mesmo assim nasciam pares
# identicos. Sao perguntas diferentes.


def test_limite_de_quantidade_nao_impede_duplicata():
    quatro_assuntos_diferentes = [aberto(600, descricao=f"assunto {i}") for i in range(4)]
    abertos = [*quatro_assuntos_diferentes, aberto(12)]
    assert len(abertos) == 5
    assert duplicata_recente(pedido(), abertos, AGORA) is not None


# --- conteudo chega sujo --------------------------------------------------


def test_espaco_a_mais_no_fim_nao_faz_pedido_novo():
    repetido = pedido(descricao="  Nao consigo   acessar ")
    assert duplicata_recente(repetido, [aberto(10)], AGORA) is not None


def test_documento_com_e_sem_pontuacao_e_a_mesma_pessoa():
    pontuado = pedido(documento="123.456.789-09")
    assert duplicata_recente(pontuado, [aberto(10)], AGORA) is not None


def test_acento_e_caixa_nao_mudam_o_pedido():
    variado = pedido(descricao="NÃO CONSIGO ACESSAR")
    assert duplicata_recente(variado, [aberto(10)], AGORA) is not None


# --- o que NAO pode ser tratado como repeticao ----------------------------


def test_descricao_diferente_e_pedido_diferente():
    outro = pedido(descricao="Quero cancelar")
    assert duplicata_recente(outro, [aberto(10)], AGORA) is None


def test_outro_formulario_e_pedido_diferente():
    assert duplicata_recente(pedido(formulario=2), [aberto(10)], AGORA) is None


def test_pessoa_diferente_com_a_mesma_queixa_nao_e_duplicata():
    outra = pedido(documento="98765432100")
    assert duplicata_recente(outra, [aberto(10)], AGORA) is None


# --- quem nao tem documento ----------------------------------------------


def test_sem_documento_a_identidade_e_o_email():
    por_email = pedido(documento=None, email="pessoa@exemplo.com")
    existente = {**por_email, "id": 7, "criado_em": AGORA - timedelta(seconds=20)}
    assert duplicata_recente(por_email, [existente], AGORA) is not None


def test_sem_documento_e_sem_email_o_pedido_e_recusado():
    with pytest.raises(PedidoIncompleto):
        assinatura_do_pedido(pedido(documento=None, email=None))


# --- desempate ------------------------------------------------------------


def test_havendo_dois_iguais_na_janela_devolve_o_primeiro():
    achado = duplicata_recente(pedido(), [aberto(20), aberto(40)], AGORA)
    assert achado["id"] == 40


def test_chamado_aberto_sem_data_de_criacao_e_recusado():
    """A guarda existe porque data faltando quebraria dentro do laco.

    Sem ela o erro apareceria como falha de tipo no meio da comparacao, longe
    da causa, e num job que roda sozinho.
    """
    sem_data = {**pedido(), "id": 1}
    with pytest.raises(PedidoIncompleto):
        duplicata_recente(pedido(), [sem_data], AGORA)
