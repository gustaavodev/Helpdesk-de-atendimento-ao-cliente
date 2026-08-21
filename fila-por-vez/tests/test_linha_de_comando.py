import pytest

from fila_por_vez.__main__ import main


def test_sem_evento_nenhum_explica_o_uso(capsys):
    assert main([]) == 2
    assert "uso:" in capsys.readouterr().err


def test_mostra_o_estado_depois_de_cada_evento(capsys):
    assert main(["equipe_respondeu", "cliente_escreveu"]) == 0
    linhas = capsys.readouterr().out.strip().splitlines()
    assert len(linhas) == 3
    assert "esperando a equipe" in linhas[0]
    assert "esperando o cliente" in linhas[1]
    assert "esperando a equipe" in linhas[2]


def test_evento_que_nao_existe_avisa_e_para(capsys):
    assert main(["dancou"]) == 2
    assert "evento desconhecido" in capsys.readouterr().err


def test_transicao_recusada_para_com_codigo_1(capsys):
    """O prazo nao encerra chamado que a equipe esta devendo, e isso aparece."""
    assert main(["prazo_estourou"]) == 1
    assert "recusado" in capsys.readouterr().err


@pytest.mark.parametrize(
    "sequencia", [["equipe_encerrou"], ["equipe_respondeu", "prazo_estourou"]]
)
def test_caminhos_que_encerram_mostram_que_nao_e_a_vez_de_ninguem(sequencia, capsys):
    assert main(sequencia) == 0
    assert "vez: ninguem" in capsys.readouterr().out
