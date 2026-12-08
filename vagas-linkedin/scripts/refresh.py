#!/usr/bin/env python3
"""Atualiza tudo com um comando: limpa repetidas, confere se as vagas estão abertas e refaz o painel.

Uso: python refresh.py --workspace vagas [--force] [--workers 4]
Mostra no fim o que mudou: vagas novas, que encerraram, que fecham em breve e as que viraram pista.
Só lê páginas públicas. Nunca usa login.
"""
import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

import check_active
import jobs_lib

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="vagas")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-age", type=int, default=45)
    a = ap.parse_args()
    ws = Path(a.workspace)
    jp, pp = ws / "jobs.json", ws / "profile.json"
    if not jp.exists() or not pp.exists():
        sys.exit(f"Não achei {jp} ou {pp}. Rode init_workspace.py primeiro.")
    today = dt.date.today().isoformat()
    jobs = json.loads(jp.read_text(encoding="utf-8"))
    shutil.copy(jp, ws / "jobs.backup.json")

    for w in jobs_lib.validate(jobs):
        print("AVISO:", w)
    jobs, removed = jobs_lib.dedupe(jobs)
    baseline = not any(j.get("first_seen") for j in jobs)  # 1ª vez: não chamar tudo de "novo"
    for j in jobs:
        j.setdefault("first_seen", (j.get("checked_at") or j.get("posted") or "2000-01-01") if baseline else today)
    before = {j["url"] or jobs_lib.job_key(j): j.get("status_active") for j in jobs}

    results = check_active.run(jobs, a.max_age, a.force, a.workers)
    jp.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run([sys.executable, str(HERE / "build_panel.py"), "--profile", str(pp), "--jobs", str(jp),
                    "--out", str(ws / "painel.html")], check=True)

    def k(j):
        return j["url"] or jobs_lib.job_key(j)
    fechou = [j for j in jobs if j.get("status_active") == "encerrada" and before.get(k(j)) not in (None, "encerrada")]
    virou_pista = [j for j in jobs if j.get("status_active") == "nao_verificada" and before.get(k(j)) == "ativa"]
    soon = []
    for j in jobs:
        d = j.get("deadline")
        if d and j.get("status_active") == "ativa":
            left = (dt.date.fromisoformat(d[:10]) - dt.date.today()).days
            if 0 <= left <= 7:
                soon.append((left, j))
    cnt = {}
    for j in jobs:
        cnt[j.get("status_active", "nao_verificada")] = cnt.get(j.get("status_active", "nao_verificada"), 0) + 1

    def show(title, items):
        if items:
            print(f"\n{title} ({len(items)})")
            for j in items:
                print(f"  - {j.get('company','')} | {j.get('title','')}")
    print(f"\n=== Resumo de {today} ===")
    print(f"Vagas: {len(jobs)} | abertas {cnt.get('ativa',0)} | encerradas {cnt.get('encerrada',0)} | a confirmar {cnt.get('nao_verificada',0)} | repetidas removidas {removed}")
    show("Novas hoje", [j for j in jobs if j.get("first_seen") == today])
    show("Encerraram desde a última conferência", fechou)
    show("Voltaram a ser pista (não deu para reconfirmar)", virou_pista)
    if soon:
        print(f"\nInscrições fecham em até 7 dias ({len(soon)})")
        for left, j in sorted(soon, key=lambda x: x[0]):
            print(f"  - em {left} dia(s): {j.get('company','')} | {j.get('title','')}")
    print(f"\nPainel pronto: {ws / 'painel.html'}")


if __name__ == "__main__":
    main()
