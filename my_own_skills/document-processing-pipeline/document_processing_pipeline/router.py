from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Any


PDF_HINT_KEYS = {"prefer_mineru", "ocr_required", "contains_formulas", "complex_tables", "multi_column"}


def infer_mime_type(source_path: str, mime_type: str | None = None) -> str | None:
    if mime_type:
        return mime_type
    guessed, _ = mimetypes.guess_type(source_path)
    return guessed


def _capability(capabilities: dict[str, Any], name: str) -> bool:
    if not capabilities:
        return False
    if name in set(capabilities.get("available", [])):
        return True
    if name in capabilities.get("packages", {}):
        return bool(capabilities["packages"][name])
    if name in capabilities.get("binaries", {}):
        return bool(capabilities["binaries"][name])
    if name in capabilities.get("features", {}):
        return bool(capabilities["features"][name])
    return False


def _checkout_available(capabilities: dict[str, Any], name: str) -> bool:
    local_checkouts = capabilities.get("local_checkouts", {})
    if name == "odl_pdf":
        return bool(local_checkouts.get("opendataloader_pdf_checkout"))
    if name == "mineru":
        return bool(local_checkouts.get("mineru_checkout"))
    return False


def _pdf_backend_available(capabilities: dict[str, Any], backend: str) -> bool:
    backend_support = capabilities.get("backends", {})
    if backend in backend_support:
        return bool(backend_support[backend])
    if backend == "odl_pdf":
        return _capability(capabilities, "opendataloader_pdf") or _checkout_available(capabilities, backend)
    if backend == "mineru":
        return _capability(capabilities, "mineru") or _checkout_available(capabilities, backend)
    return False


def choose_backend(
    source_path: str,
    mime_type: str | None = None,
    hints: dict[str, Any] | None = None,
    capabilities: dict[str, Any] | None = None,
) -> str:
    hints = hints or {}
    capabilities = capabilities or {}

    preferred = hints.get("backend")
    if preferred:
        return str(preferred)

    suffix = Path(source_path).suffix.lower()
    inferred_mime = infer_mime_type(source_path, mime_type) or ""

    if suffix == ".pdf" or inferred_mime == "application/pdf":
        if any(hints.get(key) for key in PDF_HINT_KEYS):
            # When PDF-specific hints are present, strongly prefer MinerU.
            if _pdf_backend_available(capabilities, "mineru"):
                return "mineru"
        if _pdf_backend_available(capabilities, "mineru"):
            return "mineru"
        return "unstructured"

    office_suffixes = {".docx", ".doc", ".odt", ".rtf"}
    web_suffixes = {".html", ".htm", ".xhtml", ".webarchive"}
    text_suffixes = {".txt", ".md", ".rst", ".csv", ".json", ".xml", ".eml"}

    if suffix in office_suffixes or "wordprocessingml" in inferred_mime:
        return "unstructured"
    if suffix in web_suffixes or inferred_mime.startswith("text/html"):
        return "unstructured"
    if suffix in text_suffixes or inferred_mime.startswith("text/"):
        return "unstructured"

    return "unstructured"
