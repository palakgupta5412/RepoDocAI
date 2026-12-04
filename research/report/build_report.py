"""Build the minor project report from the template docx (pass 1).

Keeps everything before 'CHAPTER 1' (cover-side pages, declaration, certificate, acknowledgement, abstract),
replaces everything from Chapter 1 onwards with the generated chapters, rebuilds the lists of figures/tables,
removes the abbreviation/symbol lists, and applies the university format (margins, footers, heading sizes).
Pass 2 (finalize_report.py) lets Word update the table of contents and fill page numbers.
"""
import re
import struct
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ch1, ch2, ch3, ch4, ch5, ch6, ch7  # noqa: E402
from dsl import REFS  # noqa: E402

SRC = Path(r'C:/Users/Palak Gupta/Desktop/Palaks version in porceess.docx')
OUT = HERE / 'pass1.docx'
FIG_DIR = HERE / 'figures'
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{%s}' % W_NS
NSW = {'w': W_NS}
TEXT_W = 8306  # twips between margins (A4, left 1.5 in, right 1 in)
DEPARTMENT = 'DEPARTMENT OF INFORMATION TECHNOLOGY'

zin = zipfile.ZipFile(SRC)
files = {n: zin.read(n) for n in zin.namelist()}
order = zin.namelist()
root = etree.fromstring(files['word/document.xml'])
body = root.find('w:body', NSW)
NSMAP_DECL = ' '.join(f'xmlns:{k}="{v}"' for k, v in root.nsmap.items() if k)


def frag(xml):
    wrap = etree.fromstring(f'<root {NSMAP_DECL}>{xml}</root>')
    return list(wrap)


def ptext(el):
    return ''.join(el.itertext()).strip() if el.tag == W + 'p' else ''


def pstyle(el):
    s = el.find('w:pPr/w:pStyle', NSW)
    return s.get(W + 'val') if s is not None else None


def is_empty_p(el):
    return el.tag == W + 'p' and not ptext(el) and el.find('.//w:drawing', NSW) is None and el.find('.//w:sectPr', NSW) is None \
        and el.find('.//w:fldChar', NSW) is None and el.find('.//{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent') is None


def children():
    return list(body)


def find_p(text, style=None, start=0):
    kids = children()
    for i in range(start, len(kids)):
        el = kids[i]
        if el.tag == W + 'p' and ptext(el) == text and (style is None or pstyle(el) == style):
            return i
    raise KeyError(text)


# ------------------------------------------------------------------ citations
all_blocks = []
for m in (ch1, ch2, ch3, ch4, ch5, ch6, ch7):
    all_blocks.extend(m.BLOCKS)

cite_order = []


def scan(text):
    for key in re.findall(r'\[\[(\w+)\]\]', text):
        if key not in cite_order:
            cite_order.append(key)


for b in all_blocks:
    if b[0] in ('p', 'h1', 'h2', 'h3'):
        scan(b[1])
    elif b[0] in ('ul', 'ol'):
        for t in b[1]:
            scan(t)
    elif b[0] == 'fig':
        scan(b[4])
    elif b[0] == 'tbl':
        scan(b[2])
cite_no = {k: i + 1 for i, k in enumerate(cite_order)}
unused = [k for k in REFS if k not in cite_no]
assert not unused, f'references defined but never cited: {unused}'


def cite(text):
    return re.sub(r'\[\[(\w+)\]\]', lambda m: f'[{cite_no[m.group(1)]}]', text)


# ------------------------------------------------------------------ xml builders
def rpr(bold=False, italic=False, code=False, size=None):
    parts = []
    if code:
        parts.append('<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>')
    if bold:
        parts.append('<w:b/><w:bCs/>')
    if italic:
        parts.append('<w:i/><w:iCs/>')
    if size or code:
        sz = size or 21
        parts.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    return f'<w:rPr>{"".join(parts)}</w:rPr>' if parts else ''


