"""Standalone client brief. Curated fields only; no script, links or remote fonts."""

import re
from datetime import UTC, datetime
from html import escape

from fastapi import Response

STATES = {"accepted": "已验收", "changes": "已提出修改", "pending": "待验收"}


def manuscript(item):
    from backend.services.geo_edition import CHANNELS
    edition = item.get("edition", {})
    cover = edition.get("cover", {})
    png = cover.get("png", "")
    pieces = ["<article><h2>"+escape(item["title"])+"</h2>"]
    if re.fullmatch(r"[a-zA-Z0-9+/]+={0,2}",png):
        pieces.append(f'<img style="max-width:100%;max-height:300px" alt="{escape(cover["alt"])}" src="data:image/png;base64,{png}">')
    for value in (edition.get("summary"),"、".join(edition.get("keywords",[]))):
        if value:
            pieces.append("<p>"+escape(value)+"</p>")
    pieces.append("<div>"+escape(item["content"])+"</div>")
    for platform,copy in edition.get("channels",{}).items():
        pieces.append("<h3>"+CHANNELS[platform]+"</h3><div>"+escape(copy)+"</div>")
    return "".join(pieces)+"</article>"


def pdf_report(page, color, logo):
    """Render only visible, already curated report text. No HTML renderer or URL fetches."""
    from html.parser import HTMLParser

    from backend.services.geo_documents import pdf

    class ReportLines(HTMLParser):
        def __init__(self):
            super().__init__()
            self.rows = []
            self.level = 0

        def handle_starttag(self, tag, attrs):
            if tag=="div" and "data-report-sheet" in dict(attrs) and dict(attrs)["data-report-sheet"]!="1":
                self.rows.append(("break",""))
            if tag in ("h1", "h2", "b"):
                self.level = {"h1": 1, "h2": 2, "b": 3}[tag]

        def handle_endtag(self, tag):
            if tag in ("h1", "h2", "b"):
                self.level = 0

        def handle_data(self, text):
            if text.strip():
                self.rows.append((self.level, text.strip()))

    lines = ReportLines()
    lines.rows.append(("accent", color))
    if logo:
        from backend.services.geo_documents import cover_image
        lines.rows.append(("logo",cover_image({"png":logo})))
    lines.feed(page[page.index("<header>"):])
    lines.close()
    return Response(pdf(lines.rows), media_type="application/pdf", headers={
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
        "Content-Disposition": 'attachment; filename="delivery.pdf"',
    })


