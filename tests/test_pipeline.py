import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SC = ROOT / "vagas-linkedin" / "scripts"
sys.path.insert(0, str(SC))
import build_panel  # noqa: E402
import check_active  # noqa: E402
import gupy_search  # noqa: E402
import refresh  # noqa: E402


def gupy_html(status="published", end=None):
    end = end or (dt.date.today() + dt.timedelta(days=20)).isoformat()
    d = {"props": {"pageProps": {"job": {"status": status, "publishedAt": "2026-12-01T00:00:00Z",
                                         "registerEndDate": end, "workplaceType": "hybrid"}}}}
    return '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(d) + "</script>", "u"


class Gupy(unittest.TestCase):
    def test_open(self):
        with mock.patch.object(check_active, "fetch", return_value=gupy_html()):
            st, _, extra = check_active.check_gupy("https://x.gupy.io/job/1")
        self.assertEqual((st, extra["workplace"]), ("ativa", "Híbrido"))

    def test_closed_status_and_deadline(self):
        with mock.patch.object(check_active, "fetch", return_value=gupy_html("closed")):
            self.assertEqual(check_active.check_gupy("https://x.gupy.io/job/1")[0], "encerrada")
        with mock.patch.object(check_active, "fetch", return_value=gupy_html(end="2020-01-01")):
            self.assertEqual(check_active.check_gupy("https://x.gupy.io/job/1")[0], "encerrada")

    def test_generic_page_is_not_proof(self):
        with mock.patch.object(check_active, "fetch", return_value=("<html>vaga de analista</html>", "https://s.com/v")):
            self.assertEqual(check_active.check("https://s.com/v")[0], "nao_verificada")
        with mock.patch.object(check_active, "fetch", return_value=("<html>Vaga encerrada</html>", "https://s.com/v")):
            self.assertEqual(check_active.check("https://s.com/v")[0], "encerrada")


class Search(unittest.TestCase):
    def test_relevance(self):
        self.assertTrue(gupy_search.relevant("(PP) Farmacêutico(a) - Centro", ["Farmacêutico"], []))
        self.assertFalse(gupy_search.relevant("Auxiliar de farmácia", ["Farmacêutico"], []))
        self.assertFalse(gupy_search.relevant("Farmacêutico estagiário", ["Farmacêutico"], ["estagiário"]))

    def test_to_job(self):
        j = gupy_search.to_job({"name": "X", "careerPageName": "Y", "city": "Gramado", "state": "Rio Grande do Sul",
                                "workplaceType": "on-site", "jobUrl": "https://y.gupy.io/job/1",
                                "applicationDeadline": "2027-01-02T00:00:00Z", "publishedDate": "2026-12-07T10:00:00Z"}, "2026-12-07")
        self.assertEqual((j["location"], j["work_mode"], j["deadline"], j["status_active"]), ("Gramado, RS", "Presencial", "2027-01-02", "ativa"))


class Panel(unittest.TestCase):
    def test_scam(self):
        self.assertTrue(build_panel.scam_flags({"description": "Ganhe R$ 300 por dia! Pague taxa de inscrição"}))
        self.assertFalse(build_panel.scam_flags({"description": "Farmacêutico RT, CLT, benefícios"}))

    def test_merge_backup(self):
        jobs = [{"title": "Analista de SEO", "company": "Beta"}]
        jid = build_panel.norm("Analista de SEOBeta").replace(" ", "-")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "b.json"
            f.write_text(json.dumps({"status": {jid: "Candidatado"}, "statusAt": {jid: "2026-12-01"}, "notes": {jid: "ligar"}}), encoding="utf-8")
            self.assertEqual(refresh.merge_backup(jobs, f), 1)
        self.assertEqual((jobs[0]["app_status"], jobs[0]["app_notes"]), ("Candidatado", "ligar"))

    def test_panel_builds_and_script_is_valid_js(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "painel.html"
            subprocess.run([sys.executable, str(SC / "build_panel.py"), "--profile", str(ROOT / "exemplo/profile.json"),
                            "--jobs", str(ROOT / "exemplo/jobs.json"), "--out", str(out)], check=True, capture_output=True)
            html = out.read_text(encoding="utf-8")
            self.assertNotIn("__DATA__", html)
            if shutil.which("node"):
                js = re.findall(r"<script>(.*?)</script>", html, re.S)[-1]
                f = Path(d) / "p.js"
                f.write_text(js, encoding="utf-8")
                r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()


class Text(unittest.TestCase):
    def test_keywords_exclude_company_and_split(self):
        import jobs_text as T
        k = T.extract_keywords("CLAMED em CAXIAS. Exige CRF e SNGPC. Excel. Realiza controle de validade e validade.", ["Excel"], exclude="CLAMED Caxias do Sul")
        self.assertIn("CRF", k)
        self.assertIn("Excel", k)
        self.assertNotIn("CLAMED", k)
        req, nice = T.split_nice("Exigido: CRF. Desejável: inglês.")
        self.assertIn("CRF", req)
        self.assertIn("inglês", nice)

    def test_html_and_salary(self):
        import jobs_text as T
        self.assertIn("- item", T.html_text("<ul><li>item</li></ul>"))
        self.assertEqual(T.find_salary("Salário: R$ 5.003,00 mensal"), "R$ 5.003,00")
        self.assertEqual(T.find_salary("Vale R$ 30 por dia"), "")


class Enrich(unittest.TestCase):
    def test_hiring_signal_and_salary_ref(self):
        jobs = [{"company": "Acme", "title": "A", "status_active": "ativa", "category": "farmacia"} for _ in range(3)]
        jobs.append({"company": "Solo", "title": "B", "status_active": "ativa", "category": "farmacia", "salary": "R$ 5.000"})
        refresh.enrich(jobs, {"salary_ref_by_category": {"farmacia": {"text": "ref", "short": "≈ R$ 1"}}})
        self.assertTrue(any("Várias vagas abertas (3)" in s for s in jobs[0]["hiring_signals"]))
        self.assertEqual(jobs[0]["salary_ref_short"], "≈ R$ 1")
        self.assertNotIn("salary_ref", jobs[3])  # salário real não é trocado por referência
        self.assertEqual(jobs[3]["hiring_signals"], [])
