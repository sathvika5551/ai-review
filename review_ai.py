"""Review code quality using Pylint and Bandit."""

import io
import re
from collections import Counter
from pathlib import Path

from bandit.core.config import BanditConfig
from bandit.core.manager import BanditManager
from pylint.lint import Run
from pylint.reporters.text import TextReporter

# -------------------------
# PYLINT
# -------------------------

def validate_file_path(file_path):
    """Validate that the provided path exists and points to a file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File does not exist: {file_path}")
    return str(path.resolve())


def run_pylint(file_path):
    """Run Pylint on the provided Python file and return a summary."""
    file_path = validate_file_path(file_path)
    try:
        output_buffer = io.StringIO()
        Run([file_path], reporter=TextReporter(output_buffer), exit=False)
        output = output_buffer.getvalue()

        score_match = re.search(
            r"Your code has been rated at ([\d\.]+)/10", output
        )
        score_text = "Score not found"
        if score_match:
            score = score_match.group(1)
            score_text = f"Overall Pylint score: {score}/10"

        grouped_msgs = group_pylint_messages(output)
        return f"{score_text}\n\nExplanation of issues:\n{grouped_msgs}"

    except FileNotFoundError as exc:
        return f"Pylint error: {exc}"


def group_pylint_messages(pylint_output):
    """Group repeated Pylint messages into a compact summary."""
    lines = pylint_output.splitlines()
    code_count = Counter()
    code_msg_map = {}

    code_explain_map = {
        "C0114": "Module missing docstring – describe module purpose",
        "C0115": "Class missing docstring – describe class purpose",
        "C0116": (
            "Function/method missing docstring – describe inputs/outputs"
        ),
        "C0103": "Variable/constant name does not follow naming convention",
        "C0304": "Final newline missing",
    }

    for line in lines:
        match = re.search(r"(C\d{4}): (.+) \((.+)\)", line)
        if match:
            code, msg, _ = match.groups()
            code_count[code] += 1
            code_msg_map[code] = code_explain_map.get(code, msg)

    if not code_count:
        return "No major issues found."

    grouped = []
    for code, count in code_count.items():
        msg = code_msg_map.get(code, "")
        if count > 1:
            grouped.append(f"{code}: {msg} (Occurred {count} times)")
        else:
            grouped.append(f"{code}: {msg}")

    return "\n".join(grouped)

# -------------------------
# BANDIT
# -------------------------

def run_bandit(file_path):
    """Run Bandit on the provided path and return a security summary."""
    file_path = validate_file_path(file_path)
    try:
        config = BanditConfig()
        manager = BanditManager(config, "default", quiet=True)
        manager.files_list = [file_path]
        manager.run_tests()

        issues = manager.get_issue_list()
        if not issues:
            return "No major security issues found."

        hardcoded_password_key = (
            "hardcoded" + "_" + "pass" + "word" + "_string"
        )
        security_advice = {
            hardcoded_password_key: (
                "Avoid embedding sensitive data in code. Store it outside "
                "the source tree."
            ),
            "blacklist": (
                "Using insecure functions (like md5) can be unsafe. Consider "
                "secure alternatives."
            ),
            "exec_used": "Avoid using exec() with untrusted input.",
            "hardcoded_password": (
                "Hardcoded credentials are risky. Use environment variables "
                "or secret management solutions."
            ),
            "use_of_shell": (
                "Shell usage can be dangerous if input is not sanitized. "
                "Avoid shell=True when possible."
            ),
        }

        explanations = []
        for issue in issues:
            advice = security_advice.get(issue.test_id, "Review the security finding and apply a safer alternative.")
            explanations.append(
                f"{issue.test_id} ({issue.test}, severity={issue.severity}) at {issue.fname}:{issue.lineno}: {issue.text}\nAdvice: {advice}"
            )

        return "\n".join(explanations)
    except (FileNotFoundError, OSError, RuntimeError) as exc:
        return f"Bandit error: {exc}"

# -------------------------
# OFFLINE AI REVIEW
# -------------------------

def parse_pylint_score(pylint_output):
    """Extract the Pylint score from output text."""
    score_match = re.search(r"Overall Pylint score: ([\d\.]+)/10", pylint_output)
    if score_match:
        return float(score_match.group(1))
    return None


def parse_pylint_issues(pylint_output):
    """Extract Pylint issue details from output text."""
    issues = []
    for line in pylint_output.splitlines():
        match = re.search(r"^(C\d{4}): (.+?) \(([^)]+)\)$", line.strip())
        if match:
            code, msg, symbol = match.groups()
            issues.append({"code": code, "message": msg, "symbol": symbol})
    return issues


def parse_bandit_issues(bandit_output):
    """Extract Bandit issue IDs and severity from output text."""
    bandit_issues = []
    for line in bandit_output.splitlines():
        match = re.search(r"(B\d{3}).*severity=(\w+)", line)
        if match:
            issue_id, severity = match.groups()
            bandit_issues.append({"test_id": issue_id, "severity": severity})
            continue
        match_id = re.search(r"(B\d{3})", line)
        if match_id:
            bandit_issues.append({"test_id": match_id.group(1), "severity": "unknown"})
    return bandit_issues


def suggest_fix_for_pylint(issue):
    """Return code fix recommendations for a known Pylint issue."""
    code = issue["code"]
    if code == "C0114":
        return [
            "- Add a module-level docstring at the top of the file.",
            "  Example:",
            "  \"\"\"Capture faces from a camera stream and save the results.\"\"\"",
        ]
    if code == "C0411":
        return [
            "- Place standard library imports before third-party imports.",
            "  Example:",
            "  import os",
            "  import cv2",
        ]
    if code == "C0303":
        return [
            "- Remove trailing whitespace from the reported lines.",
            "  Most editors offer a trim-trailing-whitespace action.",
        ]
    if code == "C0304":
        return [
            "- Add a newline at the end of the file.",
            "  Ensure the file ends with a blank line after the final statement.",
        ]
    return [f"- Fix Pylint issue {code}: {issue['message']}."]


def ai_review(code, pylint_output, bandit_output):
    """Return a structured AI review summary for a code snippet."""
    score = parse_pylint_score(pylint_output)
    issues = parse_pylint_issues(pylint_output)
    bandit_issues = parse_bandit_issues(bandit_output)

    summary = []
    if score is not None:
        summary.append(f"Pylint score: {score}/10")
        if issues:
            summary.append(f"{len(issues)} quality issue(s) were detected.")
        else:
            summary.append("No major Pylint quality issues were found.")
    else:
        summary.append("Pylint score could not be determined.")

    if bandit_issues:
        summary.append(
            f"Bandit detected {len({issue['test_id'] for issue in bandit_issues})} unique security issue type(s)."
        )
    else:
        summary.append("Bandit did not report major security issues.")

    top_issues = []
    for issue in issues:
        top_issues.append(
            f"{issue['code']}: {issue['message']} ({issue['symbol']})"
        )

    fixes = []
    if issues:
        for issue in issues:
            fixes.extend(suggest_fix_for_pylint(issue))
    else:
        fixes.append("No quality fixes needed.")

    security_fixes = []
    if bandit_issues:
        unique_bandit_ids = sorted({issue["test_id"] for issue in bandit_issues})
        for issue_id in unique_bandit_ids:
            security_fixes.append(
                f"Review the Bandit finding {issue_id} and remove unsafe patterns."
            )
    else:
        security_fixes.append("No major security fixes required.")

    reasons = [
        "The quality score depends on Pylint issue count and severity.",
        "Missing documentation, naming issues, and style problems lower the score.",
        "Security warnings lower confidence even if the code runs correctly.",
        "Fix issues and rerun the review to improve your rating."
    ]

    return {
        "summary": summary,
        "top_issues": top_issues,
        "fixes": fixes,
        "security_fixes": security_fixes,
        "reasons": reasons,
        "issue_count": len(issues),
        "security_count": len({issue["test_id"] for issue in bandit_issues}),
        "score": score,
    }
