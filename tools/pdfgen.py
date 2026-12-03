"""A small PDF writer for text documents, with no dependencies.

It lays out headings, paragraphs, bullet lists, key-value blocks and simple tables on US Letter
pages in the standard Helvetica fonts, with WinAnsi encoding, so the text layer can be extracted
by any PDF reader and by the engine's knowledge backend.
"""

import zlib
from datetime import datetime, timezone

# Helvetica advance widths (1/1000 em) for printable ASCII, from the standard Adobe metrics.
_HELVETICA = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,  # space - /
    556, 556, 556, 556, 556, 556, 556, 556, 556, 556,  # 0 - 9
    278, 278, 584, 584, 584, 556, 1015,  # : - @
    667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722,
    667, 611, 722, 667, 944, 667, 667, 611,  # A - Z
    278, 278, 278, 469, 556, 333,  # [ - `
    556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333,
    500, 278, 556, 500, 722, 500, 500, 500,  # a - z
    334, 260, 334, 584,  # { - ~
]

PAGE_W, PAGE_H = 612, 792
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 72, 72, 66
CONTENT_W = PAGE_W - 2 * MARGIN_X

FONTS = {"regular": ("F1", "Helvetica"), "bold": ("F2", "Helvetica-Bold"),
         "italic": ("F3", "Helvetica-Oblique")}


def text_width(text, size, style="regular"):
    total = 0
    for ch in text:
        code = ord(ch)
        total += _HELVETICA[code - 32] if 32 <= code <= 126 else 556
    factor = 1.06 if style == "bold" else 1.0
    return total * size * factor / 1000


def wrap(text, size, width, style="regular"):
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        line = ""
        for word in words:
            candidate = word if not line else line + " " + word
            if text_width(candidate, size, style) <= width or not line:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def _pdf_string(text):
    out = []
    for b in text.encode("cp1252", errors="replace"):
        if b in (0x28, 0x29, 0x5C):
            out.append("\\" + chr(b))
        elif 32 <= b <= 126:
            out.append(chr(b))
        else:
            out.append("\\%03o" % b)
    return "(" + "".join(out) + ")"


