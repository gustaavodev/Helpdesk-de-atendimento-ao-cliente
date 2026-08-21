"""O que faz dois pedidos serem "o mesmo pedido".

Nao existe identificador enviado pelo cliente aqui: quem abre um chamado por
formulario publico nao manda chave de idempotencia. Entao a identidade tem que
sair do conteudo, e conteudo chega sujo: com acento, com espaco duplo, com
documento as vezes pontuado e as vezes nao.
"""

import unicodedata

Pedido = dict[str, object]
"""O pedido como chega do formulario publico: chaves de texto e valores que
ainda nao foram validados."""


class PedidoIncompleto(Exception):
    """Sem documento nem e-mail nao da para dizer quem repetiu o pedido."""


def normalizar_documento(valor: object) -> str:
    """Fica so o que e digito: 123.456.789-09 e 12345678909 sao a mesma pessoa."""
    texto = valor if isinstance(valor, str) else ""
    return "".join(c for c in texto if c.isdigit())


def normalizar_texto(valor: object) -> str:
    """Sem acento, sem caixa, sem espaco sobrando.

    O mesmo texto colado de novo costuma voltar com um espaco a mais no fim,
    e espaco a mais nao pode fazer o pedido parecer diferente.

    Usa casefold e nao lower. A diferenca aparece em letra que muda de tamanho
    ao virar maiuscula: o s agudo do alemao vira SS, e lower nao desfaz isso,
    entao o mesmo texto viraria dois pedidos diferentes. Quem achou foi o teste
    de propriedade, nao eu.
    """
    texto = valor if isinstance(valor, str) else ""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def assinatura_do_pedido(pedido: Pedido) -> tuple[str, str, object]:
    """A identidade de conteudo do pedido.

    Documento quando existe, e-mail quando nao existe. Um dos dois precisa
    vir: sem nenhum, qualquer pedido pareceria repeticao de qualquer outro.
    """
    documento = normalizar_documento(pedido.get("documento"))
    email = normalizar_texto(pedido.get("email"))
    if not documento and not email:
        raise PedidoIncompleto("pedido sem documento e sem e-mail")
    return (
        documento or email,
        normalizar_texto(pedido.get("descricao")),
        pedido.get("formulario"),
    )
