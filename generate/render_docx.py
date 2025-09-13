from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Optional

from docx import Document
from docx.shared import Pt
from jinja2 import Environment, FileSystemLoader, select_autoescape

from core.utils import safe_filename


def _render_text_from_template(template_path: str, context: dict) -> str:
    env = Environment(
        loader=FileSystemLoader(os.path.dirname(template_path) or "."),
        autoescape=select_autoescape(enabled_extensions=(".j2",)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template(os.path.basename(template_path))
    return template.render(**context)


def render_cover_docx(
    cover_text: str,
    out_dir: str,
    company: str,
    role: str,
    template_path: Optional[str] = None,
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    filename = safe_filename(company, role, ".docx")
    out_path = os.path.join(out_dir, filename)

    document = Document()

    styles = document.styles
    if styles and styles["Normal"]:
        styles["Normal"].font.name = "Calibri"
        styles["Normal"].font.size = Pt(11)

    if template_path and os.path.exists(template_path):
        # Use timezone-aware UTC to avoid deprecation warnings
        date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
        text = _render_text_from_template(
            template_path,
            {
                "date": date_str,
                "company": company,
                "role": role,
                "body": cover_text,
            },
        )
    else:
        text = cover_text

    for line in text.splitlines():
        document.add_paragraph(line)

    document.save(out_path)
    return out_path
