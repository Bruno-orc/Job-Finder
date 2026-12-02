#!/usr/bin/env python3
"""Prepara a pasta de trabalho de quem vai usar a skill pela primeira vez.

Uso: python init_workspace.py [--dir vagas]
Cria vagas/profile.json (em branco), vagas/jobs.json (vazio) e vagas/curriculos/.
Não sobrescreve nada que já existe.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLANK = HERE.parent / "templates" / "profile.blank.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="vagas")
    a = ap.parse_args()
    d = Path(a.dir)
    (d / "curriculos").mkdir(parents=True, exist_ok=True)
    made = []
    prof = d / "profile.json"
    if not prof.exists():
        prof.write_text(BLANK.read_text(encoding="utf-8"), encoding="utf-8")
        made.append(str(prof))
    jobs = d / "jobs.json"
    if not jobs.exists():
        jobs.write_text("[]", encoding="utf-8")
        made.append(str(jobs))
    print("Pasta pronta:", d.resolve())
    print("Criados:", ", ".join(made) if made else "nada (já existia tudo)")
    p = json.loads(prof.read_text(encoding="utf-8"))
    falta = [k for k in ("name", "location", "target_titles", "skills", "experiences") if not p.get(k)]
    print("Ainda falta preencher no perfil:", ", ".join(falta) if falta else "nada, perfil completo")
    print("Dado pessoal fica só nesta pasta. Não compartilhe a pasta vagas/ com ninguém.")


if __name__ == "__main__":
    main()
