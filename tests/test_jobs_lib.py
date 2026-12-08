import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vagas-linkedin" / "scripts"))
import jobs_lib as L  # noqa: E402


class T(unittest.TestCase):
    def test_canon_linkedin(self):
        a = "https://br.linkedin.com/jobs/view/analista-de-x-at-acme-3912345678?trk=public&refId=abc"
        self.assertEqual(L.canon_url(a), "https://www.linkedin.com/jobs/view/3912345678")

    def test_canon_strips_tracking(self):
        self.assertEqual(L.canon_url("https://Site.com/vaga/1/?utm_source=x&id=7#top"), "https://site.com/vaga/1?id=7")

    def test_dedupe_same_job_two_links(self):
        jobs = [
            {"title": "Farmacêutico", "company": "Acme", "location": "Caxias do Sul, RS", "url": "https://a.com/1?utm_x=1"},
            {"title": "Farmaceutico", "company": "ACME", "location": "Caxias do Sul - RS", "url": "https://b.com/9",
             "status_active": "ativa", "checked_at": "2026-12-01"},
        ]
        out, removed = L.dedupe(jobs)
        self.assertEqual((len(out), removed), (1, 1))
        self.assertEqual(out[0]["status_active"], "ativa")  # fica a versão mais confiável

    def test_dedupe_keeps_different_cities(self):
        jobs = [{"title": "A", "company": "B", "location": "Gramado", "url": "https://x/1"},
                {"title": "A", "company": "B", "location": "Canela", "url": "https://x/2"}]
        self.assertEqual(len(L.dedupe(jobs)[0]), 2)

    def test_validate(self):
        w = L.validate([{"title": "A", "company": "", "url": "ftp://x", "posted": "01/12/2026"}])
        self.assertEqual(len(w), 3)

    def test_salary_num(self):
        self.assertEqual(L.salary_num("R$ 7.500 a R$ 9.000"), 7500)
        self.assertEqual(L.salary_num("a combinar"), 0)
        self.assertEqual(L.salary_num("R$ 4.960,00 (média)"), 4960)


if __name__ == "__main__":
    unittest.main()