def runs(text, size=None, bold=False):
    text = cite(text)
    out = []
    state = {'b': bold, 'i': False, 'code': False}
    for tok in re.split(r'(\{/?(?:b|i|code)\})', text):
        if not tok:
            continue
        m = re.fullmatch(r'\{(/?)(b|i|code)\}', tok)
        if m:
            state[m.group(2)] = (m.group(1) == '')
            continue
        out.append(f'<w:r>{rpr(state["b"], state["i"], state["code"], size)}<w:t xml:space="preserve">{escape(tok)}</w:t></w:r>')
    return ''.join(out)


def para(text, kind):
    if kind == 'h1':
        return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{runs(text)}</w:p>'
    if kind == 'h2':
        return f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>{runs(text)}</w:p>'
    if kind == 'h3':
        return f'<w:p><w:pPr><w:pStyle w:val="Heading3"/><w:rPr><w:i w:val="0"/><w:iCs w:val="0"/></w:rPr></w:pPr>{runs(text)}</w:p>'
    return f'<w:p><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>{runs(text)}</w:p>'


def bullet(text):
    return ('<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>'
            f'<w:spacing w:after="60" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>{runs(text)}</w:p>')


media_added = []
rels_added = []
_docpr = [7000]


def png_size(path):
    b = path.read_bytes()
    return struct.unpack('>II', b[16:24])


def figure(num, fname, width_in, caption):
    path = FIG_DIR / fname
    w_px, h_px = png_size(path)
    cx = int(width_in * 914400)
    cy = int(cx * h_px / w_px)
    rid = f'rIdRep{len(rels_added) + 1}'
    target = f'media/rep_{fname}'
    media_added.append((f'word/{target}', path.read_bytes()))
    rels_added.append((rid, target))
    _docpr[0] += 1
    cap = escape(cite(caption))
    drawing = (
        f'<w:r><w:rPr><w:noProof/></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{_docpr[0]}" name="{fname}" descr="{cap}" title="{cap}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="{fname}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    img_p = ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>' + drawing + '</w:p>')
    cap_p = ('<w:p><w:pPr><w:spacing w:before="0" w:after="200" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>'
             f'<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:t xml:space="preserve">{cap}</w:t></w:r></w:p>')
    return img_p + cap_p


def table(num, caption, header, rows, widths, font):
    cap_p = ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="100" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>'
             f'<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:t xml:space="preserve">TABLE {num}: {escape(caption)}</w:t></w:r></w:p>')
    total = sum(widths)
    ncol = len(widths)

    def cell(text, w, bold=False, align='left', span=1, fill=None, keep=False):
        tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>'
        if span > 1:
            tcpr += f'<w:gridSpan w:val="{span}"/>'
        if fill:
            tcpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
        tcpr += '<w:vAlign w:val="center"/>'
        return (f'<w:tc><w:tcPr>{tcpr}</w:tcPr><w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="20" w:after="20" w:line="252" w:lineRule="auto"/><w:jc w:val="{align}"/></w:pPr>'
                f'<w:r><w:rPr>{"<w:b/><w:bCs/>" if bold else ""}<w:sz w:val="{font}"/><w:szCs w:val="{font}"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p></w:tc>')

    xml = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
           f'<w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
           '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
           '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>']
    xml.append('<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' + ''.join(cell(h, widths[i], True, 'center', fill='E7E6E6', keep=True) for i, h in enumerate(header)) + '</w:tr>')
    for n_row, r in enumerate(rows):
        keep = n_row < 2
        if isinstance(r, tuple) and r[0] == 'section':
            xml.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' + cell(r[1], total, True, 'left', span=ncol, fill='F2F2F2', keep=True) + '</w:tr>')
        else:
            xml.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' + ''.join(cell(c, widths[i], False, 'left' if i == 0 else 'center', keep=keep) for i, c in enumerate(r)) + '</w:tr>')
    xml.append('</w:tbl>')
    return cap_p + ''.join(xml) + '<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>'


def equation(text, label):
    return (f'<w:p><w:pPr><w:tabs><w:tab w:val="center" w:pos="{TEXT_W // 2}"/><w:tab w:val="right" w:pos="{TEXT_W}"/></w:tabs>'
            '<w:spacing w:before="120" w:after="160"/></w:pPr><w:r><w:tab/></w:r>'
            f'<w:r><w:rPr><w:i/><w:iCs/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
            f'<w:r><w:tab/><w:t>{escape(label)}</w:t></w:r></w:p>')


