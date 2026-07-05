import io
import logging
from pathlib import Path

import docx as docx_lib
import fitz
import pytesseract
from PIL import Image, ImageEnhance

logger = logging.getLogger(__name__)


class DocumentProcessingService:
    SUPPORTED_EXTENSIONS = {
        ".txt", ".pdf", ".docx", ".doc",
        ".png", ".jpg", ".jpeg", ".tiff", ".bmp"
    }
    MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
    OCR_THRESHOLD = 20  # chars per PDF page below which OCR is triggered

    def extract_text(self, file_bytes: bytes, filename: str) -> str:
        if len(file_bytes) > self.MAX_FILE_SIZE:
            raise ValueError("File exceeds 20MB limit")
        ext = Path(filename).suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")
        if ext == ".txt":
            return file_bytes.decode("utf-8").strip()
        if ext == ".pdf":
            return self._extract_from_pdf(file_bytes)
        if ext in {".docx", ".doc"}:
            return self._extract_from_docx(file_bytes)
        return self._extract_from_image(file_bytes)

    def _extract_from_docx(self, file_bytes: bytes) -> str:
        document = docx_lib.Document(io.BytesIO(file_bytes))
        texts = []
        for para in document.paragraphs:
            if para.text.strip():
                texts.append(para.text)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if para.text.strip():
                            texts.append(para.text)
        result = "\n".join(texts).strip()
        if not result:
            raise ValueError("DOCX document contains no text")
        return result

    def _extract_from_pdf(self, file_bytes: bytes) -> str:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            pages_text = []
            for page_num, page in enumerate(doc):
                text = page.get_text()
                if len(text.strip()) < self.OCR_THRESHOLD:
                    try:
                        pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                        img = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
                        text = self._ocr_image(img)
                    except Exception as exc:
                        logger.warning("OCR failed for page %d: %s", page_num, exc)
                        text = ""
                pages_text.append(text)
        result = "\n".join(pages_text).strip()
        if not result:
            raise ValueError("No text could be extracted from PDF")
        return result

    def _extract_from_image(self, file_bytes: bytes) -> str:
        image = Image.open(io.BytesIO(file_bytes)).convert("L")
        image = ImageEnhance.Contrast(image).enhance(1.5)
        result = self._ocr_image(image).strip()
        if not result:
            raise ValueError("No text could be extracted from image")
        return result

    def _ocr_image(self, image: Image.Image) -> str:
        return pytesseract.image_to_string(
            image, lang="nep+eng", config="--oem 3 --psm 6"
        ).strip()
