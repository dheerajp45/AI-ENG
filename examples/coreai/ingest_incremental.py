# Example 4: An ingestion pipeline that only reprocesses changed
# files. A small SQLite database keeps a fingerprint (SHA-256
# hash) of every file. A file whose hash did not change is
# skipped. A file that fails is logged, and the run carries on.
import hashlib
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    status TEXT NOT NULL,
    chunks INTEGER NOT NULL,
    error TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
    path TEXT NOT NULL,
    chunk_no INTEGER NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (path, chunk_no)
);
"""


def file_hash(path: Path) -> str:
    # Read the file in 64 KB blocks so big files use little memory.
    # (hashlib.file_digest is handy here, but needs Python 3.11.)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_file(path: Path) -> list[str]:
    # Real code would call pypdf, Docling or Unstructured here.
    # For this demo, each paragraph of a UTF-8 text file becomes
    # one chunk.
    text = path.read_text(encoding="utf-8")
    chunks = [part.strip() for part in text.split("\n\n")]
    chunks = [part for part in chunks if part]
    if not chunks:
        raise ValueError("no text found")
    return chunks


def plural(count: int) -> str:
    return f"{count} chunk" if count == 1 else f"{count} chunks"


def ingest(conn: sqlite3.Connection, docs: Path) -> None:
    # Look at every .txt file in a fixed order.
    for path in sorted(docs.glob("*.txt")):
        name = path.name
        digest = file_hash(path)
        row = conn.execute(
            "SELECT sha256, status FROM documents WHERE path = ?",
            (name,),
        ).fetchone()
        # Same hash as last time? Then there is nothing to do.
        if row and row["sha256"] == digest:
            if row["status"] == "ok":
                print(f"skip     {name} (unchanged)")
            else:
                print(f"skip     {name} (unchanged, failed before)")
            continue
        try:
            chunks = parse_file(path)
        except (OSError, ValueError) as exc:
            # Log what went wrong and remember it, so the next run
            # can skip this file until its content changes.
            message = f"{type(exc).__name__}: {exc}"
            with conn:  # one transaction: all or nothing
                conn.execute(
                    "DELETE FROM chunks WHERE path = ?", (name,)
                )
                conn.execute(
                    "INSERT OR REPLACE INTO documents "
                    "(path, sha256, status, chunks, error) "
                    "VALUES (?, ?, 'failed', 0, ?)",
                    (name, digest, message),
                )
            print(f"FAILED   {name}: {message}")
            continue
        with conn:
            # Replace this file's old chunks and record it as done.
            # One transaction: a crash never leaves half a file.
            conn.execute(
                "DELETE FROM chunks WHERE path = ?", (name,)
            )
            rows = [
                (name, i, text) for i, text in enumerate(chunks, 1)
            ]
            conn.executemany(
                "INSERT INTO chunks (path, chunk_no, text) "
                "VALUES (?, ?, ?)",
                rows,
            )
            conn.execute(
                "INSERT OR REPLACE INTO documents "
                "(path, sha256, status, chunks, error) "
                "VALUES (?, ?, 'ok', ?, NULL)",
                (name, digest, len(chunks)),
            )
        if row is None:
            action = "new"
        elif row["status"] == "failed":
            action = "fixed"
        else:
            action = "update"
        print(f"{action:<8} {name}: {plural(len(chunks))}")


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    docs = root / "docs"
    docs.mkdir()
    (docs / "guide.txt").write_text(
        "Returns are free within 30 days.\n\n"
        "Bring the receipt and the card you paid with.\n",
        encoding="utf-8",
    )
    (docs / "faq.txt").write_text(
        "Delivery takes three days.\n\n"
        "Express delivery takes one day.\n",
        encoding="utf-8",
    )
    # This file is not valid UTF-8, so parsing it will fail.
    (docs / "broken.txt").write_bytes(b"\xff\xfe\x00not utf-8")

    db = sqlite3.connect(root / "ingest.db")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)

    print("== run 1: first ingest ==")
    ingest(db, docs)

    print()
    print("== run 2: nothing changed ==")
    ingest(db, docs)

    # Edit one file. Only that file should be processed again.
    (docs / "faq.txt").write_text(
        "Delivery takes two days.\n\n"
        "Express delivery takes one day.\n\n"
        "Orders over 50 pounds ship free.\n",
        encoding="utf-8",
    )
    print()
    print("== run 3: faq.txt edited ==")
    ingest(db, docs)

    # Replace the broken file with valid text.
    (docs / "broken.txt").write_text(
        "Gift cards never expire.\n",
        encoding="utf-8",
    )
    print()
    print("== run 4: broken.txt fixed ==")
    ingest(db, docs)

    print()
    print("== documents table ==")
    for row in db.execute(
        "SELECT path, status, chunks, error FROM documents "
        "ORDER BY path"
    ):
        line = (
            f"{row['path']:<12} {row['status']:<7} "
            f"chunks={row['chunks']}"
        )
        if row["error"]:
            line += f"  error={row['error']}"
        print(line)
    total = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    print("rows in chunks table:", total)
    db.close()
