from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

TYPE_RULES = {
    "luz": ["electricidad", "energía", "energia", "edelnor", "enel", "luz"],
    "agua": ["agua", "acueducto", "saneamiento", "aguas"],
    "gas": ["gas natural", "metrogas", "gas"],
    "internet": ["internet", "fibra", "banda ancha", "movistar", "claro"],
    "telefono": ["teléfono", "telefono", "llamadas", "plan móvil", "plan movil"],
    "transferencia": ["transferencia", "abono", "depósito", "deposito", "banco", "swift", "comprobante"],
    "arriendo": ["arriendo", "alquiler", "renta mensual"],
}

SOURCE_RULES = {
    "Banco": ["banco", "santander", "bbva", "itau", "scotiabank"],
    "Empresa eléctrica": ["electricidad", "energía", "energia", "enel"],
    "Empresa de agua": ["agua", "acueducto"],
    "Empresa de telecomunicaciones": ["movistar", "claro", "entel", "internet", "fibra"],
}

YEAR_REGEX = re.compile(r"\b(20\d{2}|19\d{2})\b")
AMOUNT_REGEX = re.compile(r"\b(?:\$|usd|eur|clp)?\s?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?\b", re.IGNORECASE)


@dataclass
class DocumentAnalysis:
    filename: str
    sha256: str
    valid_pdf_signature: bool
    readable: bool
    pages: int
    year: str
    doc_type: str
    source: str
    has_amount: bool
    notes: list[str]


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_pdf_signature_valid(path: Path) -> bool:
    with path.open("rb") as f:
        return f.read(5) == b"%PDF-"


def read_pdf_text(path: Path) -> tuple[str, int]:
    try:
        from pypdf import PdfReader
    except ModuleNotFoundError as exc:
        raise RuntimeError("pypdf no está instalado. Instala dependencias para habilitar lectura de PDFs.") from exc

    reader = PdfReader(str(path))
    pages = len(reader.pages)
    text_parts = []
    for page in reader.pages:
        text_parts.append(page.extract_text() or "")
    return "\n".join(text_parts), pages


def detect_year(text: str) -> str:
    years = YEAR_REGEX.findall(text)
    if not years:
        return "sin-anio"
    return max(years)


def detect_type(text: str) -> str:
    normalized = text.lower()
    for t_name, keywords in TYPE_RULES.items():
        if any(keyword in normalized for keyword in keywords):
            return t_name
    return "otros"


def detect_source(text: str) -> str:
    normalized = text.lower()
    for source, keywords in SOURCE_RULES.items():
        if any(keyword in normalized for keyword in keywords):
            return source
    return "Fuente no identificada"


def _friendly_read_error(exc: Exception) -> str:
    message = str(exc)
    lowered = message.lower()
    if "cryptography" in lowered and "aes" in lowered:
        return (
            "No se pudo leer el PDF cifrado con AES porque falta la dependencia "
            "cryptography. Instala o actualiza con: pip install cryptography>=3.1"
        )
    return f"No se pudo leer el PDF: {message}"


def analyze_pdf(path: Path) -> DocumentAnalysis:
    notes: list[str] = []
    signature_ok = is_pdf_signature_valid(path)
    if not signature_ok:
        notes.append("Firma PDF inválida.")

    readable = True
    text = ""
    pages = 0

    try:
        text, pages = read_pdf_text(path)
    except Exception as exc:  # noqa: BLE001
        readable = False
        notes.append(_friendly_read_error(exc))

    has_amount = bool(AMOUNT_REGEX.search(text)) if readable else False
    if readable and not has_amount:
        notes.append("No se detectaron montos en el documento.")

    year = detect_year(text) if readable else "sin-anio"
    doc_type = detect_type(text) if readable else "otros"
    source = detect_source(text) if readable else "Fuente no identificada"

    return DocumentAnalysis(
        filename=path.name,
        sha256=file_hash(path),
        valid_pdf_signature=signature_ok,
        readable=readable,
        pages=pages,
        year=year,
        doc_type=doc_type,
        source=source,
        has_amount=has_amount,
        notes=notes,
    )


def organize_path(base_dir: Path, analysis: DocumentAnalysis) -> Path:
    target_dir = base_dir / analysis.year / analysis.doc_type
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir / analysis.filename
