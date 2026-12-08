# Job Finder 💼

### Sua máquina de candidaturas

Uma *skill* para o **Claude Code** que procura vagas, **confirma se ainda estão abertas**, calcula a sua chance de ser chamado, **adapta o currículo para cada vaga** (sem inventar nada) e junta tudo em um **painel visual** que funciona offline.

> Dados 100% fictícios nas imagens abaixo (a "Maria Exemplo" e as empresas não existem).

![Painel de vagas](docs/imgs/01-painel-vagas.png)

## Instalação rápida (1 comando)
```
npx skills add Bruno-orc/Job-Finder --skill vagas-linkedin -g -y
```
Depois reabra o Claude Code e digite `/vagas-linkedin`. (Requer Node.js. Se preferir, veja a instalação manual abaixo.)

## O que ela faz
| | |
|---|---|
| 🔎 **Busca** | Gupy, LinkedIn (busca pública, **sem login**), Indeed, Infojobs, Vagas.com, BNE e sites de empresas. |
| ✅ **Só vaga aberta** | Lê o estado oficial da Gupy (status e prazo). Outras vagas só ganham o selo "Lida" se o anúncio foi aberto e lido no dia. O resto fica como **pista oculta**. |
| 📊 **Nota de verdade** | Compatibilidade, frescor, concorrência, acesso e sinais de contratação, mais o **score do seu currículo** (teste de robô ATS) e a **chance de ser chamado**. |
| ✍️ **Currículo por vaga** | Editável dentro do painel, com folha A4 ao vivo, palavras da vaga destacadas e botão **Adaptar para esta vaga**. Só usa fatos do seu currículo. |
| 💰 **Salário** | Mostra o salário do anúncio ou, se faltar, uma **referência de mercado com a fonte** (sempre rotulada como referência). |
| 🏠 **Modalidade** | Home office, híbrido ou presencial, com filtros e contadores. |
| 🌗 **Visual** | Modo dia e noite, abas, agrupamento por tipo, modalidade ou cidade, e prazo de inscrição (vermelho quando falta pouco). |
| 🤖 **Currículo para passar no robô (ATS)** | Mostra os **filtros eliminatórios** da vaga (formação, registro, idioma, CNH, experiência), confere o cargo e as palavras no contexto e exibe **como o robô lê** o seu currículo. Também baixa em texto simples. Sem truques: nada de texto escondido nem invenção. |
| 🔎 **Buscas turbinadas** | LinkedIn nas últimas 24 h, candidatura simplificada, remoto e híbrido; posts de recrutadores; busca nos sistemas das empresas (Gupy, Solides, Pandapé, InHire…); alertas por e-mail. |
| 🤖 **Vagas novas sozinhas** | `refresh.py --discover` traz vagas abertas da Gupy por cargo e cidade, confere tudo e gera `resumo.md`. Dá para agendar todo dia. |
| 📖 **Texto oficial lido sozinho** | Para vagas da Gupy, traz requisitos, benefícios, **etapas do processo**, palavras exigidas x desejáveis e salário citado. |
| 🎯 **Plano do dia** | Ao abrir, o painel mostra as 3 melhores vagas para candidatar hoje, prazos de 7 dias e retornos a cobrar. |
| 🏭 **Empresas e home office na Gupy** | Lê a página de carreira de empresas escolhidas e a busca só de vagas 100% remotas. |
| 📅 **Calendário** | Baixe um `.ics` com prazos de inscrição e datas para cobrar retorno. |
| 🛡️ **Anti-golpe** | Avisa quando o anúncio pede dinheiro antes, promete ganho fácil ou pede documento e senha. |
| ⚡ **Atualização em 1 comando** | `refresh.py` remove repetidas, confere tudo em paralelo, refaz o painel e mostra: vagas novas, encerradas e prazos que vencem em 7 dias. |
| ⏰ **Funil e follow-up** | Status por vaga com data, aviso "cobrar retorno" após 7 dias, mensagem pronta, anotações, **exportar planilha (CSV)** e atalhos de teclado. |
| 🔒 **Privacidade** | Seus dados ficam numa pasta local (`vagas/`). Nada é enviado a lugar nenhum. |

