from io import BytesIO
from pypdf import PdfReader


MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 15
MAX_RESUME_CHARS = 30000


def extract_pdf_text(pdf_bytes: bytes) -> str:

    if not pdf_bytes:
        raise ValueError("Uploaded PDF is empty.")

    # Check PDF signature
    if b"%PDF-" not in pdf_bytes[:1024]:
        raise ValueError("Invalid PDF file.")

    try:
        reader = PdfReader(
            BytesIO(pdf_bytes),
            strict=False
        )

        # Reject password-protected PDFs
        if reader.is_encrypted:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        # Validate page count
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError(
                f"PDF cannot contain more than {MAX_PDF_PAGES} pages."
            )

        extracted_pages = []
        total_chars = 0

        for page in reader.pages:

            page_text = page.extract_text() or ""

            if page_text:
                remaining = MAX_RESUME_CHARS - total_chars

                if remaining <= 0:
                    break

                page_text = page_text[:remaining]

                extracted_pages.append(page_text)
                total_chars += len(page_text)

        resume_text = "\n\n".join(extracted_pages).strip()

        if len(resume_text) < 50:
            raise ValueError(
                "Could not extract enough text. "
                "The PDF may be scanned or image-based."
            )

        return resume_text

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read this PDF. Please upload a valid PDF."
        ) from error