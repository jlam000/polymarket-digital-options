import os
import re
import subprocess
import markdown
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPER_DIR = os.path.join(ROOT, "paper")
PRIVATE_DIR = os.path.join(ROOT, "_private")
FIG_DIR = os.path.join(ROOT, "figures")
os.makedirs(PAPER_DIR, exist_ok=True)
os.makedirs(PRIVATE_DIR, exist_ok=True)

MD_PATH = os.path.join(PAPER_DIR, "PAPER.md")
DOCX_PATH = os.path.join(PAPER_DIR, "PAPER.docx")
HTML_PATH = os.path.join(PRIVATE_DIR, "PAPER.html")
PDF_PATH = os.path.join(PAPER_DIR, "PAPER.pdf")


def _replace_frac(s: str) -> str:
    while "\\frac" in s:
        idx = s.find("\\frac")
        i1 = s.find("{", idx)
        if i1 == -1:
            break
        depth, j1 = 0, i1
        while j1 < len(s):
            if s[j1] == "{":
                depth += 1
            elif s[j1] == "}":
                depth -= 1
                if depth == 0:
                    break
            j1 += 1
        num = s[i1 + 1 : j1]
        i2 = s.find("{", j1 + 1)
        if i2 == -1:
            break
        depth, j2 = 0, i2
        while j2 < len(s):
            if s[j2] == "{":
                depth += 1
            elif s[j2] == "}":
                depth -= 1
                if depth == 0:
                    break
            j2 += 1
        den = s[i2 + 1 : j2]
        s = s[:idx] + f"({num} / {den})" + s[j2 + 1 :]
    return s


def clean_math_text(text: str) -> str:
    LIT_DOLLAR = "\uFFF0"
    code_spans = []

    def _save_code(m):
        code_spans.append(m.group(0))
        return f"\uFFF1{len(code_spans)-1}\uFFF2"

    out = re.sub(r"`[^`]+`", _save_code, text)
    out = out.replace(r"\$", LIT_DOLLAR)

    replacements = [
        (r"\\left\|", "|"),
        (r"\\right\|", "|"),
        (r"\\left\(", "("),
        (r"\\right\)", ")"),
        (r"\\left\[", "["),
        (r"\\right\]", "]"),
        (r"\\lvert", "|"),
        (r"\\rvert", "|"),
        (r"\\mathcal\{N\}", "N"),
        (r"\\mathbb\{Q\}", "Q"),
        (r"\\text\{([^}]*)\}", r"\1"),
        (r"\\mathbf\{([^}]*)\}", r"\1"),
        (r"\\sqrt\{([^}]*)\}", r"√(\1)"),
        (r"\\partial", "∂"),
        (r"\\sum", "Σ"),
        (r"\\bar\{([A-Za-z])\}", "\\1\u0304"),
        (r"\\pm", "±"),
        (r"\\sim", "~"),
        (r"\\times", "×"),
        (r"\\approx", "≈"),
        (r"\\in", "∈"),
        (r"\\ge", "≥"),
        (r"\\le", "≤"),
        (r"\\to", "→"),
        (r"\\cdot", "·"),
        (r"\\dots", "…"),
        (r"\\ln", "ln"),
        (r"\\lambda", "λ"),
        (r"\\sigma", "σ"),
        (r"\\phi", "φ"),
        (r"\\beta", "β"),
        (r"\\alpha", "α"),
        (r"\\varepsilon", "ε"),
        (r"\\rho", "ρ"),
        (r"\\Delta", "Δ"),
        (r"\\mu", "μ"),
        (r"\\quad", "   "),
        (r"\\\{", "{"),
        (r"\\\}", "}"),
        (r"\\_", "_"),
        (r"\\,", " "),
        (r"\{,\}", ","),
        (r"\\%", "%"),
    ]

    def _clean_inner(m):
        s = m.group(1)
        s = s.replace(r"\{", "__LBRACE__").replace(r"\}", "__RBRACE__")
        s = _replace_frac(s)
        for pat, rep in replacements:
            s = re.sub(pat, rep, s)
        s = re.sub(r"_\{([^}]*)\}", r"_\1", s)
        s = re.sub(r"\^\{([^}]*)\}", r"^\1", s)
        s = s.replace("{", "").replace("}", "")
        s = s.replace("__LBRACE__", "{").replace("__RBRACE__", "}")
        return s

    out = re.sub(r"\$\$(.*?)\$\$", _clean_inner, out, flags=re.DOTALL)
    out = re.sub(r"\$([^$\n]+?)\$", _clean_inner, out)
    out = out.replace(LIT_DOLLAR, "$")
    out = re.sub(r"\uFFF1(\d+)\uFFF2", lambda m: code_spans[int(m.group(1))], out)
    return out


