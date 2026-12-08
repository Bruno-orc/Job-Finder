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

import build_panel
import check_active
import gupy_search
import jobs_lib
import jobs_text

HERE = Path(__file__).resolve().parent


def find_backup(ws, given):
    """Backup salvo pelo painel (status, datas e anotações). Procura na pasta vagas e em Downloads."""
    if given:
        return Path(given)
    cands = list(ws.glob("backup-painel-vagas*.json")) + list((Path.home() / "Downloads").glob("backup-painel-vagas*.json"))
    return max(cands, key=lambda f: f.stat().st_mtime) if cands else None


def merge_backup(jobs, bk):
    """Copia status, data e anotações do backup do painel para o jobs.json (assim o resumo enxerga as candidaturas)."""
    try:
        o = json.loads(bk.read_text(encoding="utf-8"))
    except Exception:
        print("AVISO: backup ilegível:", bk)
        return 0
    n = 0
    for j in jobs:
        jid = j.get("id") or build_panel.norm(j.get("title", "") + j.get("company", "")).replace(" ", "-")
        st = (o.get("status") or {}).get(jid)
        if st:
            j["app_status"], j["app_status_at"] = st, (o.get("statusAt") or {}).get(jid, "")
            n += 1
        if (o.get("notes") or {}).get(jid):
            j["app_notes"] = o["notes"][jid]
    return n


def enrich(jobs, p):
    """Preenche palavras-chave (exigidas x desejáveis) e salário a partir do texto oficial da vaga."""
    vocab = list(p.get("lexicon", [])) + list(p.get("skills", []))
    n = 0
    # sinal de contratação: empresa com várias vagas abertas
    open_by_co = {}
    for j in jobs:
        if j.get("status_active") == "ativa" and j.get("company"):
            open_by_co[jobs_lib.norm(j["company"])] = open_by_co.get(jobs_lib.norm(j["company"]), 0) + 1
    refs = p.get("salary_ref_by_category") or {}
    for j in jobs:
        c = open_by_co.get(jobs_lib.norm(j.get("company", "")), 0)
        sigs = [x for x in (j.get("hiring_signals") or []) if not x.startswith("Várias vagas abertas (")]
        if c >= 3:
            sigs.append(f"Várias vagas abertas ({c})")
        j["hiring_signals"] = sigs
        r = refs.get(j.get("category") or "")
        if r and not j.get("salary") and not j.get("salary_ref"):
            j["salary_ref"], j["salary_ref_short"] = r.get("text", ""), r.get("short", "")
    for j in jobs:
        txt = j.get("description", "")
        if len(txt) < 300 or j.get("keywords_source") not in (None, "", "auto", "tipico") or (j.get("keywords") and j.get("keywords_source") != "auto" and j.get("keywords_source") != "tipico"):
            continue
        req, nice = jobs_text.split_nice(txt)
        exc = " ".join(str(j.get(k, "")) for k in ("company", "title", "location"))
        kws = jobs_text.extract_keywords(req, vocab, exclude=exc)
        if len(kws) >= 3:
            j["keywords"], j["keywords_source"] = kws, "auto"
            j["nice"] = [k for k in jobs_text.extract_keywords(nice, vocab, exclude=exc) if k not in kws] if nice else []
            n += 1
        if not j.get("salary"):
            sal = jobs_text.find_salary(txt)
            if sal:
                j["salary"] = sal
    return n


def profile_gaps(p):
    c, a = p.get("contacts", {}), p.get("form_answers", {})
    chk = [("número do registro profissional", p.get("registry_label") and not (p.get("resume") or {}).get("contact", {}).get("registry")),
           ("link do LinkedIn", not c.get("linkedin")), ("nível de idiomas", not p.get("languages") and not (p.get("resume") or {}).get("languages")),
           ("pretensão salarial", not a.get("salary_expectation")), ("disponibilidade para começar", not a.get("availability"))]
    return [n for n, miss in chk if miss]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="vagas")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-age", type=int, default=45)
    ap.add_argument("--discover", action="store_true", help="antes, busca vagas novas abertas na Gupy")
    ap.add_argument("--backup", help="arquivo de backup do painel (padrão: o mais novo em vagas/ ou Downloads)")
    a = ap.parse_args()
    ws = Path(a.workspace)
    jp, pp = ws / "jobs.json", ws / "profile.json"
    if not jp.exists() or not pp.exists():
        sys.exit(f"Não achei {jp} ou {pp}. Rode init_workspace.py primeiro.")
    today = dt.date.today().isoformat()
    if a.discover:
        sys.argv = ["gupy_search.py", "--workspace", str(ws)]
        gupy_search.main()
    jobs = json.loads(jp.read_text(encoding="utf-8"))
    shutil.copy(jp, ws / "jobs.backup.json")

    for w in jobs_lib.validate(jobs):
        print("AVISO:", w)
    jobs, removed = jobs_lib.dedupe(jobs)
    baseline = not any(j.get("first_seen") for j in jobs)  # 1ª vez: não chamar tudo de "novo"
    for j in jobs:
        j.setdefault("first_seen", (j.get("checked_at") or j.get("posted") or "2000-01-01") if baseline else today)
    bk = find_backup(ws, a.backup)
    if bk:
        print(f"Backup do painel: {bk.name} ({merge_backup(jobs, bk)} candidaturas lidas)")
    before = {j["url"] or jobs_lib.job_key(j): j.get("status_active") for j in jobs}

    results = check_active.run(jobs, a.max_age, a.force, a.workers)
    en = enrich(jobs, json.loads(pp.read_text(encoding="utf-8")))
    if en:
        print(f"Palavras-chave lidas do texto oficial: {en} vaga(s)")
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
