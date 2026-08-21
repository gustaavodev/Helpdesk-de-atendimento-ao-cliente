# Helpdesk de atendimento ao cliente

Sistema de atendimento por chamado, em produção, usado todo dia por uma equipe.

Este repositório é um relato. O código é privado, porque o sistema é de um cliente.
O que está aqui é o problema, as decisões e o que quebrou.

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

## Três coisas que quebraram em produção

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

## A lixeira, que virou uma conversa sobre permissão

Descartar chamado ia para uma lixeira compartilhada, e um atendente enxergava o que o
outro tinha descartado. Virou lixeira por pessoa: cada um vê a sua, o administrador vê
todas e filtra por pessoa. Dá para restaurar, apagar de vez, e some sozinho em 30 dias.

## Como está feito

FastAPI, SQLAlchemy async, Alembic com 42 migrações, Postgres. Autenticação por cookie
com JWT e bcrypt. Frente em Alpine.js servida por nginx. Docker, com compose separado
para local e produção.

994 funções de teste em pytest e 85 testes de ponta a ponta em Playwright, cobrindo o
ciclo da vez, a lixeira e as permissões.
