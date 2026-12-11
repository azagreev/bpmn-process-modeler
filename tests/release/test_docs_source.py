"""Stage 0b: Context7 replaces Kapa; the Camunda 7 reference is always read."""
import re
import unittest
from pathlib import Path

from tests.release.test_metadata import parse_skill_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[2]
REFERENCE = REPO_ROOT / "references" / "camunda-knowledge-snapshot.md"

# Same file set as the skill archive in test_package_build.build_skill_package.
ARCHIVE_TOP_FILES = ("SKILL.md", "README.md", "LICENSE", "CONTRIBUTING.md", "SECURITY.md")

ENGINE_VERIFIED_RULES = (
    "e_no_historyTimeToLive",
    "e_camunda_calledElement",
    "e_multiInstance_inputCollection",
    "e_feel_style_condition",
    "e_xor_flows_without_conditions",
    "e_default_flow_has_condition",
    "e_annotation_before_flow_nodes",
    "e_initiator_without_declaration",
)
ENGINE_MARK = "проверено движком"


def read(path):
    return path.read_text(encoding="utf-8")


def archive_texts():
    paths = [REPO_ROOT / name for name in ARCHIVE_TOP_FILES]
    paths += sorted((REPO_ROOT / "references").rglob("*.md"))
    for path in paths:
        text = read(path)
        if path.name == "README.md":
            # Historic changelog entries describe older versions verbatim.
            text = text.split("## Changelog", 1)[0]
        yield path.relative_to(REPO_ROOT), text


def skill_section(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j]


class DocsSourceTests(unittest.TestCase):
    """Т0б.1: the archive names Context7, not Kapa."""

    def test_no_kapa_in_archive(self):
        for rel, text in archive_texts():
            for word in ("kapa", "search_camunda_knowledge_sources"):
                self.assertNotIn(word, text.lower(), f"{rel} mentions {word!r}")

    def test_frontmatter_has_no_requires_mcp(self):
        frontmatter = parse_skill_frontmatter()
        self.assertNotIn("requires_mcp", frontmatter)
        self.assertIn("compatibility", frontmatter)
        self.assertIn("Context7", frontmatter["compatibility"])

    def test_skill_names_library_and_tool(self):
        skill = read(REPO_ROOT / "SKILL.md")
        self.assertIn("/websites/camunda_manual", skill)
        self.assertIn("query-docs", skill)

    def test_readme_gives_context7_url(self):
        readme = read(REPO_ROOT / "README.md")
        self.assertIn("https://mcp.context7.com/mcp", readme)


class TextContractTests(unittest.TestCase):
    """Т0б.2: reference always read; Context7 optional, limited, no input data."""

    def setUp(self):
        self.skill = read(REPO_ROOT / "SKILL.md")
        self.step1 = skill_section(self.skill, "### Step 1 —", "### Step 1.5")
        self.step5 = skill_section(self.skill, "### Step 5 —", "### Step 6")
        self.step7 = skill_section(self.skill, "### Step 7 —", "### Step 8")

    def test_rule_1_and_step_1_read_reference_in_full(self):
        rule1 = skill_section(self.skill, "1. **Camunda 7 reference", "\n2. ")
        for text in (rule1, self.step1):
            self.assertIn("camunda-knowledge-snapshot.md", text)
            self.assertRegex(text, r"in full|from start to end")
        self.assertIn("with or without an MCP server", self.step1)

    def test_no_snapshot_expiry(self):
        self.assertNotIn("snapshot_expiry", self.skill)
        self.assertNotIn("Next refresh due", read(REFERENCE))

    def test_missing_context7_never_halts(self):
        self.assertIn("never stops the workflow", self.skill)
        sentences = re.split(r"(?<=[.:])\s+", self.skill)
        for sentence in (s for s in sentences if "HALT" in s or "stop and say" in s):
            self.assertNotIn("Context7", sentence, f"stop tied to Context7: {sentence}")
        self.assertIn("Context7 unavailable", self.step5)
        self.assertIn("Context7 в этой сессии был недоступен", self.step7)

    def test_limit_and_data_rules_are_stated(self):
        self.assertIn("at most 3 `query-docs` calls and 1 `resolve-library-id` call", self.step5)
        self.assertIn("Never put input text", self.step5)
        self.assertIn("https://docs.camunda.org/manual/7.24/", self.step5)
        self.assertIn("https://docs.camunda.org/manual/latest/", self.step5)
        self.assertIn("Never call any other tool of that server", self.step5)

    def test_three_xml_comment_states(self):
        comments = re.findall(r"<!-- Camunda knowledge: [^\n]*-->", self.step5)
        self.assertEqual(len(comments), 3, comments)


class EngineMarkTests(unittest.TestCase):
    """Т0б.3: engine-verified rules are marked and cannot be overridden."""

    def test_rules_carry_engine_mark(self):
        marks = [line for line in read(REFERENCE).splitlines() if line.startswith(f"> {ENGINE_MARK}:")]
        joined = "\n".join(marks)
        for mutation in ENGINE_VERIFIED_RULES:
            self.assertIn(f"`{mutation}`", joined, f"no engine mark for {mutation}")
        self.assertTrue(any("initiator" in line for line in marks), "no engine mark for camunda:initiator")

    def test_skill_forbids_overriding_marked_rules(self):
        step5 = skill_section(read(REPO_ROOT / "SKILL.md"), "### Step 5 —", "### Step 6")
        self.assertIn(f"marked «{ENGINE_MARK}» is never overridden by a fragment", step5)


class TableOfContentsTests(unittest.TestCase):
    """Т0б.4: the reference TOC matches its level-2 headings."""

    def test_toc_matches_headings(self):
        text = read(REFERENCE)
        head, body = text.split("## Оглавление", 1)
        toc_block, rest = body.split("\n---\n", 1)
        toc = [line[2:].strip() for line in toc_block.splitlines() if line.startswith("- ")]
        headings = [line[3:].strip() for line in rest.splitlines() if line.startswith("## ")]
        self.assertTrue(toc)
        self.assertEqual(toc, headings)


if __name__ == "__main__":
    unittest.main()
