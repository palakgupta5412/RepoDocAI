"""Open the study guide in Word, update the table of contents, export the PDF.
Run: .venv/Scripts/python.exe research/study_guide/finalize_guide.py
"""
from pathlib import Path

import win32com.client

HERE = Path(__file__).resolve().parent
SRC = HERE / 'RepoDocAI_Study_Guide.docx'
PDF = HERE / 'RepoDocAI_Study_Guide.pdf'

word = win32com.client.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(SRC), False, False, False)
    doc.TablesOfContents(1).Update()
    doc.Repaginate()
    doc.TablesOfContents(1).Update()
    print('pages:', doc.ComputeStatistics(2))
    doc.Save()
    doc.ExportAsFixedFormat(str(PDF), 17)
    doc.Close(False)
    print('saved', PDF)
finally:
    word.Quit()
