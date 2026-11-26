# PDF build scripts

Scripts that generated the planning PDFs in `docs/` (Portuguese). Requires `reportlab` (Python 3.9: `pip install "reportlab<4.3"`).

```bash
python3 docs/build/build_pdf.py out.pdf          # agent structure (latest: v3.2)
python3 docs/build/build_alerts_pdf.py out.pdf   # WhatsApp alerts proposal
```
Logos are referenced from the Astoundz site at build time where used.
