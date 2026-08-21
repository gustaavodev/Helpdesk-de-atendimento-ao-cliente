# fila-por-vez

Máquina de estado que responde uma pergunta só: **de quem é a vez nesse chamado?**

Numa operação de atendimento, a fila por data de abertura engana. O que a equipe
precisa saber não é qual chamado é mais velho, é qual chamado está parado
**esperando ela**. Chamado esperando o cliente é trabalho que não dá para fazer
agora, e fila cheia de coisa que não dá para fazer é fila que a equipe aprende
a ignorar.

Esta é uma peça isolada de um sistema de atendimento que roda em produção. O
sistema é de um cliente e o código dele é privado. Esta peça foi escrita do
zero, sem nada de lá, para deixar a regra à vista.

## As regras

| situação | o que acontece |
|---|---|
| cliente escreve | a vez passa para a equipe |
| equipe responde | a vez volta para o cliente e o chamado sai da fila ativa |
| cliente escreve de novo, no mesmo estado | nada muda |
| chamado parado esperando o cliente | encerra sozinho depois do limite |
| chamado parado esperando a **equipe** | **nunca** encerra por prazo |
| cliente escreve num chamado encerrado | reabre |
| qualquer outro par | levanta `TransicaoInvalida` |

```mermaid
stateDiagram-v2
    state "esperando a equipe" as Equipe
    state "esperando o cliente" as Cliente
    state "encerrado" as Fim

    [*] --> Equipe: chamado aberto
    Equipe --> Cliente: equipe responde
    Cliente --> Equipe: cliente escreve
    Equipe --> Fim: equipe encerra
    Cliente --> Fim: equipe encerra
    Cliente --> Fim: prazo estoura
    Fim --> Equipe: cliente escreve de novo
```

Qualquer par que não esteja no desenho levanta `TransicaoInvalida`. Repare no que
não existe: seta de prazo saindo de "esperando a equipe".

Duas dessas linhas existem por causa de defeito real:

**O prazo não corre contra quem não está devendo.** Encerrar um chamado que a
equipe deixou parado seria a equipe apagando o próprio atraso da fila.

**Evento que não faz sentido estoura, não é ignorado.** Chamado que muda de
estado em silêncio some da fila de alguém, e chamado que some não gera
reclamação: ele só para de ser trabalhado. Foi assim que 37 chamados ficaram
invisíveis até a trilha de auditoria mostrar.

## Usando

```python
from fila_por_vez import Estado, Evento, aplicar, esta_na_fila_ativa

estado = Estado.AGUARDANDO_EQUIPE
estado = aplicar(estado, Evento.EQUIPE_RESPONDEU)

estado is Estado.AGUARDANDO_CLIENTE  # True
esta_na_fila_ativa(estado)  # False, saiu da fila da equipe
```

O prazo devolve o evento, não aplica sozinho. Quem move o chamado é a máquina,
num lugar só:

```python
from fila_por_vez import evento_do_prazo

evento = evento_do_prazo(estado, ultima_mensagem_em, agora)
if evento:
    estado = aplicar(estado, evento)
```

## Rodando na mão

Dá para ver a fila mudar de mão sem abrir o código:

```bash
$ python -m fila_por_vez equipe_respondeu cliente_escreveu
chamado aberto         esperando a equipe     vez: equipe   na fila ativa
equipe_respondeu       esperando o cliente    vez: cliente  fora da fila ativa
cliente_escreveu       esperando a equipe     vez: equipe   na fila ativa
```

E dá para ver a máquina recusando, que é o ponto:

```bash
$ python -m fila_por_vez prazo_estourou
prazo_estourou         recusado: nao da para aplicar prazo_estourou em aguardando_equipe
```

## Testes

```bash
$ pip install -e ".[dev]"
$ pytest -q --cov=src
52 passed
TOTAL 54 0 100%
```

52 testes, sendo 5 de propriedade: em vez de eu listar os casos, o computador gera
sequências de eventos e tenta quebrar a regra. Um deles generaliza o bug dos 37
chamados invisíveis para qualquer sequência possível.

Sem dependência nenhuma além do pytest, e sem banco: a regra não toca em
disco, então roda em um décimo de segundo e dá para rodar a cada tecla.

## Sobre os nomes dos testes

Os testes levam o nome do que o usuário viu quebrar, não o nome da função.
`test_so_a_propria_equipe_tira_o_chamado_da_fila_da_equipe` sobrevive a
refatoração: daqui a um ano ninguém lembra do código, mas todo mundo lembra
que sumiram 37 chamados.

---

Sem licença de uso. Todos os direitos reservados.
