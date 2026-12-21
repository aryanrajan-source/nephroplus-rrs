#!/usr/bin/env python3
"""Render ARCHITECTURE.md -> a clean, presentable PDF (reportlab)."""
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

SRC = "/Users/aryanraj232/nephroplus-rr/ARCHITECTURE.md"
OUT = "/Users/aryanraj232/nephroplus-rr/NephroPlus_RRS_Architecture.pdf"

BLUE = colors.HexColor("#2b6cb0")
ACCENT = colors.HexColor("#4a90d9")
RED = colors.HexColor("#e74c3c")
DARK = colors.HexColor("#1A2B3C")
GREY = colors.HexColor("#555555")
HEADBG = colors.HexColor("#2b6cb0")
ROWBG = colors.HexColor("#EEF3F9")
LIGHT = colors.HexColor("#F4F5F7")

S = getSampleStyleSheet()
h1 = ParagraphStyle("h1", parent=S["Heading1"], fontName="Helvetica-Bold",
                    fontSize=15, textColor=BLUE, spaceBefore=12, spaceAfter=5)
h3 = ParagraphStyle("h3", parent=S["Heading3"], fontName="Helvetica-Bold",
                    fontSize=11.5, textColor=DARK, spaceBefore=8, spaceAfter=3)
body = ParagraphStyle("body", parent=S["Normal"], fontSize=9.6, leading=14,
                      textColor=colors.HexColor("#2A2A2A"), spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=2)
quote = ParagraphStyle("quote", parent=body, leftIndent=10, textColor=GREY,
                       fontName="Helvetica-Oblique", backColor=LIGHT, borderPadding=5)
code = ParagraphStyle("code", parent=S["Normal"], fontName="Courier", fontSize=7.8,
                      leading=10, textColor=colors.HexColor("#1A2B3C"),
                      backColor=colors.HexColor("#F0F2F5"), borderPadding=6)
cellh = ParagraphStyle("cellh", parent=S["Normal"], fontName="Helvetica-Bold",
                       fontSize=8.8, textColor=colors.white)
cell = ParagraphStyle("cell", parent=S["Normal"], fontSize=8.8, leading=12,
                      textColor=colors.HexColor("#2A2A2A"))

title = ParagraphStyle("title", parent=S["Title"], fontName="Helvetica-Bold",
                       fontSize=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=3)
subtitle = ParagraphStyle("subtitle", parent=S["Normal"], fontSize=11.5, textColor=DARK,
                          alignment=TA_CENTER, spaceAfter=2, fontName="Helvetica-Bold")
meta = ParagraphStyle("meta", parent=S["Normal"], fontSize=9, textColor=GREY,
                      alignment=TA_CENTER, spaceAfter=1)


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r'<font face="Courier" color="#8A1F11">\1</font>', t)
    t = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", t)
    return t


def make_table(header, rows):
    data = [[Paragraph(inline(c), cellh) for c in header]]
    for r in rows:
        data.append([Paragraph(inline(c), cell) for c in r])
    ncol = len(header)
    page_w = A4[0] - 30 * mm
    if ncol == 2:
        widths = [page_w * 0.28, page_w * 0.72]
    elif ncol == 3:
        widths = [page_w * 0.22, page_w * 0.26, page_w * 0.52]
    else:
        widths = [page_w / ncol] * ncol
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), HEADBG),
          ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C9D4E0")),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 4),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 6),
          ("RIGHTPADDING", (0, 0), (-1, -1), 6)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            st.append(("BACKGROUND", (0, i), (-1, i), ROWBG))
    t.setStyle(TableStyle(st))
    return t


def parse(md):
    lines = md.split("\n")
    flow = []
    i = 0
    # cover
    flow += [Spacer(1, 40)]
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()

        if s.startswith("```"):
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i].replace(" ", "\u00a0"))
                i += 1
            txt = "<br/>".join(x.replace("<", "&lt;").replace(">", "&gt;") for x in buf)
            flow.append(Paragraph(txt, code))
            flow.append(Spacer(1, 4))
            i += 1
            continue

        if s.startswith("|") and i + 1 < len(lines) and set(lines[i+1].strip()) <= set("|-: "):
            header = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            flow.append(make_table(header, rows))
            flow.append(Spacer(1, 6))
            continue

        if s.startswith("# "):
            flow.append(Paragraph(inline(s[2:]), title))
        elif s.startswith("### "):
            flow.append(Paragraph(inline(s[4:]), subtitle))
        elif s.startswith("## "):
            flow.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#D0D8E0"), spaceAfter=4))
            flow.append(Paragraph(inline(s[3:]), h1))
        elif s.startswith("#### "):
            flow.append(Paragraph(inline(s[5:]), h3))
        elif s.startswith(">"):
            flow.append(Paragraph(inline(s.lstrip("> ").strip()), quote))
        elif s.startswith("- ") or s.startswith("* "):
            flow.append(Paragraph("• " + inline(s[2:]), bullet))
        elif re.match(r"^\d+\.\s", s):
            flow.append(Paragraph(inline(s), bullet))
        elif s.startswith("---"):
            pass
        elif s.startswith("**") and s.endswith("**") and len(s) > 4:
            flow.append(Paragraph(inline(s), body))
        elif s == "":
            flow.append(Spacer(1, 3))
        else:
            # merge consecutive wrapped plain-text lines into one paragraph
            buf = [s]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (nxt == "" or nxt.startswith(("#", ">", "-", "*", "|", "```", "---"))
                        or re.match(r"^\d+\.\s", nxt)):
                    break
                buf.append(nxt)
                j += 1
            flow.append(Paragraph(inline(" ".join(buf)), body))
            i = j
            continue
        i += 1
    return flow


with open(SRC) as f:
    md = f.read()

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="NephroPlus RRS Architecture")


def footer(canvas, d):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GREY)
    canvas.drawString(15*mm, 9*mm, "NephroPlus · AI Voice RRS — Solution Architecture")
    canvas.drawRightString(A4[0]-15*mm, 9*mm, f"Page {d.page}")
    canvas.setStrokeColor(colors.HexColor("#D0D8E0"))
    canvas.line(15*mm, 12*mm, A4[0]-15*mm, 12*mm)
    canvas.restoreState()


doc.build(parse(md), onFirstPage=footer, onLaterPages=footer)
print("WROTE", OUT)
