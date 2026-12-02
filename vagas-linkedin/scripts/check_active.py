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
import urllib.error
import urllib.request
from pathlib import Path

CLOSED = [
    "nao aceita mais candidaturas", "não aceita mais candidaturas", "no longer accepting",
    "no longer available", "job is no longer", "vaga encerrada", "vaga expirada", "vaga foi encerrada",
    "this job has expired", "position has been filled", "inscricoes encerradas", "inscrições encerradas",
    "esta vaga nao esta mais", "esta vaga não está mais", "job not found", "page not found",
]


def check_gupy(url):
    """Páginas da Gupy trazem o estado oficial da vaga (status, prazo, modalidade) num JSON público."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vagas-linkedin link check)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            html = r.read(2_000_000).decode("utf-8", "ignore")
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
    if job.get("status") != "published":
        return "encerrada", f"Gupy: status {job.get('status')}", extra
    if end and end < dt.date.today().isoformat():
        return "encerrada", f"Gupy: inscrições encerraram em {end}", extra
    return "ativa", "Gupy: publicada" + (f", inscrições até {end}" if end else ""), extra


def check(url):
    if not url.startswith(("http://", "https://")):
        return "nao_verificada", "link inválido"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vagas-linkedin link check)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(400_000).decode("utf-8", "ignore").lower()
            final = r.geturl().lower()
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--max-age", type=int, default=45)
    a = ap.parse_args()
    path = Path(a.jobs)
    jobs = json.loads(path.read_text(encoding="utf-8"))
    today = dt.date.today()
    for j in jobs:
        url = j.get("url", "")
        extra = {}
        if re.search(r"\.gupy\.io/job/", url):
            st, why, extra = check_gupy(url)
        else:
            st, why = check(url)
        prev_ok = j.get("status_active") in ("ativa", "encerrada") and j.get("checked_at") == today.isoformat()
        if st == "nao_verificada" and prev_ok and not why.startswith("publicada"):
            print(f"{'mantido':15} {j.get('company','')} | {j.get('title','')} (leitura manual de hoje; checagem automática inconclusiva: {why})")
            continue
        for k, v in extra.items():
            if v:
                j[k] = v
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", j.get("posted", "") or "")
        if st == "ativa" and m and not extra.get("deadline"):
            age = (today - dt.date(*map(int, m.groups()))).days
            if age > a.max_age:
                st, why = "nao_verificada", f"publicada há {age} dias, confirme"
        j["status_active"], j["active_note"], j["checked_at"] = st, why, today.isoformat()
        print(f"{st:15} {j.get('company','')} | {j.get('title','')} ({why})")
    path.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