def add_formatted_runs(p, text: str, base_size=10.5, base_color=RGBColor(0x1A, 0x1A, 0x1A)):
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos : m.start()])
            r.font.name = "Georgia"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        elif tok.startswith("*") and tok.endswith("*"):
            r = p.add_run(tok[1:-1])
            r.italic = True
            r.font.name = "Georgia"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        elif tok.startswith("`") and tok.endswith("`"):
            r = p.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(base_size - 1.0)
            r.font.color.rgb = RGBColor(0x2B, 0x3A, 0x4A)
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.name = "Georgia"
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="333333"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="333333"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0D0D0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def build_docx(md_text: str):
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.95)
        sec.bottom_margin = Inches(0.95)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or line.strip() == "---":
            i += 1
            continue

        if line.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(line[2:].strip())
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(15.5)
            r.font.color.rgb = RGBColor(0x11, 0x22, 0x33)
            i += 1
            continue

        if (line.startswith("**Dr. ") or line.startswith("*Independent Researcher")
                or line.startswith("December 2026")):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            add_formatted_runs(p, line, base_size=10.5 if line.startswith("**Dr.") else 9.5, base_color=RGBColor(0x33, 0x33, 0x33))
            i += 1
            continue

        if line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(line[3:].strip())
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(12.5)
            r.font.color.rgb = RGBColor(0x11, 0x22, 0x33)
            i += 1
            continue

        if line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(line[4:].strip())
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(11)
            r.font.color.rgb = RGBColor(0x22, 0x33, 0x44)
            i += 1
            continue

        img_m = re.match(r"^!\[(.*?)\]\((.*?)\)$", line.strip())
        if img_m:
            cap, rel_path = img_m.group(1), img_m.group(2)
            rel_clean = rel_path.lstrip("./").replace("../", "")
            full_img = os.path.join(ROOT, rel_clean.replace("/", os.sep))
            if os.path.exists(full_img):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(8)
                p_img.paragraph_format.space_after = Pt(2)
                p_img.add_run().add_picture(full_img, width=Inches(6.2))
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_after = Pt(10)
                rc = p_cap.add_run(cap)
                rc.italic = True
                rc.font.name = "Georgia"
                rc.font.size = Pt(9)
                rc.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
            i += 1
            continue

        if line.strip().startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            headers = [clean_math_text(c.strip()) for c in tbl_lines[0].strip("|").split("|")]
            rows = [[clean_math_text(c.strip()) for c in rl.strip("|").split("|")] for rl in tbl_lines[2:]]
            table = doc.add_table(rows=1 + len(rows), cols=len(headers))
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_borders(table)
            for j, h in enumerate(headers):
                cell = table.rows[0].cells[j]
                set_cell_shading(cell, "EEF2F6")
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                add_formatted_runs(p, f"**{h}**", base_size=8.5)
            for r_idx, row_vals in enumerate(rows):
                for j in range(min(len(row_vals), len(headers))):
                    cell = table.rows[r_idx + 1].cells[j]
                    if r_idx % 2 == 1:
                        set_cell_shading(cell, "FAFBFD")
                    p = cell.paragraphs[0]
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    add_formatted_runs(p, row_vals[j], base_size=8.5)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(4)
            continue

        list_m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if list_m:
            indent_len = len(list_m.group(1))
            marker = list_m.group(2)
            body = clean_math_text(list_m.group(3))
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.28 + 0.15 * (indent_len // 2))
            p.paragraph_format.first_line_indent = Inches(-0.18)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            prefix = "•  " if marker in ("-", "*") else f"{marker} "
            r_pre = p.add_run(prefix)
            r_pre.bold = True
            r_pre.font.name = "Georgia"
            r_pre.font.size = Pt(10)
            add_formatted_runs(p, body, base_size=10)
            i += 1
            continue

        para_parts = [line.strip()]
        i += 1
        while i < len(lines):
            nxt = lines[i].rstrip()
            if (not nxt.strip() or nxt.strip() == "---" or nxt.startswith("#")
                or nxt.strip().startswith("|") or re.match(r"^(\s*)([-*]|\d+\.)\s+", nxt)
                or re.match(r"^!\[(.*?)\]\((.*?)\)$", nxt.strip())):
                break
            para_parts.append(nxt.strip())
            i += 1
        full_para = clean_math_text(" ".join(para_parts))
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.2
        add_formatted_runs(p, full_para, base_size=10.5)

    doc.save(DOCX_PATH)
    print(f"Saved DOCX: {DOCX_PATH}")


def build_html_and_pdf(md_text: str):
    pre_html = md_text.replace(r"\lvert", "&#124;").replace(r"\rvert", "&#124;")
    # Protect pipe inside math on markdown table rows
    safe_lines = []
    for ln in pre_html.splitlines():
        if ln.strip().startswith("|"):
            ln = ln.replace(r"\left|", "&#124;").replace(r"\right|", "&#124;")
        safe_lines.append(ln)
    cleaned = clean_math_text("\n".join(safe_lines))
    # Also escape raw | inside table cells if inside $...$ (already handled above)
    html_body = markdown.markdown(cleaned, extensions=["tables", "fenced_code", "sane_lists"])
    fig_dir_url = "file:///" + FIG_DIR.replace("\\", "/")
    html_body = html_body.replace('src="../figures/', f'src="{fig_dir_url}/')
    html_body = html_body.replace('src="figures/', f'src="{fig_dir_url}/')

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Do Prediction Markets Price Digital Options Efficiently? Evidence from Polymarket, Deribit, and CME Fed Funds Futures</title>
<style>
  @page {{ size: A4; margin: 22mm 20mm 22mm 20mm; }}
  body {{ font-family: Georgia, "Times New Roman", serif; font-size: 10.5pt; line-height: 1.5; color: #1a1a1a; max-width: 780px; margin: 0 auto; }}
  h1 {{ font-size: 15.5pt; text-align: center; color: #112233; margin-bottom: 6px; line-height: 1.3; }}
  h1 + p {{ text-align: center; color: #333; font-size: 9.5pt; margin-top: 0; }}
  h2 {{ font-size: 12.5pt; color: #112233; border-bottom: 1px solid #d0d7de; padding-bottom: 3px; margin-top: 20px; page-break-after: avoid; }}
  h3 {{ font-size: 11pt; color: #223344; margin-top: 14px; page-break-after: avoid; }}
  p {{ text-align: justify; margin: 7px 0; }}
  code {{ font-family: Consolas, monospace; font-size: 9pt; background: #f4f6f8; padding: 1px 4px; border-radius: 3px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 8.5pt; page-break-inside: avoid; }}
  th, td {{ border-bottom: 1px solid #d8dee4; padding: 5px 6px; text-align: left; }}
  th {{ background-color: #eef2f6; border-top: 1.5px solid #333; border-bottom: 1.5px solid #333; font-weight: bold; }}
  tr:nth-child(even) td {{ background-color: #fafbfd; }}
  img {{ display: block; max-width: 100%; height: auto; margin: 12px auto 4px auto; page-break-inside: avoid; }}
  hr {{ border: none; border-top: 1px solid #d0d7de; margin: 14px 0; }}
  ul, ol {{ margin: 6px 0 10px 20px; }}
  li {{ margin-bottom: 4px; }}
</style>
</head>
<body>
{html_body}
</body>
</html>
"""
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Saved HTML: {HTML_PATH}")

    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    html_uri = "file:///" + HTML_PATH.replace("\\", "/")
    res = subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={PDF_PATH}", html_uri], capture_output=True, text=True, timeout=60)
    if res.returncode != 0 or not os.path.exists(PDF_PATH):
        raise RuntimeError(f"Edge PDF failed: {res.returncode} {res.stderr}")
    print(f"Saved PDF: {PDF_PATH}")


if __name__ == "__main__":
    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_text = f.read()
    build_docx(md_text)
    build_html_and_pdf(md_text)