def code_block(lines):
    out = []
    for i, line in enumerate(lines):
        keep = '<w:keepNext/>' if i < len(lines) - 1 else ''
        out.append(f'<w:p><w:pPr>{keep}<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="200"/><w:jc w:val="left"/>'
                   '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/></w:pPr>'
                   f'<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>'
                   f'<w:t xml:space="preserve">{escape(line) if line else " "}</w:t></w:r></w:p>')
    out.append('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')
    return ''.join(out)


def references():
    out = ['<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>REFERENCES</w:t></w:r></w:p>']
    for key in cite_order:
        pre, ital, post = REFS[key]
        n = cite_no[key]
        sz = '<w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-IN"/>'
        out.append(
            '<w:p><w:pPr><w:pStyle w:val="BodyText"/><w:spacing w:line="360" w:lineRule="auto"/>'
            f'<w:rPr>{sz}</w:rPr></w:pPr>'
            f'<w:r><w:rPr>{sz}</w:rPr><w:t xml:space="preserve">[{n}] {escape(pre)}</w:t></w:r>'
            f'<w:r><w:rPr><w:i/><w:iCs/>{sz}</w:rPr><w:t xml:space="preserve">{escape(ital)}</w:t></w:r>'
            f'<w:r><w:rPr>{sz}</w:rPr><w:t xml:space="preserve">{escape(post)}</w:t></w:r></w:p>')
    return ''.join(out)


# ------------------------------------------------------------------ assemble chapters
chapter_xml = []
captions_fig, captions_tbl = [], []
sequence = list(ch1.BLOCKS + ch2.BLOCKS + ch3.BLOCKS + ch4.BLOCKS + ch5.BLOCKS + ch6.BLOCKS)
for b in sequence + ['REFS'] + list(ch7.BLOCKS):
    if b == 'REFS':
        chapter_xml.append(references())
        continue
    k = b[0]
    if k in ('h1', 'h2', 'h3', 'p'):
        chapter_xml.append(para(b[1], k))
    elif k == 'ul':
        chapter_xml.extend(bullet(t) for t in b[1])
    elif k == 'fig':
        chapter_xml.append(figure(b[1], b[2], b[3], b[4]))
        captions_fig.append((b[1], re.sub(r'^Figure [\d.]+:\s*', '', cite(b[4]))))
    elif k == 'tbl':
        chapter_xml.append(table(*b[1:]))
        captions_tbl.append((b[1], b[2]))
    elif k == 'eq':
        chapter_xml.append(equation(b[1], b[2]))
    elif k == 'code':
        chapter_xml.append(code_block(b[1]))
    else:
        raise ValueError(k)

# ------------------------------------------------------------------ front matter surgery
kids = children()
i_ch1 = find_p('CHAPTER 1: INTRODUCTION', 'Heading1')
final_sectpr = kids[-1]
assert final_sectpr.tag == W + 'sectPr'
for el in kids[i_ch1:-1]:
    body.remove(el)
for el in frag(''.join(chapter_xml)):
    final_sectpr.addprevious(el)

# remove abbreviation + symbol lists
i_abbr = find_p('LIST OF ABBREVIATIONS', 'PrelimHeading')
i_toc = find_p('TABLE OF CONTENTS', 'PrelimHeading')
kids = children()
for el in kids[i_abbr:i_toc]:
    body.remove(el)

# list of figures / tables: replace entries
LEFT_TAB = 1500


def list_entry(label, title, page):
    return ('<w:p><w:pPr><w:tabs><w:tab w:val="left" w:pos="1500"/>'
            f'<w:tab w:val="right" w:pos="{TEXT_W}"/></w:tabs><w:spacing w:before="30" w:after="30" w:line="276" w:lineRule="auto"/>'
            '<w:ind w:left="1500" w:right="700" w:hanging="1500"/></w:pPr>'
            f'<w:r><w:t>{escape(label)}</w:t></w:r><w:r><w:tab/><w:t xml:space="preserve">{escape(title)}</w:t></w:r>'
            f'<w:r><w:tab/><w:t>{page}</w:t></w:r></w:p>')


