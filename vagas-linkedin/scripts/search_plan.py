#!/usr/bin/env python3
"""Gera a lista de buscas a partir das preferências do perfil.

Uso: python search_plan.py --profile vagas/profile.json
Saída: consultas prontas para WebSearch (uma por linha) e links de busca pública.
"""
import argparse
import json
import urllib.parse
from pathlib import Path

SITES = [
    ("LinkedIn (público)", "site:linkedin.com/jobs/view"),
    ("Gupy", "site:gupy.io"),
    ("Greenhouse", "site:boards.greenhouse.io"),
    ("Lever", "site:jobs.lever.co"),
    ("Vagas.com", "site:vagas.com.br"),
    ("Solides", "site:vagas.solides.com.br"),
    ("Pandapé", "site:pandape.com.br"),
    ("InHire", "site:inhire.app"),
    ("Posts do LinkedIn", "site:linkedin.com/posts (\"estamos contratando\" OR \"vaga aberta\")"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    a = ap.parse_args()
    p = json.loads(Path(a.profile).read_text(encoding="utf-8"))
    pref = p.get("preferences", {})
    titles = pref.get("titles") or p.get("target_titles", [])
    places = pref.get("locations") or [p.get("location", "")]
    modes = pref.get("work_modes") or (["remoto"] if p.get("remote_ok") else [""])
    avoid = " ".join('-"%s"' % w for w in pref.get("avoid_words", []))
    seen = set()
    print("# Consultas para WebSearch (rode todas, ordene por data):\n")
    for t in titles:
        for place in places:
            for m in modes:
                for name, site in SITES:
                    q = f'{site} "{t}" {place} {m} {avoid}'.strip()
                    q = " ".join(q.split())
                    if q not in seen:
                        seen.add(q)
                        print(q)
    print("\n# Links de busca pública do LinkedIn (abra no navegador, sem login):\n")
    variants = [("24h", {"f_TPR": "r86400"}), ("semana", {"f_TPR": "r604800"}),
                ("simplificada", {"f_TPR": "r604800", "f_AL": "true"}), ("remoto", {"f_TPR": "r604800", "f_WT": "2"}),
                ("híbrido", {"f_TPR": "r604800", "f_WT": "3"})]
    for t in titles:
        for place in places:
            for tag, extra in variants:
                if tag in ("remoto", "híbrido") and place != places[0]:
                    continue
                qs = urllib.parse.urlencode({"keywords": t, "location": place, **extra, "sortBy": "DD"})
                print(f"{t} / {place} [{tag}]: https://www.linkedin.com/jobs/search/?{qs}")
    if len(titles) > 1:
        kw = " OR ".join('"%s"' % t for t in titles[:4])
        qs = urllib.parse.urlencode({"keywords": kw, "location": places[0], "f_TPR": "r604800", "sortBy": "DD"})
        print(f"todos os cargos / {places[0]} [semana]: https://www.linkedin.com/jobs/search/?{qs}")
    print("\n# Ordem de leitura: 24h primeiro; no máximo 1 página por busca; pare ao ver HTTP 429, login ou verificação.")
    print("\n# Filtros ao avaliar:",
          json.dumps({k: pref.get(k) for k in ("min_salary", "company_size", "avoid_companies", "max_age_days")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
