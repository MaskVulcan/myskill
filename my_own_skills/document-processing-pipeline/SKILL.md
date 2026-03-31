---
name: document-processing-pipeline
description: Use when you need to ingest PDF, Word, HTML, text, or similar documents into stable structured artifacts for translation, summarization, simplification, or rebuild into PDF, DOCX, HTML, or Markdown. Also use for PDF manipulation (merge, split, rotate, watermark, form fill, OCR), DOCX creation/editing, PPTX creation/editing, and XLSX creation/editing.
---

# Document Processing Pipeline

## Overview

Run a script-first document workflow that produces two artifacts:

- `rich_ir.json` for structure-preserving rebuilds
- `clean_text.md` plus `clean_blocks.jsonl` for block-scoped transforms such as translation or simplification

Use deterministic scripts for ingestion, normalization, projection, reconciliation, and export. Only use model-backed steps when the task actually requires OCR enhancement or semantic rewriting.

This skill also integrates PDF, DOCX, PPTX, and XLSX processing capabilities — see the dedicated sections below for direct file manipulation outside the pipeline workflow.

## Trigger Boundary

Use this skill when the human partner asks to:

- read or parse `pdf`, `docx`, `doc`, `html`, `txt`, `pptx`, `xlsx`, or related files
- extract standard text from a document without losing structural traceability
- translate, summarize, simplify, or rewrite document content
- rebuild results into `pdf`, `docx`, `html`, or `markdown`
- manipulate PDFs (merge, split, rotate, watermark, encrypt, OCR, form fill, extract images)
- create or edit Word documents (`.docx`)
- create or edit PowerPoint presentations (`.pptx`)
- create or edit Excel spreadsheets (`.xlsx`)
- replace Chinese punctuation with English punctuation in translated text

Do not use this skill for one-off shell conversions when no stable intermediate representation is needed AND no document file manipulation is involved.

## Workflow

1. Run capability detection first.
   - Command:
     ```bash
     docpipe doctor
     ```
   - Python package gaps are auto-bootstrapped by default at runtime.
2. Ingest the source document into `rich_ir.json`.
   - Command:
     ```bash
     docpipe ingest path/to/input.docx --run-dir work/run
     ```
   - Force a specific backend with `--backend`:
     ```bash
     docpipe ingest path/to/input.pdf --run-dir work/run --backend mineru
     ```
   - Supported input formats: `.pdf`, `.docx`, `.doc`, `.odt`, `.rtf`, `.html`, `.htm`, `.txt`, `.md`, `.rst`, `.csv`, `.json`, `.xml`, `.eml`
3. Derive deterministic transform artifacts.
   - Command:
     ```bash
     docpipe derive-text --run-dir work/run
     ```
4. Perform the content transformation.
   - Built-in deterministic copy:
     ```bash
     docpipe transform-blocks --run-dir work/run --operation copy
     ```
   - Available operations: `copy`, `uppercase`, `lowercase`, `prefix`, `zh-punct-to-en`
   - Chinese → English punctuation replacement (post-translation cleanup):
     ```bash
     docpipe transform-blocks --run-dir work/run --operation zh-punct-to-en
     ```
   - For HTTP-first block translation:
     ```bash
     docpipe translate-blocks --run-dir work/run --source-lang en --target-lang zh-CN
     ```
   - If `translation_status.json` reports `needs_codex_fallback`, translate only the rows in `pending_codex_fallback.jsonl` in the current Codex conversation and write `codex_fallback_blocks.jsonl`.
   - Merge HTTP results and Codex fallback results:
     ```bash
     docpipe merge-translations --run-dir work/run
     ```
   - For other transformations such as summarization, generate `transformed_blocks.jsonl` with the same `block_id` values.
5. Reconcile transformed blocks back into structural IR.
   - Command:
     ```bash
     docpipe reconcile --run-dir work/run
     ```
