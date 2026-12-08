# Linkedin Job Finder 💼: tutorial do zero ao painel de vagas

Todas as telas usam dados fictícios ("Maria Exemplo"). O painel real tem o mesmo visual.

## Passo 1. Instale e abra a skill
1. Copie a pasta `vagas-linkedin/` para `.claude/skills/` (veja o [README](../README.md)).
2. No Claude Code, digite **`/vagas-linkedin`**.
3. Na primeira vez o Claude abre o **guia visual** (`guia.html`) e cria a sua pasta de trabalho `vagas/`.

## Passo 2. Conte o que você quer
O Claude pergunta, em blocos curtos:
- **Currículo**: cole o texto, indique um PDF ou monte por perguntas.
- **Cargos-alvo** (2 a 4), senioridade e área.
- **Onde**: cidades e se aceita remoto, híbrido ou presencial.
- **Salário mínimo**, palavras ou empresas a evitar e respostas padrão de formulário.

Ele só grava no seu perfil o que você confirmar. Falta de informação não é inventada: fica em branco para você preencher.

## Passo 3. A busca e a checagem de vaga aberta
O Claude procura em Gupy, LinkedIn (busca pública), Indeed e outros e roda a checagem:

| Selo | Significa |
|---|---|
| ✔ **Confirmada na Gupy** | O sistema da empresa diz que a vaga está publicada e mostra o prazo. |
| ✔ **Lida em DD/MM** | O anúncio foi aberto e lido no portal naquele dia e aparecia aberto. |
| ? **Pista a confirmar** | Não foi possível provar. Fica **oculta** até você marcar "mostrar pistas". |

Vaga encerrada some do painel e tem potencial zero.

## Passo 4. Abra o painel
O Claude gera `vagas/painel.html`. Dê duplo clique para abrir no navegador.

![Painel](imgs/01-painel-vagas.png)

- À esquerda, as vagas, ordenadas pela **chance de ser chamado**.
- À direita, os detalhes: salário, modalidade, local, fonte, candidatos e o **resumo das notas**.
- No topo, as abas **Vagas**, **Indústria e empresas** (lista de empresas para candidatura espontânea) e **Onde procurar mais**.
- Botão **Modo dia/noite** e **Salvar backup** (guarda seus status e currículos adaptados).

![Modo noite](imgs/05-modo-noite.png)

## Passo 5. Entenda as notas
- **Potencial da vaga** = compatibilidade (40%) + frescor (20%) + concorrência (15%) + acesso (15%) + sinais de contratação (10%).
- **Score do currículo** (teste de robô/ATS) = palavras-chave (50%) + estrutura e contato (20%) + palavras dentro das experiências (15%) + qualidade do texto (15%).
- **Chance de ser chamado** = 60% do potencial + 40% do score do currículo.

Na aba **Vaga** você vê as palavras-chave que a vaga pede (✓ você tem, ✗ falta). Pode editar e **colar o texto do anúncio** para o painel reler as palavras.

![Vaga](imgs/02-vaga-e-descricao.png)

## Passo 6. Adapte o currículo para a vaga
1. Abra a aba **Currículo desta vaga**.
2. Clique em **Adaptar para esta vaga**. O painel reordena as competências e destaques, ajusta o resumo e mostra **o que mudou e o que falta**.
3. Se você realmente tem uma competência que falta, clique em **Tenho esta competência**. Se não tem, não adicione.
4. Edite qualquer campo: a folha A4 ao lado atualiza ao vivo, com as palavras da vaga destacadas.
5. **Baixar PDF** ou **Copiar texto**.

![Currículo adaptado](imgs/03-curriculo-adaptado.png)

> O currículo base nunca muda. Cada vaga tem a sua versão.

## Passo 7. Candidate-se
Na aba **Candidatura** estão os campos prontos com botão **Copiar**, a carta editável e o passo a passo conforme o tipo de formulário (Gupy, e-mail, site da empresa).

![Candidatura](imgs/04-candidatura.png)

Marque o status (**Quero, Candidatado, Entrevista, Oferta**). Você abre o link, confere e **clica em enviar**.

## Passo 8. Mantenha o painel vivo
- Rode `/vagas-linkedin` toda semana: novas vagas entram, as encerradas saem.
- Use **Agrupar por** tipo, modalidade ou cidade, e marque **mostrar pistas** para ver o que ainda precisa de confirmação.

![Pistas e grupos](imgs/06-pistas-e-grupos.png)

- A aba **Onde procurar mais** lista as melhores fontes de vagas por categoria de confiança, atalhos por cidade e dicas contra golpe.

![Onde procurar](imgs/07-onde-procurar.png)

## Dúvidas comuns
**Preciso estar logado no LinkedIn?** Não para buscar. Veja [LinkedIn seguro](linkedin-seguro.md).

**O painel manda meus dados para algum lugar?** Não. É um arquivo local e os dados ficam na pasta `vagas/`.

**Por que uma vaga aparece como "pista"?** Porque o site não prova que ela está aberta. Abra o link e confira.

**Posso usar para outra profissão?** Sim. Edite as categorias, o dicionário de palavras (`lexicon`) e os cargos no `profile.json`.
