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
    for t in titles:
        for place in places:
            qs = urllib.parse.urlencode({"keywords": t, "location": place, "f_TPR": "r604800", "sortBy": "DD"})
            print(f"{t} / {place}: https://www.linkedin.com/jobs/search/?{qs}")
    print("\n# Filtros ao avaliar:",
          json.dumps({k: pref.get(k) for k in ("min_salary", "company_size", "avoid_companies", "max_age_days")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
