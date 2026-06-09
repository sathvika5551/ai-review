from flask import Flask, render_template, request
from review_ai import run_pylint, run_bandit, ai_review
from werkzeug.utils import secure_filename
import os
import tempfile
import re

UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), "review_ai_uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# =========================
# SCORE EXTRACTION
# =========================
def extract_score(report):
    match = re.search(r"([\d\.]+)/10", report)
    return float(match.group(1)) if match else 0


@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")


@app.route("/", methods=["POST"])
def review():

    pylint_report = ""
    bandit_report = ""
    ai_result = ""

    total_files = 0
    issues_found = 0
    security_warnings = 0
    scores = []

    files = request.files.getlist("file")

    if not files:
        return render_template("index.html")

    for uploaded_file in files:

        if uploaded_file.filename.endswith(".py"):

            filename = secure_filename(uploaded_file.filename)

            file_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )

            uploaded_file.save(file_path)

            total_files += 1

            # ================= PYLINT =================
            pylint_output = run_pylint(file_path)

            pylint_report += (
                f"\n{'=' * 50}\n"
                f"FILE: {filename}\n"
                f"{'=' * 50}\n"
                f"{pylint_output}\n"
            )

            # FIX: always append score (DO NOT skip 0)
            score = extract_score(pylint_output)
            scores.append(score)

            # FIX: issue count
            issues_found += len(re.findall(r"[A-Z]\d{4}", pylint_output))

            # ================= BANDIT =================
            bandit_output = run_bandit(file_path)

            bandit_report += (
                f"\n{'=' * 50}\n"
                f"FILE: {filename}\n"
                f"{'=' * 50}\n"
                f"{bandit_output}\n"
            )

            # FIX: security count
            security_warnings += len(re.findall(r"B\d{3}", bandit_output))

            # ================= AI REVIEW =================
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()

            ai_result += (
                f"\n{'=' * 50}\n"
                f"FILE: {filename}\n"
                f"{'=' * 50}\n"
                f"{ai_review(code)}\n"
            )

    # ================= FINAL SCORE =================
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    return render_template(
        "review.html",
        pylint_report=pylint_report,
        bandit_report=bandit_report,
        ai_result=ai_result,
        total_files=total_files,
        avg_score=avg_score,
        issues_found=issues_found,
        security_warnings=security_warnings
    )


if __name__ == "__main__":
    app.run(debug=True)