"""Render an approved customer projection. No private metadata or external resources."""

import base64
import re
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import Response

from backend.services.geo_edition import CHANNELS, public_edition

MIME = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pdf": "application/pdf",
    "md": "text/markdown",
}
LABELS = {
    "faq": "常见问题",
    "comparison_dimensions": "对比维度",
    "script": "脚本",
    "storyboard": "分镜",
    "material_suggestions": "素材建议",
    "entities": "相关实体",
    "voiceover": "旁白",
    "visual": "画面",
    "question": "问",
    "answer": "答",
}


def projection(approved, label, branding):
    return {
        "label": label,
        "publisher": (branding or {}).get("publisher", ""),
        "items": [
            {
                **{k: item[k] for k in ("title", "content", "structure", "type")},
                **(
                    {"edition": public_edition(item["edition"])}
                    if item.get("edition")
                    else {}
                ),
            }
            for item in approved["items"]
        ],
    }


def lines(document):
    yield 1, document["label"]
    if document["publisher"]:
        yield 0, document["publisher"]
    for item in document["items"]:
        yield 2, item["title"]
        edition = item.get("edition", {})
        if edition.get("summary"):
            yield 0, "摘要：" + edition["summary"]
        if edition.get("keywords"):
            yield 0, "关键词：" + "、".join(edition["keywords"])
        if edition.get("cover"):
            yield 0, "封面说明：" + edition["cover"]["alt"]
        for line in item["content"].splitlines():
            if line.strip():
                yield 0, line
        for channel, copy in edition.get("channels", {}).items():
            yield 3, CHANNELS[channel]
            yield 0, copy
        for key, value in item["structure"].items():
            if not value or value == item["content"]:
                continue
            yield 3, LABELS.get(key, key)
            for row in value if isinstance(value, list) else [value]:
                if isinstance(row, dict):
                    for k, v in row.items():
                        yield 0, f"{LABELS.get(k, k)}：{v}"
                else:
                    yield 0, str(row)


def cover_image(cover):
    # Images were decoded and validated by Branding.clean before being frozen.
    data = base64.b64decode(cover["png"], validate=True)
    w, h = (int.from_bytes(data[p : p + 4], "big") for p in (16, 20))
    factor = min(360 / w, 210 / h, 1)
    return data, max(1, int(w * factor)), max(1, int(h * factor))


def illustrated(rows, covers):
    index = 0
    for level, text in rows:
        if level == 2:
            if index:
                yield "break", None
            yield level, text
            if covers[index]:
                yield "cover", cover_image(covers[index])
            index += 1
        elif level == 0 and re.match(r"^第[一二三四五六七八九十]+章：", text):
            yield 3, text
        else:
            yield level, text


def inline_png(number, width, height):
    x, y = width * 12700, height * 12700
    return (
        '<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline>'
        f'<wp:extent cx="{x}" cy="{y}"/><wp:docPr id="{number}" name="Cover {number}"/>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{number}" name="cover.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="img{number}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{x}" cy="{y}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        "</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )


def docx(rows):
    out = BytesIO()
    parts = []
    images = []
    for level, text in rows:
        if level == "break":
            parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
            continue
        if level == "cover":
            data, width, height = text
            images.append(data)
            parts.append(inline_png(len(images), width, height))
            continue
        size = [22, 38, 32, 26][level]
        style = ("<w:b/>" if level else "") + f'<w:sz w:val="{size}"/>'
        for line in text.splitlines():
            parts.append(
                f'<w:p><w:r><w:rPr>{style}</w:rPr><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>'
            )
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        if images:
            rels = []
            for i, data in enumerate(images, 1):
                z.writestr(f"word/media/cover{i}.png", data)
                rels.append(
                    f'<Relationship Id="img{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/cover{i}.png"/>'
                )
            z.writestr(
                "word/_rels/document.xml.rels",
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + "".join(rels)
                + "</Relationships>",
            )
        z.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="png" ContentType="image/png"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        )
        z.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>'
            + "".join(parts)
            + "</w:body></w:document>",
        )
    return out.getvalue()


def pdf(rows):
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    out = BytesIO()
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    styles = [
        ParagraphStyle(
            str(n),
            fontName="STSong-Light",
            fontSize=n,
            leading=n * 1.6,
            wordWrap="CJK",
            spaceAfter=8,
        )
        for n in [11, 21, 16, 13]
    ]
    from reportlab.platypus import Image, PageBreak

    story = []
    for level, text in rows:
        if level == "break":
            story.append(PageBreak())
        elif level == "accent":
            from reportlab.lib.colors import HexColor
            from reportlab.platypus import HRFlowable

            accent = HexColor(text)
            story.append(HRFlowable(width="100%", thickness=4, color=accent,spaceAfter=12))
            for style in styles[1:]:
                style.textColor = HexColor("#223044")
                style.keepWithNext = True
            styles[2].borderColor=accent
            styles[2].borderWidth=1
            styles[2].borderPadding=4
            styles[2].spaceBefore=10
        elif level == "logo":
            data,width,height=text
            factor=min(120/width,48/height,1)
            story.append(Image(BytesIO(data),width=width*factor,height=height*factor,hAlign="LEFT"))
        elif level == "cover":
            data, width, height = text
            story.append(Image(BytesIO(data), width=width, height=height))
        else:
            story.append(Paragraph(escape(text).replace("\n", "<br/>"), styles[level]))
    SimpleDocTemplate(out).build(story)
    return out.getvalue()


def download(document, fmt):
    rows = [
        (level, re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\ufffe\uffff]", "", text))
        for level, text in lines(document)
    ]
    if fmt == "md":
        body = "\n\n".join(
            ("#" * level + " " if level else "")
            + re.sub(
                r"([\\\x60*_{}\[\]()#+!|>~-])",
                r"\\\1",
                text.replace("&", "&amp;").replace("<", "&lt;"),
            )
            for level, text in rows
        ).encode()
    else:
        covers = [(i.get("edition") or {}).get("cover") for i in document["items"]]
        body = {"pdf": pdf, "docx": docx}[fmt](illustrated(rows, covers))
    return Response(
        body,
        media_type=MIME[fmt],
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="delivery.{fmt}"',
        },
    )