6. Assemble the final output.
   - Markdown:
     ```bash
     docpipe assemble-markdown --run-dir work/run
     ```
   - HTML:
     ```bash
     docpipe assemble-html --run-dir work/run
     ```
   - DOCX:
     ```bash
     docpipe assemble-docx --run-dir work/run
     ```
   - PDF:
     ```bash
     docpipe assemble-pdf --run-dir work/run
     ```
   - Layout-preserving PDF overlay (translated text over original layout):
     ```bash
     docpipe overlay-pdf --run-dir work/run --source-pdf path/to/input.pdf
     ```
   - Side-by-side PDF (original left, translated right):
     ```bash
     docpipe side-by-side-pdf --run-dir work/run --source-pdf path/to/input.pdf
     ```

## Backend Selection

Read [backend-selection.md](./references/backend-selection.md) when backend choice matters.

Default policy:

- `pdf` -> prefer `MinerU`, fall back to `Unstructured` when you want a Python-only path
- `docx`, `doc`, `odt`, `rtf` -> `Unstructured` (macOS uses `textutil` as local fallback)
- `html`, `txt`, and similar -> prefer `Unstructured`
- if preferred libraries are unavailable -> fall back to deterministic local parsers where possible
- use `OpenDataLoader-PDF` only when explicitly chosen or when deterministic coordinate-rich extraction is worth the Java dependency
- if a required Python package is missing -> first attempt `python -m pip install ...`, then retry, then fall back or fail clearly
- use `Stirling-PDF` only as an optional sidecar for conversion or post-processing

## Output Contract

Always expect these core artifacts:

- `manifest.json`
- `rich_ir.json`
- `clean_text.md`
- `clean_blocks.jsonl`
- `transform_manifest.json`
- for HTTP-first translation runs:
  - `translated_blocks.jsonl`
  - `pending_codex_fallback.jsonl`
  - `translation_status.json`
- after Codex fallback merge:
  - `transformed_blocks.jsonl`

After reconciliation:

- `rich_ir.transformed.json`

After assembly:

- `output.md`, `output.html`, `output.docx`, or `output.pdf`
- for layout-preserving PDF translation: `output.overlay.pdf`
- for side-by-side comparison: `output.side_by_side.pdf`

Read [ir-contract.md](./references/ir-contract.md) for the canonical schema.

## Determinism Rules

- Never let a model rewrite the entire document in one free-form pass.
- Keep all transforms block-scoped with stable `block_id` values.
- Rebuild outputs from IR, not directly from model prose.
- For translation, prefer deterministic HTTP translation first and only hand failed blocks to the current Codex conversation through `pending_codex_fallback.jsonl`.
- Preserve formula-like blocks, code snippets, and protected technical terms rather than forcing them through generic translation.
- For figure-heavy PDFs where layout matters, prefer `overlay-pdf` and leave unstable regions untranslated in the source PDF.
- Record capability gaps before attempting heavyweight backends.
- Auto-install only applies to Python packages. System dependencies such as Java, Tesseract, and LibreOffice are still explicit prerequisites.

## Auto Install Control

- Default: missing Python packages are auto-installed on first use.
- Disable for a process: set `DOCUMENT_PROCESSING_PIPELINE_AUTO_INSTALL=0`.

## Installation

```bash
pip install -e path/to/skills/document-processing-pipeline
```

After installation the `docpipe` command is available globally. You can also invoke via `python -m document_processing_pipeline`.

> Legacy: `python3 scripts/pipeline.py <command>` still works for local use without installation.

---

## PDF Processing

For tasks that manipulate PDFs directly (outside the pipeline workflow), use Python libraries and CLI tools.

### Quick Reference

| Task | Best Tool | Example |
|------|-----------|---------|
| Merge PDFs | pypdf | `writer.add_page(page)` |
| Split PDFs | pypdf | One page per file |
| Extract text | pdfplumber | `page.extract_text()` |
| Extract tables | pdfplumber | `page.extract_tables()` |
| Create PDFs | reportlab | Canvas or Platypus |
| CLI merge | qpdf | `qpdf --empty --pages ...` |
| OCR scanned PDFs | pytesseract | Convert to image first |
| Fill PDF forms | pypdf or pdf-lib | See forms section below |

