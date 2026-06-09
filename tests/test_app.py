import io
import os
import json
from app import app
from review_ai import ai_review


def test_index_get():
    app.config["TESTING"] = True
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        assert b"CodeInsight AI" in response.data


def test_upload_invalid_extension():
    app.config["TESTING"] = True
    with app.test_client() as client:
        data = {
            "file": (io.BytesIO(b"print('hello')"), "script.txt"),
        }
        response = client.post(
            "/",
            data=data,
            content_type="multipart/form-data",
        )
        assert response.status_code == 200
        assert b"Invalid file type" in response.data


def test_upload_too_large_file():
    app.config["TESTING"] = True
    with app.test_client() as client:
        data = {
            "file": (
                io.BytesIO(b"a" * (2 * 1024 * 1024 + 1)),
                "large.py",
            )
        }
        response = client.post(
            "/",
            data=data,
            content_type="multipart/form-data",
        )
        assert response.status_code == 413
        assert b"Uploaded file is too large" in response.data


def test_upload_python_file():
    app.config["TESTING"] = True
    with app.test_client() as client:
        data = {
            "file": (
                io.BytesIO(b'"""Test module."""\nprint("hello")\n'),
                "sample.py",
            )
        }
        response = client.post(
            "/",
            data=data,
            content_type="multipart/form-data",
        )
        assert response.status_code == 200
        assert b"Files Reviewed" in response.data
        assert b"Download JSON Report" in response.data
        assert b"AI Suggestions" in response.data

def test_temp_file_cleanup():
    app.config["TESTING"] = True
    sample_path = os.path.join(app.config["UPLOAD_FOLDER"], "sample.py")
    with app.test_client() as client:
        data = {
            "file": (
                io.BytesIO(b'"""Cleanup test."""\nprint("hi")\n'),
                "sample.py",
            )
        }
        client.post(
            "/",
            data=data,
            content_type="multipart/form-data",
        )
    assert not os.path.exists(sample_path)


def test_ai_review_structure():
    pylint_output = "Overall Pylint score: 9.50/10\nC0114: Missing module docstring (missing-module-docstring)"
    bandit_output = "B101: Use of assert detected. severity=LOW"
    result = ai_review("print('test')", pylint_output, bandit_output)
    assert isinstance(result, dict)
    assert result["score"] == 9.5
    assert "summary" in result
    assert "fixes" in result
    assert "security_fixes" in result
