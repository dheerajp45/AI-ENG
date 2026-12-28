# Read an invoice picture into a typed Python object, then check it.
# The model may make mistakes, so our own code checks the answer.
import base64
import struct
import zlib
from datetime import date

from pydantic import BaseModel

from fake_llm import FakeServer, openai_client, text_reply


class LineItem(BaseModel):
    description: str
    quantity: int
    unit_price: float


class Invoice(BaseModel):
    invoice_number: str
    invoice_date: str  # written as YYYY-MM-DD, checked by our code
    items: list[LineItem]
    subtotal: float
    tax: float
    total: float


# The words we know are printed on this test invoice. In a real
# app this would come from OCR or from a person's check instead.
KNOWN_TEXT = (
    "Invoice INV-2026-0042 Date 2026-12-03 "
    "Pens 4 x 2.50 Paper 2 x 6.00 Tax 2.20 Total 24.20"
)


def make_png(width, height):
    # Build a tiny grey PNG in memory, with no image library.
    rows = b""
    for _ in range(height):
        rows += b"\x00" + bytes([200, 200, 200]) * width

    def chunk(kind, data):
        body = kind + data
        crc = zlib.crc32(body) & 0xFFFFFFFF
        length = struct.pack(">I", len(data))
        return length + body + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def check_invoice(invoice):
    # Return a list of problems. Empty list = all checks passed.
    problems = []

    # Check 1: the date must be a real calendar date.
    try:
        date.fromisoformat(invoice.invoice_date)
    except ValueError:
        problems.append(
            "date is not real: " + invoice.invoice_date)

    # Check 2: the line items must add up to the subtotal.
    items_sum = sum(
        i.quantity * i.unit_price for i in invoice.items
    )
    if round(items_sum, 2) != round(invoice.subtotal, 2):
        problems.append(
            "items add to %.2f, subtotal says %.2f"
            % (items_sum, invoice.subtotal))

    # Check 3: subtotal plus tax must equal the total.
    expected_total = round(invoice.subtotal + invoice.tax, 2)
    if expected_total != round(invoice.total, 2):
        problems.append(
            "subtotal + tax is not the total %.2f" % invoice.total)

    # Check 4: is the invoice number really on the invoice?
    if invoice.invoice_number not in KNOWN_TEXT:
        problems.append(
            "invoice number not on page: " + invoice.invoice_number)

    # Check 5: are the money amounts printed on the page?
    amounts = [("tax", invoice.tax), ("total", invoice.total)]
    for name, value in amounts:
        if ("%.2f" % value) not in KNOWN_TEXT:
            problems.append(name + " not on page: %.2f" % value)
    return problems


picture = base64.b64encode(make_png(16, 16)).decode("ascii")
data_url = "data:image/png;base64," + picture

# Two scripted answers: a correct one, then a wrong one that
# invents a number, a date that does not exist and a total
# that does not add up.
good_json = (
    '{"invoice_number": "INV-2026-0042", '
    '"invoice_date": "2026-12-03", '
    '"items": [{"description": "Pens", "quantity": 4, '
    '"unit_price": 2.5}, {"description": "Paper", "quantity": 2, '
    '"unit_price": 6.0}], '
    '"subtotal": 22.0, "tax": 2.2, "total": 24.2}'
)
bad_json = (
    '{"invoice_number": "INV-2026-0099", '
    '"invoice_date": "2026-02-31", '
    '"items": [{"description": "Pens", "quantity": 4, '
    '"unit_price": 2.5}, {"description": "Paper", "quantity": 2, '
    '"unit_price": 6.0}], '
    '"subtotal": 22.0, "tax": 2.2, "total": 25.0}'
)
server = FakeServer([text_reply(good_json), text_reply(bad_json)])
client = openai_client(server)  # real code: client = OpenAI()

question = "Read this invoice. Return the fields as JSON."
for run in (1, 2):
    print("--- Run", run, "---")
    reply = client.responses.parse(
        model="gpt-6-luna",
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": question},
                {"type": "input_image",
                 "image_url": data_url,
                 "detail": "high"},
            ],
        }],
        text_format=Invoice,  # the shape we want back
    )
    invoice = reply.output_parsed  # a real Invoice object
    print("Number:", invoice.invoice_number)
    print("Date:", invoice.invoice_date)
    print("Lines:", len(invoice.items))
    print("Total: %.2f" % invoice.total)
    problems = check_invoice(invoice)
    if problems:
        for text in problems:
            print("FLAG:", text)
    else:
        print("OK: all checks passed")