### Read / Extract Text

```python
from pypdf import PdfReader

reader = PdfReader("document.pdf")
for page in reader.pages:
    print(page.extract_text())
```

```python
import pdfplumber

with pdfplumber.open("document.pdf") as pdf:
    for page in pdf.pages:
        print(page.extract_text())
        tables = page.extract_tables()  # structured tables
```

### Merge / Split

```python
from pypdf import PdfWriter, PdfReader

# Merge
writer = PdfWriter()
for pdf_file in ["doc1.pdf", "doc2.pdf"]:
    for page in PdfReader(pdf_file).pages:
        writer.add_page(page)
with open("merged.pdf", "wb") as f:
    writer.write(f)

# Split
reader = PdfReader("input.pdf")
for i, page in enumerate(reader.pages):
    w = PdfWriter()
    w.add_page(page)
    with open(f"page_{i+1}.pdf", "wb") as f:
        w.write(f)
```

### Rotate / Watermark / Encrypt

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter()

# Rotate
page = reader.pages[0]
page.rotate(90)
writer.add_page(page)

# Watermark
watermark = PdfReader("watermark.pdf").pages[0]
for page in reader.pages:
    page.merge_page(watermark)
    writer.add_page(page)

# Encrypt
writer.encrypt("userpass", "ownerpass")
with open("output.pdf", "wb") as f:
    writer.write(f)
```

### Create PDFs with reportlab

```python
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

doc = SimpleDocTemplate("report.pdf", pagesize=letter)
styles = getSampleStyleSheet()
story = [
    Paragraph("Report Title", styles['Title']),
    Spacer(1, 12),
    Paragraph("Body text here. " * 20, styles['Normal']),
]
doc.build(story)
```

**IMPORTANT**: Never use Unicode subscript/superscript characters (₀₁₂₃₄₅₆₇₈₉) in reportlab PDFs — they render as black boxes. Use `<sub>` / `<super>` tags in Paragraph objects instead:
```python
Paragraph("H<sub>2</sub>O and x<super>2</super>", styles['Normal'])
```

### OCR Scanned PDFs

```python
import pytesseract
from pdf2image import convert_from_path

images = convert_from_path('scanned.pdf')
for i, image in enumerate(images):
    print(pytesseract.image_to_string(image))
```

### CLI Tools

```bash
# qpdf: merge, split, encrypt
qpdf --empty --pages file1.pdf file2.pdf -- merged.pdf
qpdf input.pdf --pages . 1-5 -- extract.pdf
qpdf --password=secret --decrypt encrypted.pdf decrypted.pdf

# pdftotext: extract text
pdftotext -layout input.pdf output.txt

# pdfimages: extract images
pdfimages -j input.pdf output_prefix
```

### PDF Forms

For fillable PDF forms, check fields first:
```python
from pypdf import PdfReader
reader = PdfReader("form.pdf")
fields = reader.get_fields()
for name, field in fields.items():
    print(f"{name}: {field.get('/V', '')}")
```

For advanced form filling (non-fillable PDFs), use the annotation approach with bounding-box coordinates — see [pdf-forms.md](./references/pdf-forms.md) if available.

---

## DOCX Processing

### Quick Reference

| Task | Approach |
|------|----------|
| Read/analyze content | `pandoc` or unpack for raw XML |
| Create new document | Use `docx-js` (npm) or `python-docx` |
| Edit existing document | Unpack → edit XML → repack |
| Convert .doc to .docx | `textutil -convert docx doc.doc` (macOS) or LibreOffice |

### Reading Content

```bash
# Text extraction with tracked changes
pandoc --track-changes=all document.docx -o output.md
```

### Create with python-docx

```python
from docx import Document

