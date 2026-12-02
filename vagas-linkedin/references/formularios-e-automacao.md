# Formulários e automação assistida

## Campos que quase toda vaga pede
Nome, e-mail, telefone, cidade, LinkedIn, portfólio, currículo (PDF), carta, pretensão salarial, disponibilidade, autorização de trabalho, como conheceu a vaga. Todos saem do `profile.json` e aparecem no painel com botão de copiar.

## Perguntas abertas
Rascunhe com fatos do perfil, passe pelo humanizer-ptbr, mostre ao usuário e só então preencha. Guarde as respostas boas em `form_answers` para reaproveitar.

## Pretensão salarial
Use a faixa do perfil. Se o formulário exigir um número, use o meio da faixa. Nunca invente um valor que o usuário não informou: pergunte.

## Como o robô preenche (agent-browser)
1. Abrir a vaga no navegador do usuário (sessão dele, já logada se o site exigir).
2. Ler os campos da página, casar com os do painel, preencher.
3. Anexar o PDF da vaga.
4. **Parar antes do botão de enviar**, mostrar um resumo do que foi preenchido e esperar o "pode enviar" do usuário. O clique final é do usuário.
5. Captcha, senha, código por e-mail, documentos: o usuário faz.

## Armadilhas por plataforma
- Gupy: testes e vídeo ficam manuais; conta é do usuário.
- Workday: reimporta o PDF e bagunça datas. Conferir tela por tela.
- LinkedIn candidatura simplificada: não automatizar. O painel mostra as respostas, o usuário cola.
- Vaga com link de agregador: procurar a vaga original no site da empresa; candidatar lá.
- Vaga com mais de 30 dias ou "não aceita mais candidaturas": marcar Descartada.
