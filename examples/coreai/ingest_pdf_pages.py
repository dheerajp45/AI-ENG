# Example 1: Read a digital PDF page by page with pypdf.
# The PDF is built here in code, so the example needs no sample
# file and no internet. Each page becomes one record with the
# source name, the title, the page number and the raw text.
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader


def escape(text: str) -> str:
    # Brackets and backslashes mean something inside a PDF string.
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def make_pdf(title: str, pages: list[list[str]]) -> bytes:
    # Build a very small PDF by hand. A PDF made by a word
    # processor has the same parts: objects, pages, a font, text
    # streams and an index at the end of the file.
    objects: list[bytes] = []  # object 1 sits at index 0

    def add(body: str) -> int:
        objects.append(body.encode("latin-1"))
        return len(objects)  # the object's number

    catalog = add("")  # filled in at the end
    pages_obj = add("")  # filled in at the end
    font = add(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )
    kids = []
    for lines in pages:
        # Each line is a text command at a fixed spot on the page.
        # The PDF stores no headings, paragraphs or footers: only
        # text drawn at positions.
        ops = ["BT"]
        y = 742
        for line in lines:
            # Tm puts each line at a fixed spot on the page.
            pos = f"1 0 0 1 72 {y} Tm"
            ops.append(f"/F1 11 Tf {pos} ({escape(line)}) Tj")
            y -= 18
        ops.append("ET")
        stream = "\n".join(ops).encode("latin-1")
        content = add(
            f"<< /Length {len(stream)} >>\nstream\n"
            + stream.decode("latin-1")
            + "\nendstream"
        )
        page = add(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font} 0 R >> >> "
            f"/Contents {content} 0 R >>"
        )
        kids.append(page)
    info = add(f"<< /Title ({escape(title)}) >>")
    objects[catalog - 1] = (
        f"<< /Type /Catalog /Pages {pages_obj} 0 R >>".encode()
    )
    kids_refs = " ".join(f"{k} 0 R" for k in kids)
    objects[pages_obj - 1] = (
        f"<< /Type /Pages /Kids [{kids_refs}] /Count {len(kids)} >>"
    ).encode()

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog} 0 R "
        f"/Info {info} 0 R >>\nstartxref\n{xref_at}\n%%EOF\n"
    ).encode()
    return bytes(out)


def read_pages(pdf_path: Path) -> list[dict]:
    # pypdf opens the file and gives us the pages one by one.
    reader = PdfReader(pdf_path)
    # The title lives in the document info, not in the page text.
    title = reader.metadata.title or ""
    records = []
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        records.append(
            {
                "source": pdf_path.name,
                "title": title,
                "page": number,
                "text": text,
                "words": len(text.split()),
            }
        )
    return records


SAMPLE_PAGES = [
    [
        "ACME Help Center",
        "Return Policy",
        "Most items can be returned within 30 days.",
        "Items must be in their original packaging.",
        "Open boxes are fine, but the return ship-",
        "ping label must be attached.",
        "Page 1 of 2",
    ],
    [
        "ACME Help Center",
        "Damaged items",
        "Report damage within 48 hours of delivery.",
        "Attach a photo of the item and the box.",
        "Page 2 of 2",
    ],
]

# Write the PDF into a temporary folder, then read it back.
with TemporaryDirectory() as tmp:
    pdf_path = Path(tmp) / "handbook.pdf"
    pdf_path.write_bytes(make_pdf("Return Policy", SAMPLE_PAGES))
    records = read_pages(pdf_path)

print("file:", pdf_path.name)
print("title from metadata:", records[0]["title"])
print("pages found:", len(records))
for rec in records:
    print()
    print(f"--- page {rec['page']} ({rec['words']} words) ---")
    print("source:", rec["source"])
    for line in rec["text"].splitlines():
        print("|", line)
