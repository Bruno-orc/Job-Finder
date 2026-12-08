#!/usr/bin/env python3
"""Gera o painel HTML (offline, arquivo único) de vagas pontuadas.

Uso:
  python build_panel.py --profile vagas/profile.json --jobs vagas/jobs.json --out vagas/painel.html
Rode check_active.py antes para marcar quais vagas ainda estão abertas.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from jobs_lib import salary_num

HERE = Path(__file__).resolve().parent


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9+#. ]+", " ", s.lower()).strip()


def toks(s):
    return {t for t in norm(s).split() if len(t) > 2}


ATS = {
    "greenhouse": ("alto", "Greenhouse", [
        "Formulário simples numa página só. Dá para preencher tudo automaticamente.",
        "Anexe o currículo desta vaga (PDF). Cole a carta no campo opcional.",
        "Perguntas extras no fim: responda com os textos do painel."]),
    "lever": ("alto", "Lever", [
        "Formulário curto. Preenchimento automático funciona bem.",
        "Currículo em PDF, links (LinkedIn/portfólio) e carta no campo de comentários."]),
    "gupy": ("alto", "Gupy", [
        "Exige conta na Gupy: crie/entre você mesmo (senha é sua).",
        "Depois dá para preencher dados e perguntas. Há etapas com testes e vídeo: manual.",
        "Mantenha o perfil da Gupy igual ao currículo desta vaga."]),
    "workable": ("alto", "Workable", ["Formulário direto. Preenchimento automático funciona."]),
    "workday": ("manual", "Workday", [
        "Exige criar conta e repete dados do currículo em várias telas.",
        "Use o painel campo a campo, copiando cada valor. Não deixe o robô digitar senha.",
        "Confira datas e cargos: o Workday reimporta o PDF e erra com frequência."]),
    "taleo": ("manual", "Taleo/SAP", ["Exige conta e formulário longo. Faça manual com os botões de copiar."]),
    "linkedin": ("assistido", "LinkedIn candidatura simplificada", [
        "Não automatizamos o LinkedIn (risco para sua conta).",
        "Abra a vaga, clique em Candidatura simplificada e cole as respostas do painel.",
        "Se pedirem currículo, envie o PDF desta vaga. Desmarque 'seguir a empresa' se não quiser."]),
    "email": ("alto", "E-mail", [
        "Rascunho de e-mail: assunto com cargo e seu nome, carta no corpo, currículo em anexo.",
        "Você envia pelo seu e-mail."]),
}


def autofill(job):
    key = norm(job.get("ats", ""))
    t = job.get("apply_type", "")
    if key in ATS:
        lvl, name, steps = ATS[key]
    elif t == "linkedin_easy":
        lvl, name, steps = ATS["linkedin"]
    elif t == "email":
        lvl, name, steps = ATS["email"]
    else:
        lvl, name, steps = ("medio", "Site da empresa", [
            "Formulário próprio: o robô preenche o que reconhecer (nome, e-mail, links, anexo).",
            "Campos diferentes: use os botões de copiar. Confira tudo antes de enviar."])
    return {"level": lvl, "name": name, "steps": steps}


def score(job, p):
    langs = [re.sub(r"\(.*?\)", "", l).strip() for l in p.get("languages", [])]
    skills = p.get("skills", []) + langs
    ptext = norm(" ".join(
        [p.get("summary", ""), " ".join(skills)]
        + [b for e in p.get("experiences", []) for b in e.get("bullets", [])]))
    kws = job.get("keywords") or [s for s in skills if norm(s) in norm(job.get("description", ""))]
    matched, missing = [], []
    for k in kws:
        nk = norm(k)
        hit = any(nk and (nk in norm(s) or norm(s) in nk) for s in skills) or (nk and nk in ptext)
        (matched if hit else missing).append(k)
    skill = len(matched) / len(kws) if kws else 0.5

    jt = toks(job.get("title", ""))
    pref = p.get("preferences", {})
    title = 0.0
    for t in (pref.get("titles") or p.get("target_titles", [])):
        tt = toks(t)
        if tt:
            title = max(title, len(tt & jt) / len(tt))
    mode = norm(job.get("work_mode", "") + " " + job.get("location", ""))
    wm = [norm(x) for x in pref.get("work_modes", [])]
    if "remoto" in mode and (p.get("remote_ok") or "remoto" in wm):
        loc = 1.0
    else:
        city = norm(p.get("location", "")).split(" ")[0]
        loc = 1.0 if city and city in mode else 0.4
    ttl = norm(job.get("title", ""))
    sen = norm(p.get("seniority", ""))
    pen = 1.0
    if re.search(r"\b(senior|sr|lead|lider|head|gerente)\b", ttl) and sen in ("junior", "pleno", ""):
        pen = 0.5
    if re.search(r"\b(junior|jr|estagi\w*|trainee)\b", ttl) and sen in ("senior", "lead"):
        pen = 0.5
    total = round(100 * (0.55 * skill + 0.25 * title + 0.10 * loc + 0.10 * pen))
    return total, matched, missing


SCAM = [
    (r"taxa (de )?(inscri|adesao|cadastro)|pague|pagamento antecipado|deposito (previo|antecipado)|pix para|investimento inicial|compra de (kit|uniforme|material)|curso obrigatorio pago|custo do (kit|treinamento)", "pede dinheiro antes de contratar"),
    (r"ganhos? (ilimitados?|garantidos?)|renda extra (garantida|facil)|ganhe (muito|r ?\d+) (por dia|sem sair)|sem experiencia.{0,25}ganhe", "promete ganho fácil"),
    (r"(somente|apenas|exclusivamente) (por )?(whatsapp|telegram)|chame no (whatsapp|telegram)", "contato só por mensageiro"),
    (r"envie (seu )?(cpf|rg|senha|dados bancarios|numero do cartao|foto do documento)", "pede documento ou senha antes da entrevista"),
]


def scam_flags(job):
    t = norm(" ".join(str(job.get(k, "")) for k in ("title", "description", "note", "company")))
    return [msg for rx, msg in SCAM if re.search(rx, t)]


def age_days(job):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", job.get("posted", "") or "")
    if not m:
        return None
    return max(0, (dt.date.today() - dt.date(*map(int, m.groups()))).days)


def potential(job, fit, auto):
    """Potencial de contratação 0-100: chance de a candidatura virar conversa."""
    age = age_days(job)
    fresh = 50 if age is None else 100 if age <= 3 else 85 if age <= 7 else 65 if age <= 14 else 40 if age <= 30 else 15
    ap = job.get("applicants")
    comp = 55 if ap is None else 100 if ap < 25 else 80 if ap < 50 else 55 if ap < 100 else 35 if ap < 200 else 15
    acc = {"alto": 100, "medio": 75, "assistido": 50, "manual": 40}[auto["level"]]
    if job.get("contact"):
        acc = min(100, acc + 15)
    if job.get("direct_posting"):
        acc = min(100, acc + 10)
    sig = job.get("hiring_signals") or []
    sigv = min(100, 30 * len(sig) + (20 if job.get("salary") else 0))
    comps = [
        ("Compatibilidade", fit, 0.40, "Quanto do que a vaga pede você realmente tem."),
        ("Frescor", fresh, 0.20, "Vaga recente recebe resposta. Passou de 14 dias, a chance cai."),
        ("Concorrência", comp, 0.15,
         "Menos candidatos, mais chance de ser lido." + ("" if ap is not None else " (nº de candidatos não informado)")),
        ("Acesso", acc, 0.15, "Facilidade de entrar: formulário aberto, contato de recrutador, vaga direta da empresa."),
        ("Sinais de contratação", sigv, 0.10, "Empresa crescendo, várias vagas abertas, salário informado."),
    ]
    total = sum(v * w for _, v, w, _ in comps)
    st = job.get("status_active", "nao_verificada")
    if st == "encerrada":
        total = 0
    elif st != "ativa":
        total *= 0.9
    return round(total), [{"label": l, "value": round(v), "weight": w, "note": n} for l, v, w, n in comps], age


def fields(p, job):
    c, a = p.get("contacts", {}), p.get("form_answers", {})
    t = job.get("tailored", {}) or {}
    rows = [
        ("Nome completo", p.get("name")), ("E-mail", c.get("email")), ("Telefone", c.get("phone")),
        ("Cidade", a.get("city") or p.get("location")), ("LinkedIn", c.get("linkedin")),
        ("Portfólio / site", c.get("portfolio")), ("Pretensão salarial", a.get("salary_expectation")),
        ("Disponibilidade para começar", a.get("availability")),
        ("Autorização de trabalho", a.get("work_authorization")),
        ("Como conheceu a vaga", a.get("how_found") or job.get("source")),
        ("Resumo profissional (adaptado)", t.get("summary")),
        ("Carta / mensagem (humanizada)", t.get("cover_letter")),
    ]
    return [{"label": l, "value": v} for l, v in rows if v]


def slug(s):
    return norm(s).replace(" ", "-")


def searches(p):
    """Links de busca pública por cidade (não são vagas confirmadas, só atalhos)."""
    from urllib.parse import quote
    pref = p.get("preferences", {})
    titles = pref.get("titles") or p.get("target_titles", [])
    places = [x for x in (pref.get("locations") or [p.get("location", "")]) if x]
    st = pref.get("state", "")
    out = []
    for t in titles[:2]:
        q = quote(t)
        for place in places:
            loc = f"{place}, {st}" if st else place
            l = quote(loc)
            out.append({"place": place, "title": t, "links": [
                {"label": "LinkedIn", "url": f"https://www.linkedin.com/jobs/search/?keywords={q}&location={l}&f_TPR=r604800&sortBy=DD"},
                {"label": "Indeed", "url": f"https://br.indeed.com/jobs?q={q}&l={l}&fromage=7"},
                {"label": "Vagas.com", "url": f"https://www.vagas.com.br/vagas-de-{slug(t)}-em-{slug(place)}"},
                {"label": "Jooble", "url": f"https://br.jooble.org/SearchResult?rgns={quote(place)}&ukw={q}"},
            ]})
    out.append({"place": "Redes e portais gerais", "title": "", "links": [
        {"label": "Gupy", "url": f"https://portal.gupy.io/job-search/term={quote(titles[0]) if titles else ''}"},
    ]})
    return out


def sources(p):
    """Lista completa de fontes de vagas por grupo, com nível de confiança. Só links de busca públicos."""
    from urllib.parse import quote
    pref = p.get("preferences", {})
    titles = pref.get("titles") or p.get("target_titles", [])
    t = titles[0] if titles else ""
    q = quote(t)
    places = [x for x in (pref.get("locations") or [p.get("location", "")]) if x]
    state = pref.get("state", "")
    reg = p.get("registry_label", "").replace(" nº", "").strip()
    g = lambda query: "https://www.google.com/search?q=" + quote(query)
    A, B, C = ("A", "Mais confiável"), ("B", "Boa"), ("C", "Só como pista")

    def it(group, name, tier, why, links):
        return {"group": group, "name": name, "tier": tier[0], "tier_label": tier[1], "why": why,
                "links": [{"label": l, "url": u} for l, u in links]}

    def li(kw, loc, extra):
        return "https://www.linkedin.com/jobs/search/?keywords=" + quote(kw) + "&location=" + quote(loc) + "&" + extra + "&sortBy=DD"

    G1, G2, G3, G4 = "Buscadores e agregadores", "Portais de emprego", "Oficial, conselho e concursos", "Direto na empresa"
    place0 = places[0] if places else ""
    items = [
        it(G1, "Google Vagas (Google for Jobs)", B,
           "Reúne anúncios de vários sites numa lista só, com filtros de data, tipo e salário, e aponta para o anúncio original. Ótimo para descobrir; abra sempre o original antes de se candidatar.",
           [("Buscar " + pl, "https://www.google.com/search?q=" + quote("vagas " + t + " " + pl) + "&ibp=htl;jobs") for pl in places[:6]]
           + [("Home office", "https://www.google.com/search?q=" + quote("vagas " + t + " home office") + "&ibp=htl;jobs")]),
        it(G1, "LinkedIn Vagas (público)", B, "Maior volume e mostra nº de candidatos. Veja sem login; para candidatar, entre pelo seu navegador.",
           [("Buscar", "https://www.linkedin.com/jobs/search/?keywords=" + q + "&f_TPR=r604800&sortBy=DD")]),
        it(G1, "LinkedIn: buscas mais certeiras (sem login)", A,
           "Mesmas vagas do LinkedIn, mas já filtradas: últimas 24 horas (ser dos primeiros candidatos pesa muito), candidatura simplificada, home office e híbrido. Abra sem entrar na conta.",
           [("Últimas 24 h · " + pl, li(t, pl + (", " + state if state else ""), "f_TPR=r86400")) for pl in places[:4]]
           + [("Candidatura simplificada · " + pl, li(t, pl + (", " + state if state else ""), "f_TPR=r604800&f_AL=true")) for pl in places[:2]]
           + [("Home office (Brasil)", li(t, "Brasil", "f_TPR=r604800&f_WT=2")), ("Híbrido · " + place0, li(t, place0 + (", " + state if state else ""), "f_TPR=r604800&f_WT=3"))]
           + ([("Todos os cargos de uma vez", li(" OR ".join('"' + x + '"' for x in titles[:4]), place0 + (", " + state if state else ""), "f_TPR=r604800"))] if len(titles) > 1 else [])),
        it(G1, "LinkedIn: posts de quem está contratando", B,
           "Muita vaga é divulgada só em post de recrutador e nunca vira anúncio. A busca do Google lê só posts públicos, sem login.",
           [("Posts · " + pl, g('site:linkedin.com/posts ("estamos contratando" OR "vaga aberta" OR "oportunidade") "' + t + '" ' + pl)) for pl in places[:4]]),
        it(G1, "Vagas direto nos sistemas das empresas (Gupy, Solides, Pandapé, InHire…)", A,
           "Vaga publicada pela própria empresa em seu sistema de recrutamento. Uma busca só no Google cobre vários sistemas.",
           [("Gupy", g('site:gupy.io "' + t + '" ' + place0)), ("Solides", g('site:vagas.solides.com.br "' + t + '" ' + place0)),
            ("Pandapé", g('site:pandape.infojobs.com.br OR site:pandape.com.br "' + t + '" ' + place0)),
            ("InHire", g('site:inhire.app "' + t + '" ' + place0)), ("Kenoby", g('site:kenoby.com "' + t + '" ' + place0)),
            ("Recrutei e Abler", g('(site:recrutei.com.br OR site:abler.com.br) "' + t + '" ' + place0)),
            ("Greenhouse, Lever, Workable", g('(site:boards.greenhouse.io OR site:jobs.lever.co OR site:apply.workable.com) "' + t + '" Brasil'))]),
        it(G1, "Alertas por e-mail (as vagas chegam até você)", A,
           "Crie alertas nos sites, uma vez, com os mesmos cargos e cidades. Você mesmo faz isso logado no seu navegador. É a forma mais segura e rápida de ser dos primeiros.",
           [("LinkedIn: abra a busca e ative o sino", li(t, place0 + (", " + state if state else ""), "f_TPR=r86400")),
            ("Gupy: alerta de vagas", "https://portal.gupy.io/"), ("Indeed: alerta", "https://br.indeed.com/jobs?q=" + q + "&fromage=1"),
            ("Google Vagas: ative 'Receber alertas'", "https://www.google.com/search?q=" + quote("vagas " + t + " " + place0) + "&ibp=htl;jobs")]),
        it(G1, "Indeed Brasil", B, "Grande volume e muitos anúncios com salário. Confira se leva ao site da empresa.",
           [("Buscar", "https://br.indeed.com/jobs?q=" + q + "&fromage=7")]),
        it(G1, "Glassdoor", B, "Vagas com avaliações de empresa e salários informados por funcionários. Bom para pesquisar a empresa antes.",
           [("Abrir", "https://www.glassdoor.com.br/Vaga/index.htm")]),
        it(G1, "Talent.com e Jobrapido", C, "Agregadores: copiam anúncios de outros sites. Use só como pista e abra o original.",
           [("Talent.com", "https://br.talent.com/jobs?k=" + q), ("Jobrapido", "https://br.jobrapido.com/?w=" + q)]),
        it(G1, "Jooble", C, "Agregador. Pode trazer vaga velha ou repetida e muitos links não abrem sem cadastro.",
           [("Buscar", "https://br.jooble.org/SearchResult?ukw=" + q)]),
        it(G2, "Vagas.com", B, "Portal tradicional, empresas identificadas, mostra salário mediano do cargo.",
           [("Buscar", "https://www.vagas.com.br/vagas-de-" + slug(t))]),
        it(G2, "Infojobs", B, "Anúncios com data e, às vezes, faixa salarial. Tem filtro home office.",
           [("Buscar", "https://www.infojobs.com.br/vagas-de-emprego-" + slug(t).replace("-", "+") + ".aspx")]),
        it(G2, "Catho", B, "Costuma exibir faixa salarial; parte do conteúdo exige cadastro.",
           [("Buscar", "https://www.catho.com.br/vagas/" + slug(t) + "/")]),
        it(G2, "Empregos.com.br", B, "No ar desde 1998, vagas de várias áreas.",
           [("Buscar", "https://www.empregos.com.br/vagas/" + slug(t))]),
        it(G2, "Trabalha Brasil", B, "Portal gratuito para candidatos, forte em vagas operacionais e de varejo.",
           [("Abrir", "https://www.trabalhabrasil.com.br/")]),
        it(G2, "BNE (Banco Nacional de Empregos)", B, "Forte em cidades do interior e vagas regionais.",
           [("Buscar", "https://www.bne.com.br/vagas-de-emprego-para-" + slug(t))]),
        it(G2, "Solides Vagas", B, "Vagas de empresas que usam a Solides para recrutar, com formulário direto.",
           [("Abrir", "https://vagas.solides.com.br/")]),
        it(G2, "Netvagas", B, "Portal antigo de vagas, com empresas médias e grandes.",
           [("Abrir", "https://www.netvagas.com.br/")]),
        it(G2, "Gupy (vagas direto das empresas)", A, "Vagas publicadas pela própria empresa. Vaga real, sem intermediário.",
           [("Buscar", "https://portal.gupy.io/job-search/term=" + q)]),
        it(G3, "Governo: Ministério do Trabalho (Emprega Brasil / SINE)", A,
           "Intermediação oficial e gratuita. Sem cobrança. Procure também o SINE da sua cidade.",
           [("Ministério do Trabalho", "https://www.gov.br/trabalho-e-emprego/pt-br")]),
        it(G3, "Conselho profissional e sindicato da categoria", A,
           "Conselhos e sindicatos recebem pedidos de vagas e divulgam processos seletivos para a categoria.",
           [(x.get("label", "Site"), x.get("url", "")) for x in p.get("professional_bodies", [])]
           or [("Buscar conselho ou sindicato", g("conselho regional sindicato " + t + " vagas oportunidades " + state))]),
        it(G3, "Concursos e processos seletivos públicos", A,
           "Prefeituras, hospitais públicos, UBS e universidades contratam por concurso ou seleção temporária. Cadastre alertas.",
           [("PCI Concursos", "https://www.pciconcursos.com.br/"),
            ("Prefeituras da região", g("processo seletivo " + t + " prefeitura " + place0 + " " + state))]),
        *[it(G4, grp.get("name", "Empresas do setor"), A, grp.get("why", ""),
             [(n, g(n + " trabalhe conosco vagas " + t + " " + state)) for n in grp.get("companies", [])])
          for grp in p.get("employer_groups", [])],
        *([] if p.get("employer_groups") else [it(G4, "Páginas de carreira das empresas do seu setor", A,
           "Vaga publicada pela própria empresa é a mais confiável. Pesquise o nome das empresas que contratam o seu cargo.",
           [("Buscar carreiras", g(t + " trabalhe conosco carreiras vagas " + state))])]),
        it("Home office", "Remotar", B, "Curadoria de vagas 100% remotas do Brasil, com triagem manual segundo a fonte consultada.",
           [("Abrir", "https://remotar.com.br/")]),
        it("Home office", "Trampos.co", B, "Vagas com filtro Home Office, mais para criativos e marketing.",
           [("Abrir", "https://trampos.co/")]),
        it("Home office", "We Work Remotely e Workana", C,
           "Vagas internacionais e freelas. Pagam em dólar, pedem inglês e raramente servem para o registro do CRF.",
           [("We Work Remotely", "https://weworkremotely.com/"), ("Workana", "https://www.workana.com/")]),
    ]
    tips = [
        "Vaga séria nunca cobra dinheiro, taxa de inscrição, curso ou kit. Se cobrar, é golpe.",
        "Desconfie de salário muito acima do mercado, contato só por WhatsApp pessoal e pedido de dados bancários ou senha.",
        "Confirme a empresa pelo CNPJ e pelo site oficial antes de enviar documentos.",
        "Vaga com mais de 30 dias costuma estar preenchida: confirme com o RH.",
        "Agregadores (Google Vagas, Jooble, Talent) mostram cópias: sempre abra o anúncio original da empresa.",
    ]
    return {"items": items, "tips": tips}


def remote_searches(p):
    """Atalhos para vagas home office na área do usuário."""
    from urllib.parse import quote
    areas = p.get("remote_areas") or []
    out = []
    for a in areas:
        q = quote(a)
        plus = a.replace(" ", "+")
        out.append({"area": a, "links": [
            {"label": "LinkedIn remoto", "url": f"https://www.linkedin.com/jobs/search/?keywords={q}&location=Brasil&f_WT=2&f_TPR=r2592000&sortBy=DD"},
            {"label": "Indeed remoto", "url": f"https://br.indeed.com/jobs?q={q}&l=Remoto&fromage=14"},
            {"label": "Infojobs", "url": f"https://www.infojobs.com.br/vagas-de-emprego-{quote(plus, safe='+')}+home+office.aspx"},
            {"label": "Gupy remoto", "url": f"https://portal.gupy.io/job-search/term={q}&workplaceTypes[]=remote"},
        ]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--out", default="painel.html")
    a = ap.parse_args()
    p = json.loads(Path(a.profile).read_text(encoding="utf-8"))
    jobs = json.loads(Path(a.jobs).read_text(encoding="utf-8"))
    out = []
    for j in jobs:
        s, m, miss = score(j, p)
        auto = autofill(j)
        pot, parts, age = potential(j, s, auto)
        t = j.get("tailored") or {}
        out.append({
            "id": j.get("id") or norm(j.get("title", "") + j.get("company", "")).replace(" ", "-"),
            "title": j.get("title", ""), "company": j.get("company", ""),
            "location": j.get("location", ""), "work_mode": j.get("work_mode", ""),
            "salary": j.get("salary", ""), "url": j.get("url", ""), "source": j.get("source", ""),
            "posted": j.get("posted", ""), "age": age, "applicants": j.get("applicants"),
            "description": j.get("description", ""),
            "active": j.get("status_active", "nao_verificada"), "active_note": j.get("active_note", ""),
            "checked_at": j.get("checked_at", ""),
            "signals": j.get("hiring_signals") or [], "contact": j.get("contact", ""),
            "score": s, "potential": pot, "parts": parts, "matched": m, "missing": miss,
            "auto": auto, "fields": fields(p, j), "tailored": t,
            "ready": bool(t.get("summary") and t.get("cover_letter")),
            "keywords": j.get("keywords") or m + miss, "kw_source": j.get("keywords_source", ""),
            "note": j.get("note", ""), "ats_name": j.get("ats", ""), "category": j.get("category", ""),
            "risk": scam_flags(j), "steps": j.get("steps") or [], "nice": j.get("nice") or [], "app_status": j.get("app_status", ""), "app_status_at": j.get("app_status_at", ""),
            "app_notes": j.get("app_notes", ""),
            "deadline": j.get("deadline", ""), "first_seen": j.get("first_seen", ""),
            "salary_num": salary_num(j.get("salary", "")) or salary_num(j.get("salary_ref_short", "")),
            "salary_real": bool(salary_num(j.get("salary", ""))),
            "salary_ref": j.get("salary_ref", ""), "salary_ref_short": j.get("salary_ref_short", ""),
            "trust": ("oficial" if j.get("status_active") == "ativa" and ".gupy.io/job/" in j.get("url", "")
                      else "lida" if j.get("status_active") == "ativa" else "pista"),
        })
    out.sort(key=lambda x: -x["potential"])
    data = {"name": p.get("name", ""), "headline": p.get("headline", ""),
            "color": p.get("theme_color", "#f26a1b"), "jobs": out,
            "generated": dt.date.today().isoformat(),
            "ws": hashlib.sha1(str(Path(a.out).resolve().parent).encode()).hexdigest()[:8],
            "resume": p.get("resume") or {}, "lexicon": p.get("lexicon", []),
            "registry_label": p.get("registry_label", ""), "searches": searches(p),
            "sources": sources(p), "remote": remote_searches(p),
            "industry_title": p.get("industry_title", "Empresas da região (candidatura espontânea)"), "industry": p.get("industry_companies", []), "industry_tips": p.get("industry_tips", []),
            "categories": p.get("categories") or [{"key": "principal", "label": "Vagas principais"}],
            "contacts": p.get("contacts", {}), "form_answers": p.get("form_answers", {}),
            "skills": p.get("skills", []), "watch": p.get("watchlist", [])}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    html = (HERE / "panel_template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(html, encoding="utf-8")
    print(f"Painel: {a.out} ({len(out)} vagas)")


if __name__ == "__main__":
    main()
