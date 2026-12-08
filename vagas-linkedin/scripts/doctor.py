#!/usr/bin/env python3
"""Confere se está tudo pronto para usar o Job Finder: programas, arquivos, perfil e acesso às fontes.

Uso: python doctor.py [--workspace vagas]
"""
import argparse
import json
import shutil
import sys
import urllib.request
from pathlib import Path

OK, NO, AVISO = "[ok]   ", "[FALTA]", "[aviso]"


def line(tag, msg):
    print(f"{tag} {msg}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="vagas")
    ws = Path(ap.parse_args().workspace)
    bad = 0
    v = sys.version_info
    if v >= (3, 8):
        line(OK, f"Python {v.major}.{v.minor}")
    else:
        line(NO, "Python 3.8 ou mais novo"); bad += 1
    line(OK if shutil.which("node") else AVISO, "Node.js (só precisa para instalar com npx)" if shutil.which("node") else "Node.js não achado: instale em nodejs.org para usar o comando npx")
    for f in ("profile.json", "jobs.json"):
        if (ws / f).exists():
            line(OK, f"{ws / f}")
        else:
            line(NO, f"{ws / f} não existe. Rode: python init_workspace.py --dir {ws}"); bad += 1
    if (ws / "profile.json").exists():
        p = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
        pref = p.get("preferences", {})
        for k, n in (("titles", "cargos desejados (preferences.titles)"), ("locations", "cidades (preferences.locations)"), ("state", "estado (preferences.state, ex.: RS)")):
            if pref.get(k):
                line(OK, n)
            else:
                line(NO, f"falta {n}"); bad += 1
        if not (p.get("resume") or {}).get("experiences"):
            line(AVISO, "currículo sem experiências: as notas ficarão baixas")
        c, a = p.get("contacts", {}), p.get("form_answers", {})
        for ok, n in ((c.get("linkedin"), "LinkedIn"), (a.get("salary_expectation"), "pretensão salarial"), (a.get("availability"), "disponibilidade")):
            if not ok:
                line(AVISO, f"perfil sem {n}")
    for name, url in (("Gupy", "https://portal.gupy.io/"), ("LinkedIn público", "https://www.linkedin.com/jobs/search/?keywords=teste")):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (vagas-linkedin doctor)"})
            code = urllib.request.urlopen(req, timeout=15).status
            line(OK, f"acesso a {name} (HTTP {code})")
        except Exception as e:
            code = getattr(e, "code", type(e).__name__)
            line(AVISO, f"{name}: {code} (LinkedIn costuma responder 429 a scripts; leia pelo navegador)" if "LinkedIn" in name else f"{name}: {code}")
    print("\nTudo certo." if not bad else f"\n{bad} item(ns) para resolver antes de usar.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
