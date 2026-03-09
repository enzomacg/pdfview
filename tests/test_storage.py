from pathlib import Path

from services import DocumentAnalysis
from storage import Storage


def test_storage_insert_and_filter(tmp_path: Path):
    db = tmp_path / "app.db"
    storage = Storage(db)

    analysis = DocumentAnalysis(
        filename="demo.pdf",
        sha256="abc",
        valid_pdf_signature=True,
        readable=True,
        pages=1,
        year="2024",
        doc_type="agua",
        source="Empresa de agua",
        has_amount=True,
        notes=["ok"],
    )

    storage.insert_document("batch01", analysis, "static/organized/2024/agua/demo.pdf")

    all_docs = storage.list_documents()
    filtered = storage.list_documents_filtered("2024", "agua")

    assert len(all_docs) == 1
    assert len(filtered) == 1
    assert filtered[0]["filename"] == "demo.pdf"
