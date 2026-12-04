"""Pass 2: open pass1.docx in Word, update the table of contents, write real page numbers into the
lists of figures/tables and the front contents list, save the final docx and a PDF copy.
Run with the project virtual environment (needs pywin32):  .venv/Scripts/python.exe research/report/finalize_report.py
"""
import re
import sys
import time
from pathlib import Path

import win32com.client

HERE = Path(__file__).resolve().parent
SRC = HERE / 'pass1.docx'
FINAL = HERE / 'RepoDocAI_Minor_Project_Report.docx'
PDF = HERE / 'RepoDocAI_Minor_Project_Report.pdf'
WD_ADJ_PAGE = 1  # wdActiveEndAdjustedPageNumber


def roman(n):
    vals = [(10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]
    out = ''
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def clean(t):
    return t.replace('\r', '').replace('\x07', '').strip()


def collect(doc):
    """Return page labels for front headings, figure captions and table captions."""
    front_names = ['CANDIDATE’S DECLARATION', 'CERTIFICATE', 'ACKNOWLEDGEMENT', 'ABSTRACT', 'LIST OF FIGURES', 'LIST OF TABLES', 'TABLE OF CONTENTS']
    front, figs, tbls = {}, {}, {}
    n = doc.Paragraphs.Count
    for i in range(1, n + 1):
        p = doc.Paragraphs(i)
        t = clean(p.Range.Text)
        if not t:
            continue
        if t in front_names and t not in front:
            front[t] = roman(int(p.Range.Information(WD_ADJ_PAGE)))
            continue
        m = re.match(r'^Figure (\d+\.\d+):', t)
        if m:
            figs[m.group(1)] = int(p.Range.Information(WD_ADJ_PAGE))
            continue
        m = re.match(r'^TABLE (\d+\.\d+):', t)
        if m:
            tbls[m.group(1)] = int(p.Range.Information(WD_ADJ_PAGE))
    return front, figs, tbls


def set_last_token(doc, p, value):
    r = p.Range
    text = r.Text
    idx = text.rfind('\t')
    start = r.Start + idx + 1
    end = r.End - 1  # exclude paragraph mark
    doc.Range(start, end).Text = str(value)


def fill(doc, front, figs, tbls):
    for i in range(1, doc.Paragraphs.Count + 1):
        p = doc.Paragraphs(i)
        t = p.Range.Text
        m = re.match(r'^Figure (\d+\.\d+)\t', t)
        if m and m.group(1) in figs:
            set_last_token(doc, p, figs[m.group(1)])
            continue
        m = re.match(r'^Table (\d+\.\d+)\t', t)
        if m and m.group(1) in tbls:
            set_last_token(doc, p, tbls[m.group(1)])
            continue
        head = clean(t).split('\t')[0]
        if '\t' in t and head in front:
            set_last_token(doc, p, front[head])


word = win32com.client.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(SRC), False, False, False)
    prev = None
    for round_ in range(4):
        doc.TablesOfContents(1).Update()
        doc.Repaginate()
        front, figs, tbls = collect(doc)
        state = (tuple(sorted(front.items())), tuple(sorted(figs.items())), tuple(sorted(tbls.items())))
        print(f'round {round_}: pages={doc.ComputeStatistics(2)} front={front} figs={len(figs)} tables={tbls}')
        if state == prev:
            break
        fill(doc, front, figs, tbls)
        prev = state
    doc.TablesOfContents(1).Update()
    doc.Fields.Update()
    doc.Repaginate()
    pages = doc.ComputeStatistics(2)
    print('final page count:', pages)
    doc.SaveAs2(str(FINAL), 16)
    doc.ExportAsFixedFormat(str(PDF), 17)
    doc.Close(False)
    print('saved', FINAL)
finally:
    word.Quit()