def replace_between(start_text, end_text, new_xml):
    i0 = find_p(start_text, 'PrelimHeading')
    i1 = find_p(end_text, 'PrelimHeading')
    kids = children()
    for el in kids[i0 + 1:i1]:
        body.remove(el)
    anchor = children()[i0]
    for el in reversed(frag(new_xml)):
        anchor.addnext(el)


replace_between('LIST OF FIGURES', 'LIST OF TABLES', ''.join(list_entry(f'Figure {n}', t, 0) for n, t in captions_fig))
replace_between('LIST OF TABLES', 'TABLE OF CONTENTS', ''.join(list_entry(f'Table {n}', t, 0) for n, t in captions_tbl))

# static contents entries + TOC field
i_toc = find_p('TABLE OF CONTENTS', 'PrelimHeading')
kids = children()
i_field = next(i for i in range(i_toc + 1, len(kids)) if kids[i].find('.//w:instrText', NSW) is not None)
i_sect = next(i for i in range(i_field, len(kids)) if kids[i].find('.//w:sectPr', NSW) is not None)
sect_p = kids[i_sect]
for el in kids[i_toc + 1:i_sect]:
    body.remove(el)
for r in sect_p.findall('w:r', NSW):  # drop the old field-end run that lived in the section-break paragraph
    if r.find('w:fldChar', NSW) is not None:
        sect_p.remove(r)

STATIC = ['CANDIDATE\u2019S DECLARATION', 'CERTIFICATE', 'ACKNOWLEDGEMENT', 'ABSTRACT', 'LIST OF FIGURES', 'LIST OF TABLES', 'TABLE OF CONTENTS']


def static_entry(text):
    rp = '<w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>'
    return (f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{TEXT_W}"/></w:tabs><w:spacing w:before="20" w:after="20" w:line="276" w:lineRule="auto"/></w:pPr>'
            f'<w:r>{rp}<w:t>{escape(text)}</w:t></w:r><w:r>{rp}<w:tab/><w:t>ii</w:t></w:r></w:p>')


