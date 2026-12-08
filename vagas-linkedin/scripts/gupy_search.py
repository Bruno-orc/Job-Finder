#!/usr/bin/env python3
"""Traz para o jobs.json as vagas ABERTAS da Gupy (lista pública, sem login), por cargo e cidade.

Uso: python gupy_search.py --workspace vagas [--pages 2] [--dry-run]
Lê profile.preferences (titles, locations, state, avoid_words). Pausa entre pedidos e para se o site recusar.
A Gupy publica prazo, modalidade e data: a vaga já entra como 'ativa' (estado oficial). Descrição completa: abra o link.
"""
import argparse
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import jobs_lib

UF = {"Acre": "AC", "Alagoas": "AL", "Amapá": "AP", "Amazonas": "AM", "Bahia": "BA", "Ceará": "CE", "Distrito Federal": "DF",
      "Espírito Santo": "ES", "Goiás": "GO", "Maranhão": "MA", "Mato Grosso": "MT", "Mato Grosso do Sul": "MS",
      "Minas Gerais": "MG", "Pará": "PA", "Paraíba": "PB", "Paraná": "PR", "Pernambuco": "PE", "Piauí": "PI",
      "Rio de Janeiro": "RJ", "Rio Grande do Norte": "RN", "Rio Grande do Sul": "RS", "Rondônia": "RO", "Roraima": "RR",
      "Santa Catarina": "SC", "São Paulo": "SP", "Sergipe": "SE", "Tocantins": "TO"}
MODE = {"on-site": "Presencial", "remote": "Home office", "hybrid": "Híbrido"}


def fetch_list(term, state, city, page):
    q = {"term": term}
    if state:
        q["state"] = state
    if city:
        q["city"] = city
    if page > 1:
        q["page"] = page
    url = "https://portal.gupy.io/job-search/" + "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in q.items())
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vagas-linkedin gupy list)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read(3_000_000).decode("utf-8", "ignore")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError("página sem dados")
    lst = json.loads(m.group(1))["props"]["pageProps"]["initialJobList"]
    return lst.get("data", []), (lst.get("pagination") or {}).get("total", 0)


def relevant(name, titles, avoid):
    n = jobs_lib.norm(name)
    if any(jobs_lib.norm(a) and jobs_lib.norm(a) in n for a in avoid):
        return False
    for t in titles:
        toks = [w for w in jobs_lib.norm(t).split() if len(w) > 4]
        if toks and all(w[:9] in n for w in toks[:2]):
            return True
    return False


def to_job(g, today):
    st = UF.get(g.get("state", ""), g.get("state", ""))
    return {
        "title": g.get("name", "").strip(), "company": g.get("careerPageName", "").strip(),
        "location": f"{g.get('city','')}, {st}".strip(", "), "work_mode": MODE.get(g.get("workplaceType"), ""),
        "url": g.get("jobUrl", ""), "source": "Gupy", "posted": (g.get("publishedDate") or "")[:10],
        "deadline": (g.get("applicationDeadline") or "")[:10], "description": (g.get("description") or "").strip(),
        "ats": "gupy", "apply_type": "ats", "direct_posting": True,
        "status_active": "ativa", "active_note": "Gupy: lista pública de vagas abertas", "checked_at": today, "first_seen": today,
        "note": "Entrou pela busca da Gupy. Abra o anúncio e cole o texto completo para refinar as palavras-chave.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="vagas")
    ap.add_argument("--pages", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ws = Path(a.workspace)
    p = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
    jp = ws / "jobs.json"
    jobs = json.loads(jp.read_text(encoding="utf-8")) if jp.exists() else []
    pref = p.get("preferences", {})
    titles = pref.get("titles") or p.get("target_titles", [])
    places = pref.get("locations") or [p.get("location", "")]
    inv = {v: k for k, v in UF.items()}
    state = pref.get("state_full") or inv.get(str(pref.get("state", "")).upper(), pref.get("state", ""))
    avoid = pref.get("avoid_words", [])
    today = dt.date.today().isoformat()
    known = {jobs_lib.canon_url(j.get("url", "")) for j in jobs}
    new = []
    try:
        for t in titles[:3]:
            for city in [x.split(",")[0].strip() for x in places[:10]] or [""]:
                for page in range(1, a.pages + 1):
                    data, total = fetch_list(t, state, city, page)
                    for g in data:
                        if not relevant(g.get("name", ""), titles, avoid):
                            continue
                        if state and g.get("state") != state:
                            continue
                        u = jobs_lib.canon_url(g.get("jobUrl", ""))
                        if u and u not in known:
                            known.add(u)
                            new.append(to_job(g, today))
                    time.sleep(1.5)
                    if page * 12 >= total:
                        break
    except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
        print("Parei:", type(e).__name__, e, "(o que já foi lido foi mantido)")
    for j in new:
        print(f"nova  {j['company']} | {j['title']} | {j['location']} (até {j['deadline']})")
    print(f"\n{len(new)} vaga(s) nova(s) da Gupy.")
    if new and not a.dry_run:
        jp.write_text(json.dumps(jobs + new, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
