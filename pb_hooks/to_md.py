#!/usr/bin/env python3
# VELESSTROY 1.9.73 — документ для помощника → текст (Markdown). Word/Excel/PowerPoint/PDF — через MarkItDown (Microsoft); запасной путь: PDF — pdftotext, txt/md — как есть.
import sys, os, subprocess
p = sys.argv[1]; ext = os.path.splitext(sys.argv[2] if len(sys.argv) > 2 else p)[1].lower()
if ext in (".txt", ".md", ".csv"):
    sys.stdout.write(open(p, encoding="utf-8", errors="replace").read()); sys.exit(0)
try:
    from markitdown import MarkItDown
    src = p
    if ext and not p.lower().endswith(ext):   # MarkItDown смотрит на расширение
        src = p + ext
        try: os.symlink(p, src)
        except FileExistsError: pass
    try: sys.stdout.write(MarkItDown(enable_plugins=False).convert(src).text_content or "")
    finally:
        if src != p:
            try: os.remove(src)
            except OSError: pass
    sys.exit(0)
except ImportError:
    pass
if ext == ".pdf":
    sys.stdout.write(subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True, timeout=120).stdout); sys.exit(0)
sys.stderr.write("MarkItDown не установлен на сервере — Word/Excel/PowerPoint не читаются (обновите: bash install.sh)"); sys.exit(3)
