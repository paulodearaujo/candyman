import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class OmpPackageTest(unittest.TestCase):
    def setUp(self):
        self.package = json.loads((ROOT / "package.json").read_text(encoding="utf8"))

    def test_omp_and_pi_extension_manifests_are_declared(self):
        extension = ["./extensions/candyman.ts"]
        self.assertEqual({"extensions": extension, "skills": ["./skills"]}, self.package["omp"])
        self.assertEqual(
            {"extensions": extension, "skills": ["./skills"]},
            self.package["pi"],
        )

    def test_skill_remains_explicitly_invoked(self):
        skill = (ROOT / "skills" / "candyman" / "SKILL.md").read_text(
            encoding="utf8"
        )
        frontmatter = skill.split("---\n", 2)[1]
        self.assertIn("name: candyman", frontmatter)
        self.assertIn("only when the user explicitly invokes Candyman", frontmatter)

    def test_each_mode_is_a_separate_reference(self):
        folder = ROOT / "skills" / "candyman"
        guide = (folder / "SKILL.md").read_text(encoding="utf8")
        for mode in "psilocybin lsd mdma ketamine amphetamine cannabis dmt alcohol".split():
            reference = f"references/{mode}.md"
            self.assertIn(f"[{mode}]({reference})", guide)
            rules = (folder / reference).read_text(encoding="utf8").strip()
            self.assertTrue(rules.startswith(f"## {mode}\n"))
            self.assertNotIn(rules, guide)


if __name__ == "__main__":
    unittest.main()