def report(doc, ticket, metrics, template="summary", layout=None, *, fmt="html"):
    layout=layout or {}
    heading = {"summary": "交付简报", "acceptance": "验收核对单", "manuscript": "定稿合订本", "revision":"修订说明", "cover":"品牌交付封面","delivery":"交付核验报告"}[template]
    appendix = ""
    if template == "acceptance":
        appendix = "<h2>逐篇核对</h2><p>核查范围：标题、适用条件、事实和交付格式。纸面记录不改变线上状态。</p>"
        for item in doc["items"]:
            appendix += f"<section><b>{escape(item['title'])}</b><p>□ 确认　□ 需修改　意见：________________</p></section>"
        appendix += "<p>验收人：________　日期：________</p>"
    elif template=="delivery":
        from backend.services.geo_edition import CHANNELS
        from backend.services.geo_revision_report import appendix as revision_appendix

        rows = []
        total = 0
        kinds = {"article":"文章","faq":"常见问题","product_comparison":"产品对比","video_script":"视频脚本"}
        for item in doc["items"]:
            edition = item.get("edition") or {}
            size = len("".join(item["content"].split()))
            total += size
            channels = "、".join(CHANNELS[k] for k in (edition.get("channels") or {}) if k in CHANNELS)
            rows.append(f"<section><b>{escape(item['title'])}</b><p>{kinds.get(item.get('type'),'稿件')} · {size} 个非空白字符 · 配套渠道：{escape(channels or '无')} · 封面：{'有' if (edition.get('cover') or {}).get('png') else '无'}</p></section>")
        expires = datetime.fromtimestamp(ticket.expires, UTC).strftime("%Y-%m-%d %H:%M UTC")
        appendix = (f"<h2>交付构成</h2><p>正文合计 {total} 个非空白字符（含标点及引文）。本轮授权到期：{expires}。配套材料不代表已发布。</p>"
                    + "".join(rows) + revision_appendix(doc)
                    + "<p>核验人：________　日期：________　以线上验收状态为准。</p>")
    elif template=="revision":
        from backend.services.geo_revision_report import appendix as revision_appendix
        appendix=revision_appendix(doc)
    elif template=="cover":
        metrics=[]
    elif template == "manuscript":
        appendix = "".join(manuscript(i) for i in doc["items"])

    color = layout.get("accent") or doc.get("color") or ""
    color = color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "#075c5a"
    logo = doc.get("logo") or ""
    logo_tag = (
        f'<img alt="出品方标识" src="data:image/png;base64,{logo}">'
        if re.fullmatch(r"[a-zA-Z0-9+/]+={0,2}", logo)
        else ""
    )
    cards = []
    for m in ([] if layout.get("hide_metrics") else metrics or []):
        value = float(m["value"])
        change = float(m["change"])
        base = max(0, min(100, round(value - change, 2)))
        cards.append(f"""<section><strong>{escape(m["name"])}</strong> · {escape(m["period"])}
        <h2>{value:g}%</h2>
        <div>本期 <meter min="0" max="100" value="{value:g}">{value:g}%</meter></div>
        <div>基线 <meter min="0" max="100" value="{base:g}">{base:g}%</meter> ≈ {base:g}%</div>
        <p>变化 {change:+g} 个百分点 · 有效样本 {int(m["count"])}</p></section>""")
    entries = "".join(f"<li>{escape(i['title'])}</li>" for i in doc["items"])
    title = escape(doc["label"])
    created = datetime.fromtimestamp(ticket.created, UTC).strftime("%Y-%m-%d %H:%M UTC")
    notice = (
        (
            "数值来自授权时的同口径月报，基线由展示值和差值反推，可能有舍入误差。"
            "有效样本数按指标计算。变化不等于因果关系或商业回报。"
        )
        if cards
        else "本次交付不包含月报指标。"
    )
    csp = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
    catalog=escape(layout.get("catalog_title") or "交付目录")
    blocks=[f'<h2>{catalog} · {len(doc["items"])} 篇</h2><ol>{entries}</ol>']
    if not layout.get("hide_metrics"):
        blocks.insert(0,f'<main>{"".join(cards)}</main><p>{notice}</p>')
    if layout.get("order")=="catalog":
        blocks.reverse()
    sections="".join(blocks)
    if template=="cover":
        sections=f"<p>交付件数：{len(doc['items'])} 篇</p><ol>{entries}</ol><section>接收人：________　日期：________</section>"
    if layout.get("introduction"):
        sections = f'<p>{escape(layout["introduction"])}</p>' + sections
    if layout.get("signoff") and template != "cover":
        appendix += "<section>接收人：________　日期：________</section>"
    # Split only at renderer-owned block boundaries. User fields are escaped.
    pages=[sections]
    if layout.get("page_catalog") and len(blocks)>1 and template!="cover":
        pages=[sections[:-len(blocks[-1])],blocks[-1]]
    if appendix:
        if template=="manuscript" and "<article>" in appendix:
            pages.extend(re.split(r"(?=<article>)",appendix)[1:])
        elif template in ("acceptance","delivery","revision"):
            per_page=layout.get("per_page") or (6 if layout.get("compact") else 4)
            for group in re.split(r"(?=<h2>)",appendix):
                if not group:
                    continue
                chunks=re.split(r"(?=<section>)",group)
                pages.append("".join(chunks[:per_page+1]))
                for i in range(per_page+1,len(chunks),per_page):
                    pages.append(f"<h2>{heading} · 续</h2>"+"".join(chunks[i:i+per_page]))
        else:
            pages.append(appendix)
    if layout.get("closing"):
        pages[-1]+=f'<p>{escape(layout["closing"])}</p>'
    pages[-1]+=f"<footer>{escape(doc.get('footer') or '')}</footer>"
    sheets="".join(f'<div data-report-sheet="{n}">{block}</div>' for n,block in enumerate(pages,1))
    subtitle=escape(layout.get("headline",""))
    leading="1.4" if layout.get("compact") else "1.7"
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="{csp}">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · {heading}</title>
    <style>
    body{{font:16px/{leading} system-ui,sans-serif;max-width:960px;margin:4vh auto;padding:18px;overflow-wrap:anywhere;color:#223044}}
    header{{border-top:6px solid {color};padding-top:18px}}img{{display:block;max-width:150px;max-height:80px}}
    main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:15px}}
    section{{padding:16px;border:1px solid #becdd5;border-radius:12px;break-inside:avoid}}
    h2{{margin:16px 0 8px;border-left:4px solid {color};padding-left:10px}}meter{{width:55%;accent-color:{color}}}
    footer{{margin-top:24px;border-top:2px solid {color};padding-top:12px}}li{{margin:6px}}
    [data-report-sheet]+[data-report-sheet]{{break-before:page;margin-top:28px}}
    article div{{white-space:pre-wrap}}p,li,article div{{orphans:3;widows:3}}
    @media print{{header,h2,h3{{break-after:avoid}}footer{{break-inside:avoid}}}}
    </style>
    <header>{logo_tag}{escape(doc.get("publisher") or "")}
    <h1>{title} · {heading}</h1><strong>{subtitle}</strong><p>交付时间 {created} · 导出时状态：{STATES[ticket.state]}</p></header>
    {sheets}</html>"""
    if fmt == "pdf":
        return pdf_report(page, color, logo if logo_tag else "")
    return Response(
        page,
        media_type="text/html",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": 'attachment; filename="client-brief.html"',
            "Content-Security-Policy": csp,
        },
    )
