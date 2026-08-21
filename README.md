# Helpdesk de atendimento ao cliente

Sistema de atendimento por chamado, em produção, usado todo dia por uma equipe.

Este repositório é um relato. O código do sistema é privado porque é do cliente,
não meu. O que está aqui é o problema, as decisões e o que quebrou.

## Em uma olhada

| | |
|---|---|
| Situação | em produção, usado todo dia por uma equipe |
| Backend | FastAPI, SQLAlchemy async, Alembic com 42 migrações |
| Banco | PostgreSQL |
| Frontend | Alpine.js servida por nginx |
| Infra | Docker, com compose separado para local e produção |
| Acesso | cookie com JWT e bcrypt |
| Testes do sistema | 994 funções em pytest e 85 de ponta a ponta em Playwright |
| Testes das peças | 75 próprios, incluindo teste de propriedade |
| Verificação | estilo, tipos no modo estrito e 100% de cobertura, a cada push |
| Neste repositório | este relato e duas peças isoladas, escritas do zero |

A última linha importa: os 994 testes são do sistema privado. O que roda aqui são
as duas peças, escritas do zero.

## Como as peças se ligam

```mermaid
flowchart TB
    C["cliente"] -->|formulário público| N["nginx"]
    C -->|responde por e-mail| I["caixa de entrada, lida por IMAP"]
    N --> A["FastAPI"]
    I --> A
    A --> P[("PostgreSQL")]
    A --> O["fila de saída de e-mail"]
    O -->|trava, teto diário e retry| S["SMTP"]
    J["jobs agendados"] --> A
    A --> T["trilha de auditoria"]
```

O que separa isso de um cadastro comum são **duas portas de entrada**. Um chamado
nasce do formulário público ou de um e-mail que a pessoa respondeu, e os dois
precisam cair no mesmo chamado, com a mesma regra de vez. É de onde vem quase toda
a complicação real do sistema, inclusive a de segurança: e-mail que chega tem que
provar de quem é.

## O que ele faz

O cliente abre um chamado, o atendente responde, e o chamado anda entre setores até
fechar. Tem histórico do cliente, permissão por perfil, lixeira e aviso por e-mail.

## A decisão que sustenta o sistema: de quem é a vez

Fila por data de criação não diz o que importa. O que a equipe precisa saber é outra
coisa: esse chamado está parado esperando a gente, ou esperando o cliente?

Então o chamado carrega esse estado. Quando o atendente responde, ele passa a esperar
o cliente e sai da fila ativa. Quando o cliente responde, ele volta com o selo "Sua vez".
A tela da operação virou só duas listas: todos os ativos, e os que são a sua vez.

Parece detalhe. É a diferença entre uma fila que a equipe olha e uma fila que a equipe
aprende a ignorar.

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

    note right of Equipe
        O prazo não encerra daqui.
        Se a equipe está devendo resposta,
        o relógio não corre contra o cliente.
    end note
