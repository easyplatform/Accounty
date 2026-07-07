from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from src.helper.register import get_config_value, register_config
from src.schema.invoice import InvoiceTemplate


class TemplateManager:
    def __init__(self):
        self.template_dir = self._resolve_template_dir()
        self.env = Environment(loader=FileSystemLoader(self.template_dir))

    def render_pdf(
        self,
        invoice: InvoiceTemplate,
        output_path: str | Path,
        merge_pdf_path: str | Path | None = None,
    ) -> Path:
        if not isinstance(invoice, InvoiceTemplate):
            raise TypeError("invoice must be an InvoiceTemplate instance")

        from src.invoice_renderer.pdf_generator import PDFGenerator

        html_content = self._render_html(invoice)
        output = Path(output_path)
        PDFGenerator.generate_pdf(
            html_content=html_content,
            output_path=str(output),
            merge_pdf_path=str(merge_pdf_path) if merge_pdf_path else None,
        )
        return output

    def _render_html(self, invoice: InvoiceTemplate) -> str:
        self._ensure_template_exists(invoice.template_filename)
        template = self.env.get_template(invoice.template_filename)
        return template.render(invoice.model_dump(mode="json"))

    def _ensure_template_exists(self, template_name: str) -> None:
        if not (self.template_dir / template_name).is_file():
            available_templates = ", ".join(self._available_templates())
            raise ValueError(
                f"Unknown invoice template '{template_name}'. "
                f"Template folder: {self.template_dir}. "
                f"Available templates: {available_templates}"
            )

    def _resolve_template_dir(self) -> Path:
        try:
            configured_template_dir = get_config_value("INVOICE_TEMPLATE_FOLDER")
        except RuntimeError:
            register_config()
            configured_template_dir = get_config_value("INVOICE_TEMPLATE_FOLDER")

        template_path = Path(configured_template_dir or "templates/invoice")
        if template_path.is_absolute():
            return template_path

        project_root = Path(__file__).resolve().parents[2]
        return project_root / template_path

    def _available_templates(self) -> list[str]:
        return sorted(f.name for f in self.template_dir.iterdir() if f.suffix == ".html")
