"""Stage 1a: lint of the rules the skill teaches (SKILL.md and references/).

It checks XML blocks and tables, not prose: prose may legitimately name a
forbidden form in order to forbid it. Run on any tree with
    python3 tests/release/test_rules_lint.py --root <tree>
"""
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

FENCE_RE = re.compile(r"^```xml[^\n]*\n(.*?)^```", re.S | re.M)
FLOW_NODE_RE = re.compile(
    r"<bpmn:(startEvent|endEvent|intermediateCatchEvent|intermediateThrowEvent|boundaryEvent|"
    r"task|userTask|serviceTask|sendTask|receiveTask|scriptTask|businessRuleTask|manualTask|callActivity|"
    r"subProcess|transaction|adHocSubProcess|exclusiveGateway|parallelGateway|inclusiveGateway|"
    r"eventBasedGateway|complexGateway|sequenceFlow)\b"
)
ARTIFACT_RE = re.compile(r"<bpmn:(textAnnotation|association)\b")
SCOPE_END_RE = re.compile(r"</bpmn:(process|subProcess|transaction|adHocSubProcess)>")
NEGATION_RE = re.compile(r"\b(not|never|no)\b|\bне\b|\bнет\b|без|вместо|запрещ", re.I)


def rule_files(root):
    yield root / "SKILL.md"
    yield from sorted((root / "references").rglob("*.md"))


def xml_blocks(root):
    for path in rule_files(root):
        text = path.read_text(encoding="utf-8")
        for match in FENCE_RE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            yield path.relative_to(root), line, match.group(1)


def table_rows(root):
    for path in rule_files(root):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("|"):
                yield path.relative_to(root), number, line


def lint(root):
    problems = []
    for rel, line, block in xml_blocks(root):
        where = f"{rel}:{line}"
        for tag in re.findall(r"<bpmn:process\b[^>]*>", block):
            if 'isExecutable="true"' in tag and "camunda:historyTimeToLive=" not in tag:
                problems.append(f"{where}: executable process without camunda:historyTimeToLive")
        for body in re.findall(r"<bpmn:conditionExpression\b[^>]*>(.*?)</bpmn:conditionExpression>", block, re.S):
            if body.strip().startswith("="):
                problems.append(f"{where}: FEEL-style condition {body.strip()[:30]!r}")
        if re.search(r"\scamunda:calledElement=", block):
            problems.append(f"{where}: camunda:calledElement attribute")
        if re.search(r"\sinputCollection=", block):
            problems.append(f"{where}: inputCollection attribute")
        seen_artifact = False
        for token in re.finditer(f"{ARTIFACT_RE.pattern}|{FLOW_NODE_RE.pattern}|{SCOPE_END_RE.pattern}", block):
            text = token.group(0)
            if SCOPE_END_RE.match(text):
                seen_artifact = False
            elif ARTIFACT_RE.match(text):
                seen_artifact = True
            elif seen_artifact:
                problems.append(f"{where}: {text} after textAnnotation/association")
                break
    for rel, number, row in table_rows(root):
        where = f"{rel}:{number}"
        for forbidden in (r"camunda:calledElement(?![A-Za-z])", r"inputCollection"):
            for hit in re.finditer(forbidden, row):
                before = row[max(0, hit.start() - 40):hit.start()]
                if not NEGATION_RE.search(before):
                    problems.append(f"{where}: table names {hit.group(0)} without forbidding it")
        if "callActivity" in row and re.search(r"calledElement", row) is None and re.search(r"обязат|mandatory|required|has", row, re.I):
            problems.append(f"{where}: callActivity requirement without calledElement")
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    check5 = next((r for r in skill.splitlines() if re.match(r"\|\s*5\s*\|", r)), "")
    for needed in ("camunda:historyTimeToLive", "camunda:collection"):
        if needed not in check5:
            problems.append(f"SKILL.md: Check 5 row does not name {needed}")
    step5 = skill.split("### Step 5", 1)[-1].split("### Step 6", 1)[0]
    if "historyTimeToLive" not in step5:
        problems.append("SKILL.md: Step 5 mandatory elements do not name historyTimeToLive")
    return problems


class RulesLintTests(unittest.TestCase):
    def test_rules_lint_passes(self):
        problems = lint(REPO_ROOT)
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--root":
        found = lint(Path(sys.argv[2]).resolve())
        print("\n".join(found) or "no problems")
        sys.exit(1 if found else 0)
    unittest.main()
