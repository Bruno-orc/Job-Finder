#!/usr/bin/env python3
"""Confere se cada vaga ainda está aberta e grava status/checked_at em jobs.json.

Uso: python check_active.py --jobs vagas/jobs.json [--max-age 30]
status: ativa | encerrada | nao_verificada (ex.: página exige login)
Só lê páginas públicas. Nunca usa login nem cookies.
"""
import argparse
import datetime as dt
import json
import re
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor
import urllib.request
from pathlib import Path

CLOSED = [
    "nao aceita mais candidaturas", "não aceita mais candidaturas", "no longer accepting",
    "no longer available", "job is no longer", "vaga encerrada", "vaga expirada", "vaga foi encerrada",
    "this job has expired", "position has been filled", "inscricoes encerradas", "inscrições encerradas",
    "esta vaga nao esta mais", "esta vaga não está mais", "job not found", "page not found",
]


def fetch(url, limit, timeout):
    """Baixa a página com 1 nova tentativa em erro de rede ou 429/5xx (espera curta)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vagas-linkedin link check)"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(limit).decode("utf-8", "ignore"), r.geturl()
        except urllib.error.HTTPError as e:
            if attempt == 1 and e.code in (429, 500, 502, 503, 504):
                time.sleep(3)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == 2:
                raise
            time.sleep(2)


def check_gupy(url):
    """Páginas da Gupy trazem o estado oficial da vaga (status, prazo, modalidade) num JSON público."""
    try:
        html, _ = fetch(url, 2_000_000, 25)
    except urllib.error.HTTPError as e:
        return ("encerrada", f"Gupy HTTP {e.code}", {}) if e.code in (404, 410) else ("nao_verificada", f"Gupy HTTP {e.code}", {})
    except Exception as e:
        return "nao_verificada", type(e).__name__, {}
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return "nao_verificada", "Gupy sem dados da vaga", {}

    def find(o):
        if isinstance(o, dict):
            if "status" in o and "publishedAt" in o:
                return o
            for v in o.values():
                r = find(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r:
                    return r
    try:
        job = find(json.loads(m.group(1)))
    except Exception:
        job = None
    if not job:
        return "nao_verificada", "Gupy sem dados da vaga", {}
    end = job.get("registerEndDate") or job.get("expiresAt") or ""
    wp = {"on-site": "Presencial", "remote": "Home office", "hybrid": "Híbrido"}.get(job.get("workplaceType"), "")
    extra = {"deadline": end, "workplace": wp, "posted": (job.get("publishedAt") or "")[:10]}
    try:
        from jobs_text import html_text
        parts = [("Sobre a vaga", job.get("description")), ("Responsabilidades", job.get("responsibilities")),
                 ("Requisitos", job.get("prerequisites")), ("Benefícios e informações", job.get("relevantExperiences"))]
        extra["full_text"] = "\n\n".join(f"{t}:\n{html_text(v)}" for t, v in parts if v)
        extra["prereq_text"] = html_text(job.get("prerequisites") or "")
        extra["steps"] = [x.get("name", "") for x in sorted(job.get("jobSteps") or [], key=lambda x: x.get("order", 0)) if x.get("name")]
    except Exception:
        pass
    if job.get("status") != "published":
        return "encerrada", f"Gupy: status {job.get('status')}", extra
    if end and end < dt.date.today().isoformat():
        return "encerrada", f"Gupy: inscrições encerraram em {end}", extra
    return "ativa", "Gupy: publicada" + (f", inscrições até {end}" if end else ""), extra


def check(url):
    if not url.startswith(("http://", "https://")):
        return "nao_verificada", "link inválido"
    try:
        body, final = fetch(url, 400_000, 20)
        body, final = body.lower(), final.lower()
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return "encerrada", f"HTTP {e.code}"
        return "nao_verificada", f"HTTP {e.code}"
    except Exception as e:  # rede, SSL, timeout
        return "nao_verificada", type(e).__name__
    if "linkedin.com/authwall" in final or "linkedin.com/login" in final:
        return "nao_verificada", "LinkedIn pediu login"
    if any(c in body for c in CLOSED):
        return "encerrada", "texto de vaga encerrada"
    # Página que apenas abre NÃO prova que a vaga está aberta (listagens e anúncios antigos também abrem).
    return "nao_verificada", "o link abre, mas o site não informa se a vaga ainda está aberta: confirme lendo o anúncio"


def one(j, today, max_age, force):
    """Confere uma vaga e devolve a linha de relatório. Altera j no lugar."""
    url = j.get("url", "")
    label = f"{j.get('company','')} | {j.get('title','')}"
    if not force and j.get("checked_at") == today.isoformat() and j.get("status_active") in ("ativa", "encerrada"):
        return "pulado", label + " (já conferida hoje)"
    extra = {}
    if re.search(r"\.gupy\.io/job/", url):
        st, why, extra = check_gupy(url)
    else:
        st, why = check(url)
    prev_ok = j.get("status_active") in ("ativa", "encerrada") and j.get("checked_at") == today.isoformat()
    if st == "nao_verificada" and prev_ok and not why.startswith("publicada"):
        return "mantido", f"{label} (leitura manual de hoje; checagem automática inconclusiva: {why})"
    full = extra.pop("full_text", "")
    prereq = extra.pop("prereq_text", "")
    if full and (len(j.get("description", "")) < len(full) or j.get("source") == "Gupy"):
        j["description"] = full
        j["prereq_text"] = prereq
    for k, v in extra.items():
        if v:
            j[k] = v
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", j.get("posted", "") or "")
    if st == "ativa" and m and not extra.get("deadline"):
        age = (today - dt.date(*map(int, m.groups()))).days
        if age > max_age:
            st, why = "nao_verificada", f"publicada há {age} dias, confirme"
    j["status_active"], j["active_note"], j["checked_at"] = st, why, today.isoformat()
    return st, f"{label} ({why})"


def run(jobs, max_age=45, force=False, workers=4):
    """Confere todas as vagas em paralelo (poucas por vez, para não sobrecarregar os sites)."""
    today = dt.date.today()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        res = list(ex.map(lambda j: one(j, today, max_age, force), jobs))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--max-age", type=int, default=45)
    ap.add_argument("--force", action="store_true", help="reconfere também as vagas já conferidas hoje")
    ap.add_argument("--workers", type=int, default=4, help="conferências simultâneas (padrão 4)")
    a = ap.parse_args()
    path = Path(a.jobs)
    jobs = json.loads(path.read_text(encoding="utf-8"))
    for st, line in run(jobs, a.max_age, a.force, a.workers):
        print(f"{st:15} {line}")
    path.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