## Instalação (5 minutos)
1. Instale o [Claude Code](https://claude.com/claude-code), o [Node.js](https://nodejs.org) e o [Python 3](https://python.org).
2. Baixe este repositório (**Code → Download ZIP**) ou use `git clone https://github.com/Bruno-orc/Job-Finder.git`. Copie a pasta **`vagas-linkedin/`** (é o nome da skill, e o comando continua `/vagas-linkedin`) para:
   - `C:\Users\SEU_USUARIO\.claude\skills\` (vale para todos os projetos), ou
   - `.claude/skills/` dentro do seu projeto.
3. Instale as skills de apoio, uma vez:
   - Windows: `./vagas-linkedin/instalar_dependencias.ps1`
   - Mac/Linux: `bash vagas-linkedin/instalar_dependencias.sh`
4. Reabra o Claude Code e digite **`/vagas-linkedin`**.

## Como usar
O passo a passo com imagens está em **[docs/tutorial.md](docs/tutorial.md)**. Resumo:
1. Digite `/vagas-linkedin` e responda às perguntas (cargo, cidade, remoto, salário mínimo) e mande seu currículo.
2. O Claude busca, confirma as vagas abertas e abre o **painel**.
3. Clique numa vaga, veja a chance, **adapte o currículo**, baixe o PDF e candidate-se.
4. Rode de novo toda semana. O painel guarda seu funil (Quero, Candidatado, Entrevista, Oferta).

Quer só ver como é? Abra **[exemplo/painel-exemplo.html](exemplo/painel-exemplo.html)** no navegador.

## E o LinkedIn?
- **Buscar vagas não exige login.** A skill lê a **busca pública** do LinkedIn, no ritmo de uma pessoa, e para se aparecer erro 429, tela de login ou verificação anti-robô.
- **Ela nunca pede nem digita a sua senha** e **não automatiza a sua conta logada** nem o "Candidatura simplificada". Os termos do LinkedIn proíbem robôs e você pode perder a conta. Quem clica em candidatar é você.
- Quer ainda mais vagas do LinkedIn sem risco? Crie **alertas** de vaga (cargo + cidade) na sua conta e cole os links no Claude.
- Detalhes em **[docs/linkedin-seguro.md](docs/linkedin-seguro.md)**.

## Regras de honestidade (não mude)
- Não inventa experiência, número, cargo, formação nem competência. Falta de competência aparece como lacuna.
- Não "engana" robôs de triagem: alinha o seu currículo à vaga com fatos reais e formato legível. Texto invisível ou palavras soltas derrubam candidaturas.
- Salário de referência nunca é apresentado como salário da vaga.
- Você clica em enviar. Sempre.

## Estrutura
```
vagas-linkedin/        a skill (copie para .claude/skills/)
  SKILL.md             instruções para o Claude
  scripts/             busca, checagem de vaga aberta, painel
  templates/           perfil e vagas de exemplo (fictícios)
  references/          regras de adaptação, formulários, fontes e extração
docs/                  tutorial, LinkedIn seguro e imagens
exemplo/               painel de demonstração com dados fictícios
```

## Licença
MIT. Veja [LICENSE](LICENSE).


## Novidades (dezembro de 2026)
- `refresh.py`: um comando limpa repetidas, confere as vagas em paralelo e mostra o que mudou.
- Remoção de vagas duplicadas (mesmo link sem rastreadores ou mesmo cargo, empresa e cidade).
- Selo **NOVA**, ordenação por salário e por prazo, anotações, follow-up e exportação em planilha.
- Busca automática de vagas da Gupy, alerta anti-golpe, palavras desejáveis x exigidas e preparação de entrevista.
- Leitura automática do texto oficial da Gupy (requisitos, etapas), calendário `.ics`, agrupar por empresa e dica de verbos de ação.
- `doctor.py` (diagnóstico), sinal "várias vagas abertas", salário de referência por categoria e links para pesquisar a empresa.
- Backup do painel alimenta o resumo diário (follow-ups).
- Testes automáticos (17) e verificação no GitHub Actions: `python -m unittest discover tests`.
