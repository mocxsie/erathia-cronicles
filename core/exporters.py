from __future__ import annotations

from html import escape
from pathlib import Path


def export_markdown(path: str | Path, title: str, text: str, metadata: bool = True) -> None:
    header = f"---\ntitle: {title!r}\ngenerator: Crónica de Erathia\n---\n\n" if metadata else ""
    Path(path).write_text(header + f"# {title}\n\n" + text.strip() + "\n", encoding="utf-8")


def export_html(path: str | Path, title: str, text: str) -> None:
    body = "\n".join(f"<p>{escape(p)}</p>" for p in text.split("\n\n") if p.strip())
    doc = f"""<!doctype html><html lang="es"><meta charset="utf-8"><title>{escape(title)}</title>
<style>body{{max-width:760px;margin:4rem auto;padding:2rem;color:#2c2118;background:#efe2c4;font:1.15rem/1.8 Georgia,serif}}article{{padding:3rem;background:#f8efd9;border:1px solid #9a8056;box-shadow:0 6px 24px #604b3022}}h1{{text-align:center}}</style>
<article><h1>{escape(title)}</h1>{body}</article></html>"""
    Path(path).write_text(doc, encoding="utf-8")
