from pathlib import Path

from document_processing_pipeline import doctor


def test_doctor_reports_local_pdf_checkout_capability(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        doctor,
        "_detect_local_checkouts",
        lambda root=None: {
            "opendataloader_pdf_checkout": str(tmp_path / "opendataloader-pdf"),
            "mineru_checkout": None,
        },
    )
    monkeypatch.setattr(doctor, "_module_available", lambda name: False)
    monkeypatch.setattr(doctor, "_backend_runtime_support", lambda packages, binaries, local_checkouts: {"odl_pdf": True, "mineru": False})

    capabilities = doctor.summarize_capabilities({})

    assert capabilities["local_checkouts"]["opendataloader_pdf_checkout"] == str(tmp_path / "opendataloader-pdf")
    assert capabilities["features"]["pdf_ingest"] is True


def test_doctor_reports_python_only_environment():
    capabilities = doctor.summarize_capabilities({})
    assert "python" in capabilities["available"]
    assert "missing" in capabilities


def test_doctor_reports_auto_install_policy(monkeypatch):
    monkeypatch.setenv("DOCUMENT_PROCESSING_PIPELINE_AUTO_INSTALL", "1")
    capabilities = doctor.summarize_capabilities({})
    assert capabilities["bootstrap"]["auto_install_python_packages"] is True


def test_doctor_reports_manual_user_installs(monkeypatch):
    monkeypatch.setattr(doctor, "_module_available", lambda name: False)
    monkeypatch.setattr(
        doctor,
        "_detect_local_checkouts",
        lambda root=None: {
            "opendataloader_pdf_checkout": None,
            "mineru_checkout": None,
        },
    )
    monkeypatch.setattr(doctor, "_backend_runtime_support", lambda packages, binaries, local_checkouts: {"odl_pdf": False, "mineru": False})
    paths = {
        ("textutil",): "/usr/bin/textutil",
    }
    monkeypatch.setattr(doctor, "_binary_path", lambda candidates: paths.get(tuple(candidates)))

    capabilities = doctor.summarize_capabilities({})

    assert capabilities["manual_install"]["owner"] == "user"
    assert "java" in capabilities["manual_install"]["system_dependencies"]
