# Vagas LinkedIn: sua máquina de candidaturas

Uma skill para o Claude Code que:

1. Busca vagas que combinam com você (fontes públicas, sem entrar na sua conta do LinkedIn).
2. Confere se cada vaga ainda está aberta.
3. Dá uma nota de compatibilidade e um **potencial de contratação** (0 a 100) para cada uma.
4. Adapta currículo e carta para cada vaga, de forma honesta, em formato que os robôs de triagem (ATS) leem.
5. Humaniza os textos para não parecerem escritos por IA.
6. Monta um **painel visual** com tudo: o que preencher em cada formulário (botão de copiar), se dá para preencher automático e o status de cada candidatura.
7. Otimiza seu perfil do LinkedIn para atrair recrutadores.

> **Prefere ver em imagens?** Abra o `guia.html` desta pasta (clique duas vezes). Ele mostra os 7 passos, o painel e as regras de segurança, e dá para imprimir em PDF.

## O que você precisa
- Claude Code (app ou terminal).
- Node.js (para instalar as skills de apoio) e Python 3.
- Seu currículo atual (PDF, DOCX ou texto). Se não tiver, a skill monta com você por perguntas.

## Instalação (5 minutos)
1. Copie a pasta `vagas-linkedin` para `.claude/skills/` do seu projeto, ou para `C:\Users\SEU_USUARIO\.claude\skills\` (vale para todos os projetos).
2. Instale as skills de apoio, uma vez:
   - Windows (PowerShell): `./instalar_dependencias.ps1`
   - Mac/Linux: `bash instalar_dependencias.sh`
3. Reabra o Claude Code.

## Como usar
1. Digite `/vagas-linkedin` e responda às perguntas (currículo, cargos que quer, cidade/remoto, salário mínimo).
2. O Claude monta seu perfil, busca vagas, confere se estão abertas e adapta currículo e carta para as melhores.
3. Ele abre o **painel** (`vagas/painel.html`). Clique numa vaga para ver:
   - nota e potencial de contratação, com o motivo de cada parte;
   - o que falta no seu currículo para aquela vaga e como cobrir;
   - se dá para preencher automático e o passo a passo;
   - cada campo do formulário com botão **Copiar**.
4. Para candidatar: peça "preenche a vaga X". O Claude preenche no seu navegador e **para antes de enviar**. Você revisa e clica em enviar.
5. Marque o status no painel (Quero, Candidatado, Entrevista...). Rode `/vagas-linkedin` de novo toda semana para novas vagas.

## Regras de segurança (não mude)
- A skill **não raspa o LinkedIn logado** nem automatiza a "Candidatura simplificada". Isso pode banir sua conta.
- **Você clica em enviar.** Sempre.
- Ela **não inventa** experiência, número ou formação. Lacunas aparecem no painel.
- Senhas, CPF e documentos você digita. Nunca passe para o Claude.
- Seus dados ficam só na pasta `vagas/`. **Não compartilhe essa pasta.**

## Perguntas comuns
**Preciso estar logado no LinkedIn?** Não para buscar vagas. Só para otimizar seu perfil e para responder candidatura simplificada, e isso é no seu navegador, com você acompanhando.

**Ele engana os robôs de recrutamento?** Não, e isso seria ruim. Ele usa as palavras da vaga para o que você realmente fez e formata o currículo para ser lido. Truque (texto invisível, palavras soltas) é detectado e derruba sua candidatura.

**Por que algumas vagas aparecem como "confirmar se está aberta"?** Páginas que exigem login não podem ser checadas sem login. Abra o link e confira.

## Arquivos
- `SKILL.md`: instruções para o Claude.
- `scripts/`: busca guiada, checagem de vaga aberta, painel.
- `templates/`: perfil e vagas de exemplo (dados fictícios).
- `references/`: regras de adaptação de currículo e de formulários.
