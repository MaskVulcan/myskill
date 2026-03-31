from document_processing_pipeline.cli import build_parser, _COMMANDS


def test_build_parser_all_commands():
    parser = build_parser()
    expected_commands = {
        "doctor", "ingest", "normalize", "derive-text", "transform-blocks",
        "translate-blocks", "merge-translations", "reconcile",
        "assemble-markdown", "assemble-html", "assemble-docx", "assemble-pdf",
        "overlay-pdf", "side-by-side-pdf",
    }
    assert expected_commands == set(_COMMANDS.keys())


def test_transform_blocks_operation_choices():
    parser = build_parser()
    args = parser.parse_args(["transform-blocks", "--run-dir", "/tmp/run", "--operation", "zh-punct-to-en"])
    assert args.command == "transform-blocks"
    assert args.operation == "zh-punct-to-en"


def test_overlay_pdf_args():
    parser = build_parser()
    args = parser.parse_args(["overlay-pdf", "--run-dir", "/tmp/run", "--source-pdf", "input.pdf", "--font-path", "/usr/share/fonts/f.ttc"])
    assert args.command == "overlay-pdf"
    assert args.source_pdf == "input.pdf"
    assert args.font_path == "/usr/share/fonts/f.ttc"


def test_side_by_side_pdf_args():
    parser = build_parser()
    args = parser.parse_args(["side-by-side-pdf", "--run-dir", "/tmp/run", "--source-pdf", "input.pdf", "--gap", "20.0"])
    assert args.command == "side-by-side-pdf"
    assert args.source_pdf == "input.pdf"
    assert args.gap == 20.0


def test_side_by_side_pdf_default_gap():
    parser = build_parser()
    args = parser.parse_args(["side-by-side-pdf", "--run-dir", "/tmp/run"])
    assert args.gap == 16.0
