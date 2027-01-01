import re
import unittest
from pathlib import Path

import yaml

from helpers import EXAMPLES, ROOT, SCHEMAS, load_json

DOCS = sorted((ROOT / "docs").rglob("*.md"))
ROOT_MD = [ROOT / "README.md", ROOT / "SPECIFICATION.md", ROOT / "CHANGELOG.md",
           ROOT / "CONTRIBUTING.md", ROOT / "SECURITY.md", ROOT / "SUPPORT.md",
           ROOT / "CODE_OF_CONDUCT.md", ROOT / "SOURCES.md"]
ALL_MD = ROOT_MD + DOCS + [ROOT / "examples" / "README.md"]


class DocumentationTests(unittest.TestCase):
    def test_relative_links_resolve(self) -> None:
        link_re = re.compile(r"\]\(([^)]+)\)")
        for md in ALL_MD:
            text = md.read_text(encoding="utf-8")
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "#")):
                    continue
                path = (md.parent / target.split("#", 1)[0]).resolve()
                with self.subTest(file=str(md.relative_to(ROOT)), target=target):
                    self.assertTrue(path.exists(), f"broken link: {target}")

    def test_requirement_ids_are_complete_and_unique(self) -> None:
        text = (ROOT / "SPECIFICATION.md").read_text(encoding="utf-8")
        ids = re.findall(r"\*\*(AR-\d{2})\.\*\*", text)
        expected = [f"AR-{i:02d}" for i in range(1, 55)]
        self.assertEqual(ids, expected)
        self.assertEqual(len(ids), len(set(ids)))

    def test_adr_set_and_current_decisions(self) -> None:
        adr_dir = ROOT / "docs" / "adr"
        adrs = sorted(p.name for p in adr_dir.glob("0*.md"))
        self.assertEqual(len(adrs), 10)
        self.assertEqual(adrs[0], "0001-scope-gpv-only-subqueues.md")
        self.assertEqual(adrs[-1], "0010-close-p1-contract-decisions.md")
        index = (adr_dir / "README.md").read_text(encoding="utf-8")
        for number in range(1, 11):
            self.assertIn(f"{number:04d}", index)

    def test_versions_and_required_documents(self) -> None:
        spec = (ROOT / "SPECIFICATION.md").read_text(encoding="utf-8")
        self.assertIn("| Версія специфікації | **1.4** |", spec)
        self.assertIn("archive-month-1.0.schema.json", spec)
        required = [
            "docs/09-critical-review.md", "docs/10-real-parser-dry-run.md",
            "docs/11-first-publication.md",
            "docs/adr/0010-close-p1-contract-decisions.md",
            "tests/fixtures/parser/manifest.json",
            ".github/workflows/contracts.yml", "requirements-dev.txt",
            ".github/workflows/nightly.yml", "src/archive_svitlosk/pipeline.py",
            "src/archive_svitlosk/__init__.py",
        ]
        for path in required:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file(), path)
        pwa = (ROOT / "docs" / "05-pwa-integration.md").read_text(encoding="utf-8")
        self.assertIn("https://atomchuk.github.io/Parser-SvitloSk-2/data/subqueues/registry.json", pwa)

    def test_json_files_parse_and_schemas_compile(self) -> None:
        json_files = [p for p in ROOT.rglob("*.json")
                      if not any(part in {".git", ".work", ".tools", "node_modules"} for part in p.parts)]
        for path in json_files:
            with self.subTest(path=str(path.relative_to(ROOT))):
                load_json(path)
        self.assertTrue((SCHEMAS / "archive-month-1.0.schema.json").is_file())
        self.assertTrue((EXAMPLES / "2026-11.synthetic.json").is_file())

    def test_github_issue_forms_are_valid_yaml(self) -> None:
        templates = ROOT / ".github" / "ISSUE_TEMPLATE"
        for path in sorted(templates.glob("*.yml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)
            if path.name != "config.yml":
                for key in ("name", "description", "body"):
                    self.assertIn(key, data, f"{path.name}: missing {key}")
                self.assertIsInstance(data["body"], list)

    def test_workflows_are_valid_yaml(self) -> None:
        workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        names = {p.name for p in workflows}
        self.assertEqual(names, {"contracts.yml", "nightly.yml"})
        for path in workflows:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)
            self.assertIn("jobs", data)
            self.assertTrue(data["jobs"], path.name)


if __name__ == "__main__":
    unittest.main()