class Document:
    def __init__(self, title, author, header=None, created=None):
        self.title = title
        self.author = author
        self.header = header
        self.created = created or datetime.now(timezone.utc)
        self.pages = []
        self._new_page()

    # -- layout primitives -------------------------------------------------------------------

    def _new_page(self):
        self.ops = []
        self.pages.append(self.ops)
        self.y = PAGE_H - MARGIN_TOP

    def _ensure(self, height):
        if self.y - height < MARGIN_BOTTOM:
            self._new_page()

    def _text(self, x, y, text, size, style="regular", gray=0.0):
        font = FONTS[style][0]
        self.ops.append(f"{gray:.2f} g BT /{font} {size} Tf {x:.2f} {y:.2f} Td {_pdf_string(text)} Tj ET 0 g")

    def _line(self, x1, y1, x2, y2, width=0.5, gray=0.6):
        self.ops.append(f"{gray:.2f} G {width} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S 0 G")

    def _rect(self, x, y, w, h, gray):
        self.ops.append(f"{gray:.2f} g {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f 0 g")

    # -- blocks ------------------------------------------------------------------------------

    def title_block(self, title, subtitle=None):
        for line in wrap(title, 17, CONTENT_W, "bold"):
            self._ensure(24)
            self._text(MARGIN_X, self.y - 17, line, 17, "bold")
            self.y -= 23
        if subtitle:
            for line in wrap(subtitle, 10.5, CONTENT_W, "italic"):
                self._ensure(15)
                self._text(MARGIN_X, self.y - 10.5, line, 10.5, "italic", gray=0.3)
                self.y -= 14
        self.y -= 4
        self._line(MARGIN_X, self.y, PAGE_W - MARGIN_X, self.y, 1, 0.2)
        self.y -= 14

    def heading(self, text, size=12.5):
        self._ensure(size + 30)
        self.y -= 6
        for line in wrap(text, size, CONTENT_W, "bold"):
            self._text(MARGIN_X, self.y - size, line, size, "bold")
            self.y -= size + 5
        self.y -= 3

    def subheading(self, text):
        self.heading(text, size=11)

    def paragraph(self, text, size=10, indent=0, style="regular", gap=7):
        leading = size * 1.38
        for line in wrap(text, size, CONTENT_W - indent, style):
            self._ensure(leading)
            self._text(MARGIN_X + indent, self.y - size, line, size, style)
            self.y -= leading
        self.y -= gap

    def bullets(self, items, size=10, indent=14, marker="•"):
        leading = size * 1.38
        for item in items:
            lines = wrap(item, size, CONTENT_W - indent - 10)
            for i, line in enumerate(lines):
                self._ensure(leading)
                if i == 0:
                    self._text(MARGIN_X + indent, self.y - size, marker, size)
                self._text(MARGIN_X + indent + 11, self.y - size, line, size)
                self.y -= leading
            self.y -= 2
        self.y -= 5

    def numbered(self, items, size=10, indent=14, letters=False):
        leading = size * 1.38
        for n, item in enumerate(items, 1):
            label = f"({chr(96 + n)})" if letters else f"{n}."
            lines = wrap(item, size, CONTENT_W - indent - 18)
            for i, line in enumerate(lines):
                self._ensure(leading)
                if i == 0:
                    self._text(MARGIN_X + indent, self.y - size, label, size)
                self._text(MARGIN_X + indent + 18, self.y - size, line, size)
                self.y -= leading
            self.y -= 2
        self.y -= 5

    def key_values(self, pairs, size=10, key_width=150):
        leading = size * 1.38
        for key, value in pairs:
            lines = wrap(str(value), size, CONTENT_W - key_width)
            self._ensure(leading * len(lines))
            self._text(MARGIN_X, self.y - size, key, size, "bold")
            for line in lines:
                self._text(MARGIN_X + key_width, self.y - size, line, size)
                self.y -= leading
            self.y -= 1
        self.y -= 6

    def table(self, headers, rows, widths=None, size=9):
        widths = widths or [1 / len(headers)] * len(headers)
        cols = [w * CONTENT_W for w in widths]
        leading = size * 1.3
        pad = 4

        def cell_lines(row, style):
            return [wrap(str(cell), size, cols[i] - 2 * pad, style) for i, cell in enumerate(row)]

        def draw_row(row, style, shade):
            lines = cell_lines(row, style)
            height = max(len(c) for c in lines) * leading + 2 * pad
            if self.y - height < MARGIN_BOTTOM:
                return None
            if shade:
                self._rect(MARGIN_X, self.y - height, CONTENT_W, height, shade)
            x = MARGIN_X
            for i, cell in enumerate(lines):
                yy = self.y - pad - size
                for line in cell:
                    self._text(x + pad, yy, line, size, style)
                    yy -= leading
                x += cols[i]
            self.y -= height
            self._line(MARGIN_X, self.y, PAGE_W - MARGIN_X, self.y, 0.4, 0.7)
            return height

        self._ensure(60)
        draw_row(headers, "bold", 0.9)
        for row in rows:
            if draw_row(row, "regular", None) is None:
                self._new_page()
                draw_row(headers, "bold", 0.9)
                draw_row(row, "regular", None)
        self.y -= 10

    def signature_block(self, parties):
        """parties: list of (company, signer, title, date)."""
        self.y -= 14
        self._ensure(120)
        col = CONTENT_W / len(parties)
        top = self.y
        for i, (company, signer, title, date) in enumerate(parties):
            x = MARGIN_X + i * col
            y = top
            self._text(x, y - 10, company, 10, "bold")
            y -= 34
            self._text(x, y, "/s/ " + signer, 11, "italic", gray=0.15)
            self._line(x, y - 4, x + col - 24, y - 4, 0.5, 0.3)
            y -= 18
            for label, value in (("Name", signer), ("Title", title), ("Date", date)):
                self._text(x, y, f"{label}: {value}", 9)
                y -= 13
        self.y = top - 110

    def spacer(self, height=8):
        self.y -= height

    # -- output ------------------------------------------------------------------------------

    def save(self, path):
        total = len(self.pages)
        objects = []

        def add(body):
            objects.append(body)
            return len(objects)

        catalog = add(None)
        pages_id = add(None)
        font_ids = {}
        for key, (name, base) in FONTS.items():
            font_ids[name] = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{base} "
                                 f"/Encoding /WinAnsiEncoding >>".encode())
        page_ids = []
        for number, ops in enumerate(self.pages, 1):
            extra = []
            if self.header:
                extra.append(f"0.45 g BT /F1 8 Tf {MARGIN_X} {PAGE_H - 40} Td {_pdf_string(self.header)} Tj ET 0 g")
            footer = f"{self.title}  |  Page {number} of {total}"
            extra.append(f"0.45 g BT /F1 8 Tf {MARGIN_X} 36 Td {_pdf_string(footer)} Tj ET 0 g")
            stream = zlib.compress("\n".join(ops + extra).encode("latin-1"))
            content_id = add(f"<< /Length {len(stream)} /Filter /FlateDecode >>\nstream\n".encode()
                             + stream + b"\nendstream")
            fonts = " ".join(f"/{n} {i} 0 R" for n, i in font_ids.items())
            page_ids.append(add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                                f"/Resources << /Font << {fonts} >> >> /Contents {content_id} 0 R >>".encode()))
        objects[catalog - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
        kids = " ".join(f"{i} 0 R" for i in page_ids)
        objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {total} >>".encode()
        stamp = self.created.strftime("D:%Y%m%d%H%M%SZ")
        info = add(f"<< /Title {_pdf_string(self.title)} /Author {_pdf_string(self.author)} "
                   f"/Producer (DocGen) /CreationDate ({stamp}) /ModDate ({stamp}) >>".encode())

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objects, 1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
        for off in offsets:
            out += f"{off:010d} 00000 n \n".encode()
        out += (f"trailer\n<< /Size {len(objects) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\n"
                f"startxref\n{xref}\n%%EOF\n").encode()
        with open(path, "wb") as fh:
            fh.write(out)
