"""Propriedades da identidade do pedido.

O conteudo chega sujo de um jeito que ninguem consegue listar a mao: espaco
duplo, acento, caixa trocada, documento as vezes pontuado. Aqui o computador
suja o texto de todo jeito e verifica que a identidade nao muda.
"""

from datetime import UTC, datetime, timedelta

from hypothesis import assume, given
from hypothesis import strategies as st

from idempotencia import (
    assinatura_do_pedido,
    duplicata_recente,
    normalizar_documento,
    normalizar_texto,
)

AGORA = datetime(2026, 8, 21, 14, 0, tzinfo=UTC)

textos = st.text(min_size=1, max_size=40).filter(lambda s: bool(s.strip()))
pontuacao = st.text(alphabet=".-/ ", max_size=4)


def pedido(descricao: str = "nao consigo acessar", documento: str = "12345678909") -> dict:
    return {
        "documento": documento,
        "email": None,
        "descricao": descricao,
        "formulario": 1,
    }


@given(descricao=textos, sobra=st.text(alphabet=" \t\n", max_size=6))
def test_espaco_sobrando_nao_cria_pedido_novo(descricao: str, sobra: str) -> None:
    limpo = assinatura_do_pedido(pedido(descricao))
    sujo = assinatura_do_pedido(pedido(sobra + descricao + sobra))
    assert limpo == sujo


@given(descricao=textos)
def test_caixa_alta_ou_baixa_nao_cria_pedido_novo(descricao: str) -> None:
    assert assinatura_do_pedido(pedido(descricao)) == assinatura_do_pedido(
        pedido(descricao.upper())
    )


@given(sujeira=pontuacao)
def test_pontuacao_no_documento_nao_muda_a_pessoa(sujeira: str) -> None:
    pontuado = "123" + sujeira + "456" + sujeira + "78909"
    assert normalizar_documento(pontuado) == "12345678909"
    assert assinatura_do_pedido(pedido(documento=pontuado)) == assinatura_do_pedido(pedido())


@given(uma=textos, outra=textos)
def test_descricoes_que_diferem_de_verdade_dao_pedidos_diferentes(uma: str, outra: str) -> None:
    """Se as duas continuam diferentes DEPOIS de limpas, sao pedidos distintos.

    A limpeza pode e deve aproximar textos parecidos. O que ela nao pode e
    juntar dois pedidos que continuam diferentes depois de limpos.
    """
    assume(normalizar_texto(uma) != normalizar_texto(outra))
    assert assinatura_do_pedido(pedido(uma)) != assinatura_do_pedido(pedido(outra))


@given(idade_seg=st.integers(min_value=91, max_value=60 * 60 * 24 * 365))
def test_nada_mais_velho_que_a_janela_e_tratado_como_repeticao(idade_seg: int) -> None:
    antigo = {**pedido(), "criado_em": AGORA - timedelta(seconds=idade_seg)}
    assert duplicata_recente(pedido(), [antigo], AGORA) is None


@given(idade_seg=st.integers(min_value=0, max_value=90))
def test_tudo_dentro_da_janela_e_tratado_como_repeticao(idade_seg: int) -> None:
    recente = {**pedido(), "criado_em": AGORA - timedelta(seconds=idade_seg)}
    assert duplicata_recente(pedido(), [recente], AGORA) is not None
