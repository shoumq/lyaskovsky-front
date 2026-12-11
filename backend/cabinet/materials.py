from contextlib import closing
from threading import Lock
import pypdfium2 as pdfium
import base64
import os
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from urllib.parse import quote
from fastapi import Depends, Response
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from .auth import router, db, access, identity, fail
from .db import one, rows
from .project import snapshot


def font_path():
    for p in (
        os.getenv("CABINET_PDF_FONT", ""),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ):
        if Path(p).is_file():
            return p
    raise RuntimeError("Set CABINET_PDF_FONT to a Cyrillic TrueType font")


def pdf(title, lines):
    if "Cabinet" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Cabinet", font_path()))
    buffer = BytesIO()
    story = []
    for text, size in [(title, 22), *[(s, 11) for s in lines]]:
        style = ParagraphStyle(
            "text",
            fontName="Cabinet",
            fontSize=size,
            leading=size * 1.45,
            textColor=HexColor("#201b2b"),
        )
        story.extend([Paragraph(escape(str(text)), style), Spacer(1, 7)])
    SimpleDocTemplate(buffer, title=title).build(story)
    return buffer.getvalue()


def validate_file(encoded):
    try:
        data = base64.b64decode(encoded, validate=True)
        if not 0 < len(data) <= 5 * 1024 * 1024:
            raise ValueError()
        if data.startswith(b"%PDF-"):
            doc = PdfReader(BytesIO(data), strict=True)
            if doc.is_encrypted or not 0 < len(doc.pages) <= 200:
                raise ValueError()
            return data, "application/pdf"
        im = Image.open(BytesIO(data))
        if im.format != "PNG" or im.width * im.height > 12_000_000:
            raise ValueError()
        out = BytesIO()
        im.convert("RGB").save(out, format="PNG")
        if out.tell() > 5 * 1024 * 1024:
            raise ValueError()
        return out.getvalue(), "image/png"
    except Exception:
        fail(422, "Загрузите корректный PDF или PNG размером до 5 МБ")


# PDFium requires serialized calls within each process.
pdf_lock = Lock()


def render_page(data, number):
    with pdf_lock:
        try:
            with closing(pdfium.PdfDocument(data)) as doc:
                count = len(doc)
                if not 1 <= number <= count:
                    fail(404, "Страница недоступна")
                with closing(doc[number - 1]) as page:
                    longest = max(page.get_size())
                    with closing(
                        page.render(scale=min(2, 1600 / max(1, longest)))
                    ) as bitmap:
                        output = BytesIO()
                        bitmap.to_pil().save(output, format="PNG")
        except pdfium.PdfiumError:
            fail(422, "Не удалось открыть PDF")
    return Response(
        output.getvalue(),
        media_type="image/png",
        headers={"X-Page-Count": str(count), "X-Content-Type-Options": "nosniff"},
    )


@router.get("/projects/{pid}/versions/{vid}")
def download(
    vid: int,
    download: bool = False,
    page: int | None = None,
    project=Depends(access),
    c=Depends(db),
):
    v = one(
        c,
        """SELECT f.name,v.label,v.mime,v.bytes FROM versions v JOIN files f ON f.id=v.file
                 WHERE f.project=:p AND v.id=:v""",
        p=project["id"],
        v=vid,
    )
    if not v:
        fail(404, "Материал недоступен")
    if page is not None:
        if v["mime"] != "application/pdf":
            fail(422, "Материал не является PDF")
        return render_page(v["bytes"], page)
    ext = ".png" if v["mime"] == "image/png" else ".pdf"
    name = quote(v["name"] + " " + v["label"] + ext, safe="")
    disposition = "attachment" if download else "inline"
    return Response(
        v["bytes"],
        media_type=v["mime"],
        headers={
            "Content-Disposition": f"{disposition}; filename*=UTF-8''{name}",
            "Content-Security-Policy": "sandbox; default-src 'none'",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/projects/{pid}/report")
def report(project=Depends(access), user=Depends(identity), c=Depends(db)):
    d = snapshot(c, project, user["id"])
    g = d["progress"]
    lines = [
        f"Дата среза {d['today']}",
        f"Готово {g['done']} из {g['total']} задач · {g['percent']}%"
        if g["total"]
        else "План формируется",
        "План релиза " + project["release"],
        "Прогноз "
        + (project["forecast"] or ("уточняется" if d["risk"] else project["release"])),
        "Завершён" if g["percent"] == 100 else d["risk"] or "По плану",
        "Этапы",
    ]
    lines += [
        f"{s['name']} · {s['start']} — {s['end']} · {s['done']} из {s['total']} · {str(s['percent']) + '%' if s['percent'] is not None else 'План формируется'}"
        for s in d["stages"]
    ]
    lines += ["Изменения сроков"] + [
        e["body"]
        for e in rows(
            c,
            "SELECT body FROM events WHERE project=:p AND kind='schedule' ORDER BY id",
            p=project["id"],
        )
    ]
    lines += ["Выполненные работы"] + [
        t["title"] for t in d["tasks"] if t["status"] == "done"
    ]
    lines += ["Ожидаемые решения"] + [
        f"{v['name']} {v['label']}, до {v['due']}"
        for v in d["versions"]
        if v["status"] == "pending"
    ]
    return Response(
        pdf(project["name"], lines),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="project-report.pdf"'},
    )