```

## Quatro coisas que quebraram em produção

**"O e-mail está lento."**
Não estava. O teto diário de envio da conta enchia, e do meio do dia em diante nada
saía. A queixa quase sempre nomeia o sintoma, não a causa. Subi o teto e o "lento"
desapareceu.

**37 chamados invisíveis.**
Um chamado que já tinha resposta do cliente voltava sozinho para o estado de "esperando
o cliente". Ninguém reclamou, porque chamado que não aparece não gera reclamação: ele
só some. Achei pela trilha de auditoria e corrigi os 37 de uma vez.
Bug que engole trabalho calado é mais perigoso que bug que dá erro na tela.

**"O sistema está duplicando mensagem."**
Fui medir antes de consertar. De 56 mensagens duplicadas, cerca de 7 eram o sistema
(duplo clique no botão de enviar). O resto era o próprio cliente mandando de novo,
achando que não tinha ido. Consertei o duplo clique e deixei o resto quieto.
Medir custou vinte minutos e evitou consertar o que não estava quebrado.

**O mesmo chamado, aberto duas vezes.**
No celular, um toque duplo no botão de enviar criava dois chamados idênticos.
Em produção existiam vários pares com o mesmo documento, o mesmo endereço de
rede e a mesma descrição, separados por 10 a 46 segundos.

O sistema já limitava a quantidade de chamados ativos por pessoa, e era isso
que fazia todo mundo achar que o caso estava coberto. Não estava: limite de
quantidade responde "quantos você pode ter abertos", e duplicata responde
"você acabou de mandar isto duas vezes". Duas perguntas diferentes.

O conserto foi uma janela de 90 segundos por conteúdo do pedido, devolvendo o
chamado que já existe em vez de criar outro. Do lado de quem enviou, a segunda
tentativa vira sucesso, que é o certo: a pessoa tocou de novo porque achou que
a primeira não tinha ido.

## A lixeira, que virou uma conversa sobre permissão

Descartar chamado ia para uma lixeira compartilhada, e um atendente enxergava o que o
outro tinha descartado. Virou lixeira por pessoa: cada um vê a sua, o administrador vê
todas e filtra por pessoa. Dá para restaurar, apagar de vez, e some sozinho em 30 dias.

## As regras, em código que roda

Duas peças isoladas do sistema, escritas do zero, com teste e CI:

**[`fila-por-vez/`](fila-por-vez/)** é a máquina de estado que responde de quem
é a vez. 52 testes, e dá para rodar:

```bash
$ python -m fila_por_vez equipe_respondeu cliente_escreveu
chamado aberto         esperando a equipe     vez: equipe   na fila ativa
equipe_respondeu       esperando o cliente    vez: cliente  fora da fila ativa
cliente_escreveu       esperando a equipe     vez: equipe   na fila ativa
```

**[`janela-de-idempotencia/`](janela-de-idempotencia/)** é o que impede o mesmo
pedido, enviado duas vezes em segundos, de virar dois chamados. 23 testes, e a
janela sai do intervalo medido nos pares reais.

As duas rodam em Python 3.11, 3.12 e 3.13 a cada push, sem dependência além do
pytest.

Os testes levam o nome dos defeitos que aparecem aqui em cima. Os 37 chamados
invisíveis viraram `test_so_a_propria_equipe_tira_o_chamado_da_fila_da_equipe`,
e a confusão entre limite e duplicata virou
`test_limite_de_quantidade_nao_impede_duplicata`.

## O que ficou

**Sintoma não é causa.** "O e-mail está lento" era o teto diário de envio cheio, e
não tinha nada a ver com o servidor de e-mail.

**Estado precisa dizer quem deve agir.** Fila por data de abertura não responde a
pergunta que a equipe faz toda hora.

**Bug que engole trabalho é pior que bug que dá erro.** Erro na tela alguém reporta.
Chamado que some, não: ele só para de ser trabalhado.

**Limite de quantidade não é idempotência.** São perguntas diferentes, e confundir as
duas manteve um defeito vivo mesmo com o limite funcionando.

**Medir antes de consertar.** De 56 mensagens duplicadas, 7 eram o sistema. Consertar
as outras 49 teria sido trabalho em cima do problema errado.

**Trilha de auditoria não é papelada.** Foi ela que achou os 37 chamados invisíveis e
foi ela que permitiu corrigir os 37 de uma vez.

## Meu papel

Não fui eu que comecei este sistema. Peguei ele já construído, com a lógica de estado
inconsistente, e o trabalho foi entender o que ele precisava fazer, simplificar o que
estava embolado e consertar. Daí em diante, as features e as correções foram minhas.

Uma pessoa testava e reportava. Cada problema que ela trouxe, eu resolvi. Os quatro
incidentes descritos aqui em cima passaram por mim, do diagnóstico ao conserto.

## As restrições

**O sistema já estava em uso.** Não existia a opção de recomeçar: cada mudança entrou
com a equipe atendendo do outro lado.

**Dado histórico que não podia sumir.** Chamado antigo, mensagem antiga e trilha de
auditoria tinham que continuar válidos depois de cada mudança de regra.

**Lógica herdada.** Consertar o que já roda é diferente de projetar do zero: você não
escolhe o ponto de partida, e não pode parar para arrumar a casa.

## O que isto não resolve

**A janela de idempotência não pega corrida de fração de segundo.** Ela cobre o
intervalo medido em produção, de 10 a 46 segundos, que é duplo toque de gente. Dois
envios de verdade simultâneos ainda criam dois chamados, e resolver isso direito pede
uma restrição no banco, não código de aplicação.

**A máquina de estado não conta tempo.** Ela recebe o aviso de que o prazo estourou.
Quem conta os dias é outra parte, e ela precisa estar certa.

**Encerrar por inatividade é uma aposta.** Quem some por duas semanas e volta reabre o
chamado, e isso é de propósito. O custo é que a contagem de resolvidos fica otimista.

## O que eu faria diferente

**Poria a trava de duplicata no banco desde o começo.** A janela em código resolve o
caso real e não resolve a corrida verdadeira. Uma restrição no banco resolveria os
dois, e teria custado menos do que os pares duplicados que ficaram lá.

**Trataria a trilha de auditoria como parte da regra, não como arquivo morto.** Foi ela
que achou os 37 chamados invisíveis. Se tivesse sido pensada desde o início para
responder perguntas, o defeito teria aparecido em dias, não em semanas.

## Segurança e privacidade

Acesso por cookie com JWT, senha guardada com bcrypt, permissão por papel. Toda leitura
de chamado passa por uma porta só, com a checagem de fila junto: espalhar essa checagem
por endpoint é o jeito de esquecer dela em um.

**Não existe nada real neste repositório.** Nenhum dado de cliente, nenhum nome, nenhum
documento, nenhum domínio, nenhum segredo. Os números citados aqui, os 37 chamados, as
56 mensagens e o intervalo de 10 a 46 segundos, são medidas de produção e não
identificam ninguém.

---

Sem licença de uso. Todos os direitos reservados.
