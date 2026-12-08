"""Leitura do texto das vagas: limpa HTML, separa exigido x desejável, acha palavras-chave e salário."""
import html as _html
import re

from jobs_lib import norm, salary_num


def html_text(h):
    """HTML da vaga -> texto com quebras de linha (itens de lista viram linhas)."""
    h = re.sub(r"(?is)<(script|style).*?</\1>", " ", h or "")
    h = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>|</h\d>", "\n", h)
    h = re.sub(r"(?i)<li[^>]*>", "- ", h)
    t = _html.unescape(re.sub(r"<[^>]+>", " ", h))
    t = re.sub(r"[ \t ]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


STOPW = set(
    "para com que uma dos das nos nas por mais como seu sua sera ser ter tem sao este esta isso nosso nossa vaga "
    "empresa candidato experiencia conhecimento desejavel necessario atividades responsabilidades requisitos "
    "beneficios salario area atuar atuacao ensino superior completo ainda sobre entre quando onde cada todos "
    "todas sempre trabalho equipe realiza realizar realizada valores colaboradores colaborador intervalo beneficio "
    "oferecemos ofertamos jornada horas atender mensal escala dias semana estamos proposito mercado historia acesso produtos farmacia farmacias cliente clientes pessoas".split())
SIGLAS_IGNORADAS = {"DE", "DA", "DO", "EM", "OU", "NA", "NO", "AS", "OS", "SA", "ME", "LTDA", "CLT", "PCD", "PPR", "RS", "SP", "PP"}


def _has(text_n, term):
    tn = norm(term)
    return bool(tn) and (" " + tn + " ") in (" " + text_n + " ")


def extract_keywords(text, vocab, limit=18, exclude=""):
    """Palavras-chave: termos do vocabulário do perfil, siglas e palavras que se repetem."""
    tn = norm(text)
    out = []
    ex = set(norm(exclude).split())  # empresa, cargo e cidade não são palavra-chave

    def add(k):
        if k and not any(norm(o) == norm(k) for o in out) and not set(norm(k).split()) <= ex:
            out.append(k)

    for k in vocab:
        if _has(tn, k):
            add(k)
    for a in re.findall(r"\b[A-Z]{2,6}\b", text or ""):
        if a not in SIGLAS_IGNORADAS:
            add(a)
    freq = {}
    for w in tn.split():
        if len(w) >= 6 and w not in STOPW and not w.isdigit():
            freq[w] = freq.get(w, 0) + 1
    for w, n in sorted(freq.items(), key=lambda x: -x[1])[:6]:
        if n >= 2 and w not in ex and not any(w in norm(o) for o in out):
            add(w)
    return out[:limit]


def split_nice(text):
    """Separa o que é exigido do que é desejável/diferencial."""
    m = re.search(r"(?i)(desej[aá]ve(l|is)|diferenciais?|ser[aá] um diferencial|nice to have)", text or "")
    return (text[:m.start()], text[m.start():]) if m else (text or "", "")


def find_salary(text):
    """Salário citado no próprio texto da vaga (perto de 'salário', 'remuneração' ou 'piso')."""
    m = re.search(r"(?i)(sal[aá]rio|remunera[cç][aã]o|piso)[^\n]{0,40}?R\$\s*([\d.]{3,9}(?:,\d{2})?)", text or "")
    return ("R$ " + m.group(2)) if m and salary_num(m.group(2)) else ""
