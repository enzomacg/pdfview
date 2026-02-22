from __future__ import annotations

import os
import shutil
from pathlib import Path
from uuid import uuid4

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from services import analyze_pdf, organize_path
from storage import Storage

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
ORGANIZED_DIR = BASE_DIR / "static" / "organized"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "app.db"
ALLOWED_EXTENSIONS = {"pdf"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ORGANIZED_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.getenv("APP_SECRET_KEY", "dev-secret-key")

APP_USERNAME = os.getenv("APP_USERNAME", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "admin123")
storage = Storage(DB_PATH)


def is_allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_authenticated() -> bool:
    return bool(session.get("authenticated"))


def summarize_filename(filename: str, max_len: int = 40) -> str:
    title = Path(filename).stem.replace("_", " ").replace("-", " ").strip()
    if len(title) <= max_len:
        return title
    return f"{title[: max_len - 1]}…"


def with_dashboard_fields(doc: dict) -> dict:
    ui_doc = dict(doc)
    ui_doc["title"] = summarize_filename(str(ui_doc.get("filename", "Documento")))
    ui_doc["preview_url"] = f"/{ui_doc['organized_path']}"
    return ui_doc


@app.route("/", methods=["GET", "POST"])
def intake():
    processed = []

    if request.method == "POST":
        files = request.files.getlist("pdf_files")
        if not files or all(f.filename == "" for f in files):
            flash("Debes seleccionar al menos un PDF.", "error")
            return redirect(url_for("intake"))

        batch_id = uuid4().hex[:12]
        for file_obj in files:
            if not file_obj.filename:
                continue

            safe_name = secure_filename(file_obj.filename)
            if not is_allowed(safe_name):
                processed.append({"filename": file_obj.filename, "error": "Formato no permitido"})
                continue

            upload_path = UPLOAD_DIR / f"{batch_id}-{safe_name}"
            file_obj.save(upload_path)

            analysis = analyze_pdf(upload_path)
            analysis.filename = safe_name
            target_path = organize_path(ORGANIZED_DIR, analysis)
            shutil.copy2(upload_path, target_path)

            rel_path = str(target_path.relative_to(BASE_DIR))
            storage.insert_document(batch_id=batch_id, analysis=analysis, organized_path=rel_path)

            processed.append(
                {
                    "filename": analysis.filename,
                    "title": summarize_filename(analysis.filename),
                    "year": analysis.year,
                    "doc_type": analysis.doc_type,
                    "source": analysis.source,
                    "readable": analysis.readable,
                    "organized_path": rel_path,
                    "notes": analysis.notes,
                }
            )

        if processed:
            flash(f"Lote {batch_id} procesado con {len(processed)} archivo(s).", "success")

    return render_template("intake.html", processed=processed)


@app.post("/login")
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    if username == APP_USERNAME and password == APP_PASSWORD:
        session["authenticated"] = True
        return redirect(url_for("dashboard"))

    flash("Credenciales inválidas", "error")
    return redirect(url_for("intake"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("intake"))


@app.get("/dashboard")
def dashboard():
    if not is_authenticated():
        return redirect(url_for("intake"))

    filter_year = request.args.get("year") or None
    filter_type = request.args.get("doc_type") or None

    docs = storage.list_documents_filtered(filter_year, filter_type)
    ui_docs = [with_dashboard_fields(doc) for doc in docs]
    summary = storage.summary()

    return render_template(
        "dashboard.html",
        results=ui_docs,
        summary=summary,
        filter_year=filter_year or "",
        filter_type=filter_type or "",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
