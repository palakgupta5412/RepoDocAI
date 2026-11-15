from pathlib import Path
import re, json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'research/PAPER_DRAFT.md').read_text(encoding='utf-8')
doc=Document(); sec=doc.sections[0]
sec.top_margin=Inches(.7); sec.bottom_margin=Inches(.65); sec.left_margin=Inches(.82); sec.right_margin=Inches(.82)
normal=doc.styles['Normal']; normal.font.name='Times New Roman'; normal.font.size=Pt(10.5); normal.paragraph_format.space_after=Pt(5); normal.paragraph_format.line_spacing=1.05
for name,size in [('Title',20),('Heading 1',14),('Heading 2',11)]:
 s=doc.styles[name]; s.font.name='Times New Roman'; s.font.size=Pt(size); s.font.color.rgb=RGBColor(0,0,0); s.font.bold=True; s.paragraph_format.keep_with_next=True
doc.styles['Caption'].font.name='Times New Roman'; doc.styles['Caption'].font.size=Pt(9)
title=doc.add_paragraph(style='Title'); title.alignment=WD_ALIGN_PARAGRAPH.CENTER; title.add_run('RepoDocAI: Structured Evidence Selection for Repository Documentation')
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('Palak Gupta\n').bold=True; p.add_run('Minor Project Research Paper\nAffiliation and mentor details to be completed by the author')
sub=doc.add_paragraph(); sub.alignment=WD_ALIGN_PARAGRAPH.CENTER; sub.add_run('Implementation and preliminary evaluation').italic=True

def shade(cell,color):
 pr=cell._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),color); pr.append(sh)
def add_table(headers,rows,widths=None):
 t=doc.add_table(rows=1, cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'
 for i,h in enumerate(headers):
  c=t.rows[0].cells[i]; c.text=h; shade(c,'D9E2F3')
  for r in c.paragraphs[0].runs:r.bold=True
 for row in rows:
  cells=t.add_row().cells
  for i,v in enumerate(row): cells[i].text=str(v); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 return t

lines=src.splitlines(); in_refs=False; i=0
while i<len(lines):
 line=lines[i].strip()
 if not line: i+=1; continue
 if line=='RepoDocAI: Structured Evidence Selection for Repository Documentation': i+=1; continue
 if line.startswith('Implementation report and preliminary'): i+=1; continue
 if line.startswith('Draft for mentor'): i+=1; continue
 if line=='Abstract':
  doc.add_heading('Abstract',2); i+=1; buf=[]
  while i<len(lines) and lines[i].strip() and not re.match(r'^\d+\.',lines[i].strip()): buf.append(lines[i].strip()); i+=1
  q=doc.add_paragraph(' '.join(buf)); q.paragraph_format.first_line_indent=Inches(.2); continue
 if line.startswith('Keywords:'):
  p=doc.add_paragraph(); p.add_run('Keywords: ').bold=True;p.add_run(line.split(':',1)[1].strip());i+=1;continue
 if re.match(r'^\d+\. ',line):
  doc.add_heading(line,1); i+=1; continue
 if line.startswith('|'):
  tablelines=[]
  while i<len(lines) and lines[i].strip().startswith('|'):
   cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
   if not all(re.fullmatch(r'[-: ]+',x or '-') for x in cells): tablelines.append(cells)
   i+=1
  if tablelines:
   add_table(tablelines[0],tablelines[1:])
  continue
 if line.startswith('RQ'):
  p=doc.add_paragraph(line);p.paragraph_format.left_indent=Inches(.15);i+=1;continue
 if line.startswith('[') and re.match(r'^\[\d+\]',line):
  p=doc.add_paragraph(line);p.paragraph_format.left_indent=Inches(.2);p.paragraph_format.first_line_indent=Inches(-.2);i+=1;continue
 if line.startswith('Reproducibility artifacts'):
  doc.add_heading(line,2);i+=1;continue
 if line.startswith('Status:'):
  doc.add_paragraph(line);i+=1;continue
 # Section captions and figure labels get a compact caption style.
 if line.startswith(('Diagnostic |','Table ' ,'Fig. ')):
  p=doc.add_paragraph(line,style='Caption');i+=1;continue
 p=doc.add_paragraph(line)
 if line.startswith('RQ') or line.startswith('Keywords'): p.paragraph_format.keep_together=True
 i+=1

# Insert actual data figures as a clear research table and pipeline schematic.
doc.add_page_break(); doc.add_heading('Figures and recorded measurements',1)
doc.add_paragraph('Figure 1. RepoDocAI processing pipeline. The analysis cache avoids repeated scanning for an unchanged commit; a fresh clone still identifies the current revision.')
p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('GitHub URL → shallow clone and commit → bounded scan / analysis cache → mode-aware evidence → Gemini generation → Markdown and metrics').bold=True
doc.add_paragraph('Table 1. Recorded preliminary measurements from the project artifacts.')
add_table(['Measure','Baseline / cold','Improved / warm','Interpretation'],[
 ['Evidence fact occurrences','2 / 27 (7.41%)','27 / 27 (100%)','+92.59 percentage points in synthetic prompt-evidence recovery'],
 ['Analysis median','27.915 ms','0.154 ms','~181.6× stage speedup; excludes clone and model'],
 ['Minified frontend entry','720.77 kB','321.35 kB','55.42% smaller build entry'],
 ['Gzip frontend entry','228.76 kB','99.29 kB','56.60% smaller build entry']])
doc.add_paragraph('Figure 2. Relative comparison of recorded values. Each pair uses its own unit; bundle size and analysis latency must not be merged into one score.')
add_table(['Series','Before','After','Unit'],[['Evidence recovery',7.41,100,'%'],['Analysis median',27.915,.154,'ms'],['Minified entry',720.77,321.35,'kB'],['Gzip entry',228.76,99.29,'kB']])
doc.add_paragraph('These values are transcribed from the saved raw project results. Evidence cases reuse the same three facts across modes. Cache timings are local stage measurements. Bundle sizes are build artifacts. None measures generated-document accuracy or successful end-to-end generation.')
doc.add_heading('Author completion checklist',1)
for x in ['Add college, department, mentor, enrollment number, and submission date.','Verify every reference and required college formatting rule with the supervisor.','Run a valid-key live demo and save successful outputs, stage metrics, and failures.','For stronger quality claims, evaluate pinned held-out repositories with source-verified facts and independent scoring.']:
 doc.add_paragraph(x,style='List Bullet')
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;footer.add_run('RepoDocAI | Minor Project Research Paper')
out=ROOT/'output/documents/RepoDocAI_Minor_Project_Research_Paper.docx';out.parent.mkdir(parents=True,exist_ok=True);doc.save(out);print(out)
