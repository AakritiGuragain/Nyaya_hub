import io
import pytest
import fitz
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from src.application.services.document_processor import DocumentProcessingService


@pytest.fixture
def processor():
    return DocumentProcessingService()


def test_extract_plain_text(processor):
    text = "यो एक परीक्षण हो।"
    result = processor.extract_text(text.encode("utf-8"), "contract.txt")
    assert result == text


def test_extract_docx(processor):
    import docx as docx_lib
    doc = docx_lib.Document()
    doc.add_paragraph("श्रम ऐन २०७४")
    doc.add_paragraph("Labor Act 2074")
    buf = io.BytesIO()
    doc.save(buf)
    result = processor.extract_text(buf.getvalue(), "test.docx")
    assert "श्रम ऐन २०७४" in result
    assert "Labor Act 2074" in result


def test_extract_docx_reads_table_cells(processor):
    import docx as docx_lib
    doc = docx_lib.Document()
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].paragraphs[0].add_run("Cell One")
    table.rows[0].cells[1].paragraphs[0].add_run("Cell Two")
    buf = io.BytesIO()
    doc.save(buf)
    result = processor.extract_text(buf.getvalue(), "table.docx")
    assert "Cell One" in result
    assert "Cell Two" in result


def test_empty_docx_raises(processor):
    import docx as docx_lib
    # python-docx adds one default empty paragraph to a new Document();
    # our extractor skips it because para.text.strip() == ""
    doc = docx_lib.Document()
    buf = io.BytesIO()
    doc.save(buf)
    with pytest.raises(ValueError, match="no text"):
        processor.extract_text(buf.getvalue(), "empty.docx")


def test_unsupported_extension_raises(processor):
    with pytest.raises(ValueError, match="Unsupported file type"):
        processor.extract_text(b"data", "contract.xls")


def test_file_too_large_raises(processor):
    large_bytes = b"x" * (20 * 1024 * 1024 + 1)
    with pytest.raises(ValueError, match="20MB"):
        processor.extract_text(large_bytes, "big.pdf")


_DEVANAGARI_FONT = "/System/Library/Fonts/Supplemental/DevanagariMT.ttc"

@pytest.mark.skipif(
    not Path(_DEVANAGARI_FONT).exists(),
    reason="DevanagariMT font not available on this system"
)
def test_extract_pdf_embedded_text(processor):
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "मुलुकी देवानी संहिता २०७४", fontfile=_DEVANAGARI_FONT, fontname="devmt")
    buf = io.BytesIO()
    doc.save(buf)
    result = processor.extract_text(buf.getvalue(), "test.pdf")
    assert "मुलुकी" in result


def test_extract_pdf_scanned_fallback(processor):
    import fitz
    # Empty page → get_text() returns "" → triggers OCR fallback
    doc = fitz.open()
    doc.new_page()
    buf = io.BytesIO()
    doc.save(buf)
    with patch.object(processor, "_ocr_image", return_value="OCR extracted text"):
        result = processor.extract_text(buf.getvalue(), "scanned.pdf")
    assert result == "OCR extracted text"


def test_extract_pdf_partial_page_failure(processor):
    import fitz
    # OCR raises on one page → warning logged, other pages returned
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Valid page text with enough content here to exceed threshold")
    doc.new_page()  # second empty page triggers OCR
    buf = io.BytesIO()
    doc.save(buf)
    with patch.object(processor, "_ocr_image", side_effect=Exception("Tesseract error")):
        result = processor.extract_text(buf.getvalue(), "partial.pdf")
    assert "Valid page text" in result


def test_extract_image_calls_ocr(processor):
    img = Image.new("RGB", (200, 100), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    with patch("pytesseract.image_to_string", return_value="नेपाल सरकार") as mock_ocr:
        result = processor.extract_text(buf.getvalue(), "doc.png")
    mock_ocr.assert_called_once()
    assert result == "नेपाल सरकार"


def test_extract_image_preprocesses_to_grayscale(processor):
    captured = {}
    def capture_image(image, **kwargs):
        captured["mode"] = image.mode
        return "text"
    img = Image.new("RGB", (200, 100), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    with patch("pytesseract.image_to_string", side_effect=capture_image):
        processor.extract_text(buf.getvalue(), "colour.jpg")
    assert captured["mode"] == "L"


def test_extract_image_empty_result_raises(processor):
    img = Image.new("RGB", (200, 100), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    with patch("pytesseract.image_to_string", return_value="   "):
        with pytest.raises(ValueError, match="No text could be extracted from image"):
            processor.extract_text(buf.getvalue(), "blank.png")


@pytest.mark.integration
def test_ocr_real_image_with_tesseract(processor):
    from PIL import ImageDraw
    img = Image.new("RGB", (400, 100), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((10, 10), "Nepal", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    result = processor.extract_text(buf.getvalue(), "real.png")
    assert len(result) > 0
