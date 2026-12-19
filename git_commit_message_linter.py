"""Git commit message linter.

Checks commit messages against Conventional Commits style and common
good practice: type prefix, subject length, imperative mood hints,
blank line before the body, and body line wrapping.
"""
import re
from dataclasses import dataclass, field

TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test",
         "build", "ci", "chore", "revert"}
HEADER_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9\-_/]+)\))?(?P<breaking>!)?: "
    r"(?P<subject>.+)$")
PAST_TENSE_HINTS = ("added", "fixed", "changed", "updated", "removed",
                    "created", "deleted", "improved")


@dataclass
class LintResult:
    message: str
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    parsed: dict = field(default_factory=dict)

    @property
    def ok(self):
        return not self.errors

    @property
    def score(self):
        return max(0, 100 - 25 * len(self.errors) - 10 * len(self.warnings))


def lint(message):
    result = LintResult(message)
    lines = message.strip("\n").split("\n")
    header = lines[0] if lines else ""
    match = HEADER_RE.match(header)
    if not match:
        result.errors.append(
            "Header must look like 'type(scope): subject' "
            f"(types: {', '.join(sorted(TYPES))}).")
    else:
        result.parsed = {k: v for k, v in match.groupdict().items() if v}
        if match.group("type") not in TYPES:
            result.errors.append(f"Unknown type '{match.group('type')}'.")
        subject = match.group("subject")
        if subject[0].isupper():
            result.warnings.append("Subject should start lowercase.")
        if subject.endswith("."):
            result.warnings.append("Subject should not end with a period.")
        first_word = subject.split()[0].lower()
        if first_word in PAST_TENSE_HINTS:
            result.warnings.append(
                f"Use imperative mood: '{first_word}' -> base verb form.")
    if len(header) > 72:
        result.errors.append(f"Header is {len(header)} chars (max 72).")
    elif len(header) > 50:
        result.warnings.append(f"Header is {len(header)} chars; aim <= 50.")
    if len(lines) > 1 and lines[1].strip():
        result.errors.append("Leave a blank line between header and body.")
    for line in lines[2:]:
        if len(line) > 72 and not line.startswith(("http", "BREAKING")):
            result.warnings.append(f"Body line over 72 chars: {line[:40]}...")
            break
    return result


def format_result(result):
    status = "PASS" if result.ok else "FAIL"
    lines = [f"[{status}] score {result.score}/100  {result.message.splitlines()[0]}"]
    lines += [f"  ERROR: {e}" for e in result.errors]
    lines += [f"  warn:  {w}" for w in result.warnings]
    if result.parsed:
        lines.append(f"  parsed: {result.parsed}")
    return "\n".join(lines)


def lint_many(messages):
    results = [lint(m) for m in messages]
    passed = sum(1 for r in results if r.ok)
    return results, passed


if __name__ == "__main__":
    samples = [
        "feat(auth): add login with email and password\n\n"
        "Adds session cookies and a logout route.",
        "Fixed the bug.",
        "fix(parser): handle empty input files without crashing the "
        "whole import pipeline",
        "docs: update README install steps",
        "random commit message here",
    ]
    results, passed = lint_many(samples)
    for result in results:
        print(format_result(result))
    print(f"{passed}/{len(samples)} messages passed.")
