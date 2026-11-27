import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES_DIR = SKILL_DIR / "references"

BANNED_WORDS = [
    "additionally", "crucial", "delve", "enduring", "enhance", "fostering",
    "garner", "interplay", "intricate", "pivotal", "showcase",
    "tapestry", "testament", "underscore", "vibrant",
]

ALLOWED_PROPER_NOUNS = {
    "agentskills", "gemini", "anthropic", "google", "posix", "tdd",
    "red", "green", "verify", "refactor", "yaml", "json", "sql",
    "cli", "ai", "skill.md", "agents.md", "claude.md",
}


class TestWritingSkillsCompliance(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(SKILL_MD.is_file(), f"SKILL.md must exist at {SKILL_MD}")
        self.content = SKILL_MD.read_text(encoding="utf-8")

    def test_frontmatter(self) -> None:
        match = re.match(r"^---\n(.*?)\n---\n", self.content, re.DOTALL)
        self.assertIsNotNone(match, "Frontmatter must be present")
        fm = match.group(1)
        self.assertIn("name: writing-for-agents", fm)
        desc_match = re.search(r"description:\s+(.*)", fm)
        self.assertIsNotNone(desc_match, "Description must be present")
        desc = desc_match.group(1)
        self.assertTrue(desc.startswith("Use when"), "Description must start with 'Use when'")
        self.assertIn("Don't use for", desc, "Description must include 'Don't use for'")
        self.assertLessEqual(len(desc), 500, f"Description exceeds 500 chars: {len(desc)}")

    def test_structure_and_budget(self) -> None:
        lines = self.content.splitlines()
        self.assertLessEqual(len(lines), 250, f"SKILL.md exceeds 250 lines: {len(lines)}")
        for marker in ("<HARD-GATE>", "## Modes", "## Reference quick routing", "## Boundary isolation", "## Quick audit checklist"):
            self.assertIn(marker, self.content, f"Missing required section: {marker}")
        self.assertIn("| ID | Title | Pattern description | Why it fails | Concrete fix |", self.content)
        steps = re.findall(r"### Step \d+\..*?(?=### Step|\n## |\Z)", self.content, re.DOTALL)
        self.assertGreaterEqual(len(steps), 3, "Workflow steps must be present")
        for step in steps:
            self.assertIn("Completion criterion.", step, "Every step must end with a binary completion criterion")

    def test_references_and_cleanup(self) -> None:
        self.assertTrue((REFERENCES_DIR / "spec-and-standards.md").is_file())
        self.assertTrue((REFERENCES_DIR / "testing-skills.md").is_file())
        removed = [
            "persuasion-principles.md", "testing-skills-with-subagents.md",
            "render-graphs.js", "graphviz-conventions.dot", "agents/openai.yaml",
            "references/agentskills-spec.md", "references/google-agent-standards.md",
            "references/skill-mechanics.md", "references/anthropic-best-practices.md",
        ]
        for rel in removed:
            self.assertFalse((SKILL_DIR / rel).exists(), f"Consolidated or legacy file must be removed: {rel}")

    def test_unslop_and_heading_hygiene(self) -> None:
        fence_re = re.compile(r"^\s*(?:`{3,}|~{3,})")
        for path in [SKILL_MD, *sorted(REFERENCES_DIR.glob("*.md"))]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Em dash found in {path.name}")
            self.assertNotIn("\u2013", text, f"En dash found in {path.name}")
            for emoji in ("\u274c", "\u2705"):
                self.assertNotIn(emoji, text, f"Emoji found in {path.name}")
            lower = text.lower()
            for word in BANNED_WORDS:
                self.assertEqual(len(re.findall(rf"\b{word}\b", lower)), 0, f"Banned word '{word}' in {path.name}")
            in_fence = False
            for idx, line in enumerate(text.splitlines(), 1):
                if fence_re.match(line):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                prose = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line.lstrip())
                self.assertNotIn(" - ", prose, f"Spaced hyphen dash in {path.name}:{idx}")
                if line.startswith("#"):
                    heading = line.lstrip("#").strip()
                    cleaned = re.sub(r"^(?:Step\s+\d+\.|\d+\.)\s*", "", heading, flags=re.IGNORECASE)
                    words = [w.strip("(),.:'\"`") for w in cleaned.split() if w.strip("(),.:'\"`")]
                    for w in words[1:]:
                        if (w.isupper() and len(w) > 1) or w.lower() in ALLOWED_PROPER_NOUNS:
                            continue
                        self.assertFalse(w[0].isupper(), f"Sentence case violated in {path.name}:{idx}: '{heading}'")


if __name__ == "__main__":
    unittest.main()
