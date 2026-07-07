import os


def _load_weasyprint_html():
    try:
        from weasyprint import HTML
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PDF generation requires the 'weasyprint' package. "
            "Install the invoice environment dependencies before rendering PDFs."
        ) from exc

    return HTML


def _load_pdf_merger():
    try:
        from PyPDF2 import PdfMerger
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PDF merging requires the 'PyPDF2' package. "
            "Install the invoice environment dependencies before merging PDFs."
        ) from exc

    return PdfMerger


class PDFGenerator:
    @staticmethod
    def generate_pdf(html_content, output_path, merge_pdf_path=None):
        output_path = str(output_path)
        merge_pdf_path = str(merge_pdf_path) if merge_pdf_path else None
        HTML = _load_weasyprint_html()

        temp_path = output_path + ".temp"
        HTML(string=html_content).write_pdf(temp_path)

        if merge_pdf_path:
            PdfMerger = _load_pdf_merger()

            merger = PdfMerger()
            merger.append(temp_path)
            merger.append(merge_pdf_path)
            merger.write(output_path)
            merger.close()
            os.remove(temp_path)
        else:
            os.rename(temp_path, output_path)

    @staticmethod
    def merge_pdfs(pdf_paths, output_path):
        PdfMerger = _load_pdf_merger()

        merger = PdfMerger()
        for path in pdf_paths:
            merger.append(path)
        merger.write(output_path)
        merger.close()
