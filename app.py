import re
import os
import tempfile
from flask import Flask, render_template, request
from review_ai import run_pylint, run_bandit, ai_review
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), "review_ai_uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config.from_mapping(
    SECRET_KEY=os.environ.get("SECRET_KEY", "change-this-secret"),
    UPLOAD_FOLDER=UPLOAD_FOLDER,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    ALLOWED_EXTENSIONS={"py"},
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SECURE=True,
    PREFERRED_URL_SCHEME="https",
)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]
    )


@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(error):
    return render_template(
        "review.html",
        pylint_report="",
        bandit_report="",
        file_results=[],
        report_payload={"summary": {}, "files": []},
        total_files=0,
        avg_score=0.0,
        issues_found=0,
        security_warnings=0,
        error_message="Uploaded file is too large. Maximum size is 2 MB.",
    ), 413


@app.route("/", methods=["GET", "POST"])
def index():

    if request.method == "POST":

        pylint_report = ""
        bandit_report = ""
        file_results = []
        total_files = 0
        total_score = 0.0
        issues_found = 0
        security_warnings = 0

        error_message = ""
        files = request.files.getlist("file")

        for uploaded_file in files:
            if not uploaded_file or uploaded_file.filename == "":
                error_message = "No file selected for upload."
                continue

            filename = secure_filename(uploaded_file.filename)
            if not allowed_file(filename):
                error_message = (
                    f"Invalid file type for {filename}. Only .py files are allowed."
                )
                continue

            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

            try:
                uploaded_file.save(file_path)
            except OSError as exc:
                error_message = f"Could not save {filename}: {exc}."
                continue

            total_files += 1

            try:
                pylint_text = run_pylint(file_path)
                pylint_report += f"\n===== {filename} =====\n" + pylint_text + "\n"

                bandit_text = run_bandit(file_path)
                bandit_report += f"\n===== {filename} =====\n" + bandit_text + "\n"

                score_match = re.search(
                    r"Overall Pylint score: ([\d\.]+)/10", pylint_text
                )
                if score_match:
                    total_score += float(score_match.group(1))

                issues_found += len(
                    re.findall(r"^C\d{4}:", pylint_text, re.MULTILINE)
                )
                security_warnings += len(
                    re.findall(r"\bB\d{3}\b", bandit_text)
                )

                with open(file_path, "r", encoding="utf-8") as f:
                    code = f.read()

                ai_data = ai_review(code, pylint_text, bandit_text)
                file_results.append({
                    "filename": filename,
                    "pylint_report": pylint_text,
                    "bandit_report": bandit_text,
                    **ai_data,
                })
            finally:
                try:
                    os.remove(file_path)
                except OSError:
                    pass

        avg_score = (
            total_score / total_files if total_files else 0.0
        )

        report_payload = {
            "summary": {
                "total_files": total_files,
                "avg_score": round(avg_score, 2),
                "issues_found": issues_found,
                "security_warnings": security_warnings,
            },
            "files": file_results,
        }

        return render_template(
            "review.html",
            pylint_report=pylint_report,
            bandit_report=bandit_report,
            file_results=file_results,
            report_payload=report_payload,
            total_files=total_files,
            avg_score=round(avg_score, 2),
            issues_found=issues_found,
            security_warnings=security_warnings,
            error_message=error_message,
        )

    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)