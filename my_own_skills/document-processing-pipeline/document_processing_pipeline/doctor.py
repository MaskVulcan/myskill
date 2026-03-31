from __future__ import annotations

import importlib
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

from document_processing_pipeline import bootstrap as dependency_bootstrap
from document_processing_pipeline.bootstrap import _module_available, temporary_sys_path, workspace_root


PACKAGE_CHECKS = {
    "unstructured": "unstructured",
    "opendataloader_pdf": "opendataloader_pdf",
    "mineru": "mineru",
    "deep_translator": "deep_translator",
    "jinja2": "jinja2",
    "python_docx": "docx",
    "weasyprint": "weasyprint",
}


BINARY_CHECKS = {
    "java": ["java"],
    "textutil": ["textutil"],
    "libreoffice": ["libreoffice"],
    "tesseract": ["tesseract"],
    "pdftotext": ["pdftotext"],
}


def _binary_path(candidates: list[str]) -> str | None:
    for candidate in candidates:
        path = shutil.which(candidate)
        if path:
            return path
    return None


def _check_stirling(url: str, timeout: float) -> bool:
    try:
        with urlopen(url, timeout=timeout) as response:
            return 200 <= response.status < 500
    except (URLError, ValueError):
        return False


def _java_runtime_available(java_path: str | None) -> bool:
    if not java_path:
        return False
    try:
        result = subprocess.run([java_path, "-version"], capture_output=True, text=True, check=False)
    except OSError:
        return False
    return result.returncode == 0


def _module_from_checkout_available(module_name: str, checkout_path: Path | None) -> bool:
    if checkout_path is None or not checkout_path.exists():
        return False
    try:
        with temporary_sys_path(checkout_path):
            importlib.import_module(module_name)
    except Exception:
        return False
    return True


def _detect_local_checkouts(root: Path | None = None) -> dict[str, str | None]:
    base = root or workspace_root()
    odl_checkout = base / "opendataloader-pdf"
    mineru_checkout = base / "MinerU"
    return {
        "opendataloader_pdf_checkout": str(odl_checkout) if odl_checkout.exists() else None,
        "mineru_checkout": str(mineru_checkout) if mineru_checkout.exists() else None,
    }


def _backend_runtime_support(
    packages: dict[str, bool],
    binaries: dict[str, str | None],
    local_checkouts: dict[str, str | None],
) -> dict[str, bool]:
    odl_checkout = local_checkouts.get("opendataloader_pdf_checkout")
    mineru_checkout = local_checkouts.get("mineru_checkout")
    odl_importable = packages["opendataloader_pdf"] or _module_from_checkout_available(
        "opendataloader_pdf",
        Path(odl_checkout) / "python" / "opendataloader-pdf" / "src" if odl_checkout else None,
    )
    mineru_importable = packages["mineru"] or _module_from_checkout_available(
        "mineru.cli.common",
        Path(mineru_checkout) if mineru_checkout else None,
    )
    return {
        "odl_pdf": binaries["java"] is not None and odl_importable,
        "mineru": mineru_importable,
    }


def _manual_install_requirements(
    binaries: dict[str, str | None],
    packages: dict[str, bool],
    backends: dict[str, bool],
) -> dict[str, object]:
    system_dependencies = sorted(label for label, path in binaries.items() if path is None)
    blocking_notes: list[str] = []
    if not backends.get("odl_pdf", False) and binaries.get("java") is None:
        blocking_notes.append("OpenDataLoader-PDF is optional and requires a working Java runtime if you choose that backend.")
    if not packages.get("python_docx", False) and binaries.get("textutil") is None:
        blocking_notes.append("DOCX export can fall back to python-docx if installed automatically, but no system DOCX helper is available.")
    return {
        "owner": "user",
        "system_dependencies": system_dependencies,
        "notes": blocking_notes,
    }


def summarize_capabilities(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or {}
    available = ["python"]
    missing: list[str] = []

    packages: dict[str, bool] = {}
    for label, module_name in PACKAGE_CHECKS.items():
        installed = _module_available(module_name)
        packages[label] = installed
        if installed:
            available.append(label)
        else:
            missing.append(label)

    binaries: dict[str, str | None] = {}
    for label, candidates in BINARY_CHECKS.items():
        path = _binary_path(candidates)
        if label == "java" and not _java_runtime_available(path):
            path = None
        binaries[label] = path
        if path:
            available.append(label)
        else:
            missing.append(label)

    stirling_url = config.get("stirling_url")
    stirling_available = False
    if stirling_url:
        stirling_available = _check_stirling(stirling_url, float(config.get("stirling_timeout", 2.0)))
        if stirling_available:
            available.append("stirling")
        else:
            missing.append("stirling")

    local_checkouts = _detect_local_checkouts()
    backends = _backend_runtime_support(packages, binaries, local_checkouts)
    manual_install = _manual_install_requirements(binaries, packages, backends)

    features = {
        "multi_format_ingest": packages["unstructured"] or binaries["textutil"] is not None,
        "pdf_ingest": any(backends.values()),
        "docx_ingest": packages["unstructured"] or binaries["textutil"] is not None,
        "html_export": True,
        "docx_export": packages["python_docx"] or binaries["textutil"] is not None,
        # Always True: weasyprint/stirling give high-fidelity output, but the
        # built-in basic PDF writer is always available as a last resort.
        "pdf_export": True,
    }

    return {
        "available": sorted(set(available)),
        "missing": sorted(set(missing)),
        "packages": packages,
        "binaries": binaries,
        "services": {"stirling": {"url": stirling_url, "available": stirling_available}},
        "bootstrap": dependency_bootstrap.bootstrap_policy(),
        "manual_install": manual_install,
        "local_checkouts": local_checkouts,
        "backends": backends,
        "features": features,
    }


def capabilities_as_json(config: dict[str, Any] | None = None) -> str:
    return json.dumps(summarize_capabilities(config), ensure_ascii=False, indent=2)
