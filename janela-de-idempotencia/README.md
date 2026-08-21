# janela-de-idempotencia

Dois toques no botão de enviar não podem virar dois chamados.

Aqui não existe chave de idempotência: quem abre chamado por formulário
público não manda identificador nenhum. Então a identidade do pedido tem que
sair do **conteúdo**, e conteúdo chega sujo, com acento, espaço duplo e
documento às vezes pontuado.

## A regra

| pergunta | resposta |
|---|---|
| o que identifica o pedido | documento (ou e-mail), descrição e formulário, normalizados |
| por quanto tempo | 90 segundos |
| o que acontece na repetição | devolve o chamado que já existe, não cria outro |
| dois iguais na janela | devolve o mais antigo |

Devolver o existente faz a segunda tentativa parecer sucesso para quem enviou,
que é o comportamento certo: a pessoa tocou duas vezes porque achou que a
primeira não tinha ido.

## De onde veio o número

Não foi escolhido no chute. Os pares que existiam em produção tinham entre
10 e 46 segundos de diferença, mesmo documento, mesmo endereço de rede e a
mesma descrição. A janela cobre o intervalo medido com folga.

## Limite de quantidade não é isso

O sistema já limitava chamados ativos por pessoa, e mesmo assim nasciam pares
idênticos. São duas perguntas diferentes:

- **quantos você pode ter abertos** é limite de quantidade
- **você acabou de mandar isto duas vezes** é duplicata

Confundir as duas é o que deixou o defeito vivo. Tem um teste com esse nome.

## Rodando

```bash
$ pip install -e ".[dev]"
$ pytest -q
................                                                         [100%]
16 passed in 0.07s
```
