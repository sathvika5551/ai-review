from flask import Flask, render_template, request, send_file
from review_ai import run_pylint, run_bandit, ai_review
import os
import tempfile
import zipfile

UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), "review_ai_uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route("/", methods=["GET", "POST"])
def index():
    pylint_report = ""
    bandit_report = ""
    ai_result = ""
    uploaded_files = []

    if request.method == "POST":
        files = request.files.getlist("file")
        if files:
            for uploaded_file in files:
                if uploaded_file.filename.endswith(".py"):
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], uploaded_file.filename)
                    uploaded_file.save(file_path)
                    uploaded_files.append(file_path)

            # Run reports for all uploaded files
            pylint_report = ""
            bandit_report = ""
            ai_result = ""

            for file_path in uploaded_files:
                pylint_report += f"File: {os.path.basename(file_path)}\n"
                pylint_report += run_pylint(file_path) + "\n\n"

                bandit_report += f"File: {os.path.basename(file_path)}\n"
                bandit_report += run_bandit(file_path) + "\n\n"

                with open(file_path, "r", encoding="utf-8") as f:
                    code = f.read()
                ai_result += f"File: {os.path.basename(file_path)}\n"
                ai_result += ai_review(code) + "\n\n"

    return render_template(
        "index.html",
        pylint_report=pylint_report,
        bandit_report=bandit_report,
        ai_result=ai_result
    )

# Optional: Download reports as text file
@app.route("/download", methods=["POST"])
def download_report():
    report_path = os.path.join("uploads", "code_review_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(request.form.get("report", "No report found."))
    return send_file(report_path, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=False, use_reloader=False, port=5000)
