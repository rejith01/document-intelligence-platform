from pathlib import Path
import re

from PyPDF2 import PdfReader


class PDFTextExtractionService:
    def extract_text_from_path(self, path: Path) -> str:
        if not path.exists():
            raise RuntimeError(f"File not found: {path}")

        try:
            reader = PdfReader(str(path))
            pages_text: list[str] = []

            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)

            raw_text = "\n".join(pages_text)
            normalized = self._normalize_text(raw_text)

            if not normalized.strip():
                raise RuntimeError("Extracted PDF text is empty")

            return normalized

        except Exception as exc:
            raise RuntimeError(f"PDF extraction failed: {exc}") from exc

    @staticmethod
    def _normalize_text(text: str) -> str:
        text = text.strip()
        text = re.sub(r"\s+", " ", text)
        return text