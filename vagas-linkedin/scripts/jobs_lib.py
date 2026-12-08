"""Funções compartilhadas: limpar link, achar vagas repetidas, validar e ler salário."""
import html as _html
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

TRACK = re.compile(r"^(utm_|trk|refid|tracking|gclid|fbclid|ref$|src$|source$|from$)", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def canon_url(url):
    """Link sem rastreadores. LinkedIn: só o número da vaga."""
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        return url
    m = re.search(r"linkedin\.com/jobs/view/(?:[^/?]*-)?(\d{6,})", url)
    if m:
        return "https://www.linkedin.com/jobs/view/" + m.group(1)
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query) if not TRACK.match(k)]
    return urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/"), urlencode(q), ""))


def job_key(j):
    city = norm(j.get("location", "")).split(" ")[0]
    return norm(j.get("title", "")) + "|" + norm(j.get("company", "")) + "|" + city


def richness(j):
    rank = {"ativa": 3, "encerrada": 2, "nao_verificada": 1}.get(j.get("status_active"), 0)
    return (rank, j.get("checked_at", ""), sum(1 for v in j.values() if v))


def dedupe(jobs):
    """Junta repetidas (mesmo link limpo ou mesmo cargo+empresa+cidade). Devolve (lista, nº removidas)."""
    best, order = {}, []
    for j in jobs:
        j["url"] = canon_url(j.get("url", ""))
        ks = [k for k in ("u:" + j["url"] if j["url"] else "", "t:" + job_key(j)) if k and k not in ("t:||",)]
        hit = next((best[k] for k in ks if k in best), None)
        if hit is None:
            order.append(j)
            hit = j
        elif richness(j) > richness(hit):
            first = hit.get("first_seen")
            hit.clear()
            hit.update(j)
            if first and (not hit.get("first_seen") or first < hit["first_seen"]):
                hit["first_seen"] = first
        for k in ks:
            best[k] = hit
    return order, len(jobs) - len(order)


def validate(jobs):
    """Lista de avisos legíveis (não bloqueia)."""
    out = []
    for i, j in enumerate(jobs, 1):
        name = f"vaga {i} ({j.get('company','?')} | {j.get('title','?')})"
        for f in ("title", "company", "url"):
            if not j.get(f):
                out.append(f"{name}: falta '{f}'")
        if j.get("url") and not str(j["url"]).startswith(("http://", "https://")):
            out.append(f"{name}: link inválido")
        if j.get("posted") and not re.match(r"\d{4}-\d{2}-\d{2}", j["posted"]):
            out.append(f"{name}: 'posted' deve ser AAAA-MM-DD")
        if j.get("status_active") == "ativa" and not j.get("checked_at"):
            out.append(f"{name}: marcada ativa sem data de conferência")
    return out


def salary_num(s):
    """Menor valor mensal em reais citado no texto do salário (para ordenar). 0 se não houver."""
    nums = []
    for m in re.finditer(r"(\d{1,3}(?:\.\d{3})+|\d{3,6})(?:,\d{2})?", str(s or "")):
        v = int(m.group(1).replace(".", ""))
        if 800 <= v <= 60000:
            nums.append(v)
    return min(nums) if nums else 0
