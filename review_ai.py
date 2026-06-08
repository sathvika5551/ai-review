import subprocess
import sys
import re
from collections import Counter

PYTHON_EXECUTABLE = sys.executable

# -------------------------
# PYLINT
# -------------------------
def run_pylint(file_path):
    try:
        result = subprocess.run(
            [PYTHON_EXECUTABLE, "-m", "pylint", file_path],
            capture_output=True,
            text=True,
        )
        output = result.stdout

        # Extract score
        score_match = re.search(r"Your code has been rated at ([\d\.]+)/10", output)
        score_text = f"Score not found"
        if score_match:
            score = score_match.group(1)
            score_text = f"Overall Pylint score: {score}/10"

        # Parse and group messages
        grouped_msgs = group_pylint_messages(output)

        return f"{score_text}\n\nExplanation of issues:\n{grouped_msgs}"

    except Exception as e:
        return f"Pylint error: {e}"


def group_pylint_messages(pylint_output):
    """
    Group repeated Pylint messages for readability.
    """
    lines = pylint_output.splitlines()
    code_count = Counter()
    code_msg_map = {}

    code_explain_map = {
        "C0114": "Module missing docstring – describe module purpose",
        "C0115": "Class missing docstring – describe class purpose",
        "C0116": "Function/method missing docstring – describe inputs/outputs",
        "C0103": "Variable/constant name does not follow naming convention",
        "C0304": "Final newline missing",
        # Add more as needed
    }

    for line in lines:
        match = re.search(r"(C\d{4}): (.+) \((.+)\)", line)
        if match:
            code, msg, symbol = match.groups()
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
    try:
        result = subprocess.run(
            [PYTHON_EXECUTABLE, "-m", "bandit", "-r", file_path],
            capture_output=True,
            text=True,
        )
        output = result.stdout
        explanation = parse_bandit_output(output)
        return explanation
    except Exception as e:
        return f"Bandit error: {e}"


def parse_bandit_output(bandit_output):
    explanations = []
    security_advice = {
        "hardcoded_password_string": "Avoid hardcoded passwords. Use environment variables or secret managers.",
        "blacklist": "Using insecure functions (like md5) can be unsafe. Consider secure alternatives.",
        "exec_used": "Avoid using exec() with untrusted input.",
    }
    lines = bandit_output.splitlines()
    for line in lines:
        match = re.search(r"\[([A-Z0-9]+):([^\]]+)\] (.+)", line)
        if match:
            code, symbol, msg = match.groups()
            advice = security_advice.get(symbol, "")
            explanations.append(f"{code} ({symbol}): {msg}\nAdvice: {advice}")

    if not explanations:
        return "No major security issues found."

    return "\n".join(explanations)

# -------------------------
# OFFLINE AI REVIEW
# -------------------------
def ai_review(code):
    review = (
        "- Static analysis completed using Pylint and Bandit.\n"
        "- Review code manually for logic errors.\n"
        "- Improve variable naming and add docstrings.\n"
        "- Avoid hardcoded secrets and passwords.\n"
        "- Consider writing unit tests for critical functions."
    )
    return review
