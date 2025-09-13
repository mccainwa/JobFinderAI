from __future__ import annotations

import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from typing import Any, Dict

import yaml


CONFIG_PATH = os.path.join("config.yaml")


def load_config() -> Dict[str, Any]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def read_resume_text(path: str) -> str:
    # Prefer system pdftotext if available
    try:
        if shutil.which("pdftotext") and os.path.exists(path):
            out_txt = path + ".txt"
            subprocess.run(["pdftotext", path, out_txt], check=True)
            if os.path.exists(out_txt):
                with open(out_txt, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read()
    except Exception:
        pass

    # Sidecar .txt fallback
    sidecar = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(sidecar):
        try:
            with open(sidecar, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception:
            pass

    # Lightweight PyPDF2 fallback if available
    try:
        import PyPDF2  # type: ignore

        text_parts = []
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                try:
                    text_parts.append(page.extract_text() or "")
                except Exception:
                    continue
        return "\n".join(text_parts)
    except Exception:
        pass

    return ""


def safe_filename(company: str, role: str, ext: str) -> str:
    base = f"{company}_{role}".strip()
    base = re.sub(r"[^\w\-\s]+", "", base)
    base = re.sub(r"\s+", "_", base)
    # Use timezone-aware UTC to avoid deprecation warnings
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    ext = ext if ext.startswith(".") else f".{ext}"
    return f"{base}_{date}{ext}"


def load_envfile(dotenv_path: str = ".env") -> None:
    if not os.path.exists(dotenv_path):
        return
    try:
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    os.environ.setdefault(key.strip(), val.strip())
    except Exception:
        # best-effort; ignore errors
        pass