toc_field = ('<w:p><w:pPr><w:pStyle w:val="TOC1"/><w:spacing w:before="200" w:after="80"/></w:pPr>'
             '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText></w:r>'
             '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Right-click and choose Update Field to build the table of contents.</w:t></w:r>'
             '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
toc_heading = children()[find_p('TABLE OF CONTENTS', 'PrelimHeading')]
for el in reversed(frag(''.join(static_entry(t) for t in STATIC) + toc_field)):
    toc_heading.addnext(el)

# remove blank padding paragraphs that used to push content to the next page, and add explicit page breaks
kids = children()
for i, el in enumerate(kids):
    if el.tag != W + 'p':
        continue
    t = ptext(el)
    pp = el.find('w:pPr', NSW)
    has_pb = pp is not None and pp.find('w:pageBreakBefore', NSW) is not None
    if t == 'ACKNOWLEDGEMENT' and not has_pb:
        pp.insert(0, etree.fromstring(f'<w:pageBreakBefore xmlns:w="{W_NS}"/>'))
        has_pb = True
    if has_pb:
        j = i - 1
        while j >= 0 and is_empty_p(kids[j]):
            body.remove(kids[j])
            j -= 1
# declaration page: remove padding paragraphs before the signature line so the page does not overflow after the margin change
kids = children()
for i, el in enumerate(kids):
    if el.tag == W + 'p' and ptext(el).startswith('Project Coordinator') and 'Signature' in ptext(el):
        removed = 0
        j = i - 1
        while j >= 0 and is_empty_p(kids[j]) and removed < 5:
            body.remove(kids[j])
            removed += 1
            j -= 1
        break
# acknowledgement named the student as the guide; use the guide named on the declaration and certificate pages
for t_el in body.iter(W + 't'):
    if t_el.text == 'Palak Gupta, Assistant Professor':
        t_el.text = 'Dr. Meena Siwach, Assistant Professor'
# signature line: use a right tab instead of runs of spaces so that it fits the narrower text width
for el in children():
    if el.tag == W + 'p' and ptext(el).startswith('Project Coordinator') and 'Signature' in ptext(el):
        new = frag(
            f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{TEXT_W}"/></w:tabs><w:spacing w:line="360" w:lineRule="auto"/></w:pPr>'
            '<w:r><w:rPr><w:b/></w:rPr><w:t>Project Coordinator</w:t></w:r>'
            '<w:r><w:rPr><w:b/></w:rPr><w:tab/><w:t>(Signature of External Examiner)</w:t></w:r></w:p>')[0]
        el.addprevious(new)
        body.remove(el)
        break
# drop stale layout hints
for lr in body.iter(W + 'lastRenderedPageBreak'):
    lr.getparent().remove(lr)

# page geometry: left 1.5in, right/top/bottom 1.0in (university format); first section numbered ii.. (cover page = i)
for sp in body.iter(W + 'sectPr'):
    mar = sp.find('w:pgMar', NSW)
    mar.set(W + 'top', '1440')
    mar.set(W + 'bottom', '1440')
    mar.set(W + 'left', '2160')
    mar.set(W + 'right', '1440')
    mar.set(W + 'footer', '720')
    pn = sp.find('w:pgNumType', NSW)
    if pn is not None and pn.get(W + 'fmt') == 'lowerRoman':
        pn.set(W + 'start', '2')

# ------------------------------------------------------------------ styles
st = etree.fromstring(files['word/styles.xml'])
for s in st.findall('w:style', NSW):
    sid = s.get(W + 'styleId')
    if sid == 'Heading1':
        s.find('w:pPr/w:jc', NSW).set(W + 'val', 'left')
    if sid == 'Heading2':
        rp = s.find('w:rPr', NSW)
        for tag in ('sz', 'szCs'):
            rp.append(etree.fromstring(f'<w:{tag} xmlns:w="{W_NS}" w:val="28"/>'))
files['word/styles.xml'] = etree.tostring(st, xml_declaration=True, encoding='UTF-8', standalone=True)

# ------------------------------------------------------------------ footers
def footer_xml(old):
    f = etree.fromstring(old)
    for p in f.findall('w:p', NSW):
        f.remove(p)
    rp = '<w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'
    new = (f'<w:p xmlns:w="{W_NS}"><w:pPr><w:tabs><w:tab w:val="right" w:pos="{TEXT_W}"/></w:tabs><w:spacing w:after="0"/></w:pPr>'
           f'<w:r>{rp}<w:t>{DEPARTMENT}</w:t></w:r><w:r>{rp}<w:tab/></w:r>'
           f'<w:r>{rp}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rp}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
           f'<w:r>{rp}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{rp}<w:t>1</w:t></w:r><w:r>{rp}<w:fldChar w:fldCharType="end"/></w:r></w:p>')
    f.append(etree.fromstring(new))
    return etree.tostring(f, xml_declaration=True, encoding='UTF-8', standalone=True)


files['word/footer1.xml'] = footer_xml(files['word/footer1.xml'])
files['word/footer2.xml'] = footer_xml(files['word/footer2.xml'])

# ------------------------------------------------------------------ package: rels, media, orphan cleanup
rels = etree.fromstring(files['word/_rels/document.xml.rels'])
RELNS = 'http://schemas.openxmlformats.org/package/2006/relationships'
for rid, target in rels_added:
    e = etree.SubElement(rels, '{%s}Relationship' % RELNS)
    e.set('Id', rid)
    e.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
    e.set('Target', target)
doc_xml = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
used = set(re.findall(rb'r:(?:embed|id|link)="(rId[\w]+)"', doc_xml))
for e in list(rels):
    if e.get('Type', '').endswith('/image') and e.get('Id').encode() not in used:
        rels.remove(e)
        files.pop('word/' + e.get('Target'), None)
files['word/_rels/document.xml.rels'] = etree.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True)
files['word/document.xml'] = doc_xml
for name, data in media_added:
    files[name] = data
    if name not in order:
        order.append(name)

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in order:
        if name in files:
            z.writestr(name, files[name])
print(f'pass 1 written: {OUT}  figures={len(captions_fig)} tables={len(captions_tbl)} references={len(cite_order)}')
print('citation order:', ', '.join(f'[{cite_no[k]}] {k}' for k in cite_order))