doc = Document()
doc.add_heading('Report Title', level=1)
doc.add_paragraph('Body text here.')
doc.add_heading('Section', level=2)
doc.add_paragraph('More content.')
doc.save('output.docx')
```

### Create with docx-js (JavaScript, richer formatting)

```javascript
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        HeadingLevel, AlignmentType, PageBreak } = require('docx');

const doc = new Document({
  sections: [{
    properties: {
      page: { size: { width: 12240, height: 15840 } }  // US Letter in DXA
    },
    children: [
      new Paragraph({ heading: HeadingLevel.HEADING_1,
        children: [new TextRun("Title")] }),
      new Paragraph({ children: [new TextRun("Body text")] }),
    ]
  }]
});
Packer.toBuffer(doc).then(buf => require('fs').writeFileSync("doc.docx", buf));
```

Key docx-js rules:
- Set page size explicitly (defaults to A4)
- Never use `\n` — use separate Paragraph elements
- Never use Unicode bullets — use `LevelFormat.BULLET` numbering config
- Tables need dual widths: `columnWidths` on table AND `width` on each cell
- Always use `WidthType.DXA` (not PERCENTAGE — breaks in Google Docs)

### Edit Existing DOCX (XML approach)

For precise edits with tracked changes:

1. **Unpack**: Extract ZIP to XML
2. **Edit**: Modify `word/document.xml` directly
3. **Repack**: ZIP back into `.docx`

Tracked change markup:
```xml
<w:del w:id="1" w:author="Claude" w:date="2025-01-01T00:00:00Z">
  <w:r><w:delText>old text</w:delText></w:r>
</w:del>
<w:ins w:id="2" w:author="Claude" w:date="2025-01-01T00:00:00Z">
  <w:r><w:t>new text</w:t></w:r>
</w:ins>
```

---

## PPTX Processing

### Quick Reference

| Task | Approach |
|------|----------|
| Read/analyze content | `python -m markitdown presentation.pptx` |
| Edit from template | Unpack → manipulate slides → edit → repack |
| Create from scratch | Use `pptxgenjs` (npm) |

### Reading Content

```bash
python -m markitdown presentation.pptx
```

### Creating with pptxgenjs

```javascript
const pptxgen = require('pptxgenjs');
let pres = new pptxgen();

let slide = pres.addSlide();
slide.addText('Title', { x: 1, y: 0.5, w: 8, h: 1, fontSize: 36, bold: true });
slide.addText('Body text', { x: 1, y: 2, w: 8, h: 3, fontSize: 16 });

pres.writeFile({ fileName: 'output.pptx' });
```

### Design Tips

- Pick a bold, content-informed color palette — don't default to generic blue
- Every slide needs a visual element (image, chart, icon, or shape)
- Vary layouts: two-column, icon+text rows, stat callouts, timeline flows
- Font pairing: interesting header font + clean body font (not just Arial everywhere)
- Never repeat the same layout for every slide

---

## XLSX Processing

### Quick Reference

| Task | Tool |
|------|------|
| Data analysis | pandas |
| Formulas & formatting | openpyxl |
| Formula recalculation | LibreOffice via `scripts/recalc.py` |

### Read with pandas

```python
import pandas as pd
df = pd.read_excel('file.xlsx')
df.head()
df.describe()
```

### Create / Edit with openpyxl

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

wb = Workbook()
ws = wb.active
ws['A1'] = 'Revenue'
ws['A1'].font = Font(bold=True)
ws['B1'] = 100000
ws['B2'] = '=SUM(B1:B1)'  # Always use formulas, not hardcoded values
wb.save('output.xlsx')
```

**CRITICAL**: Always use Excel formulas instead of calculating values in Python and hardcoding them. The spreadsheet must remain dynamic.

### Financial Model Color Standards

- **Blue text** (0,0,255): Hardcoded inputs
- **Black text** (0,0,0): All formulas
- **Green text** (0,128,0): Links from other worksheets
- **Yellow background** (255,255,0): Key assumptions

---

## References

- [backend-selection.md](./references/backend-selection.md)
- [examples.md](./references/examples.md)
- [ir-contract.md](./references/ir-contract.md)
