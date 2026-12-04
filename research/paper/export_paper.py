"""Export the paper docx to PDF through Word and print the page count and the fill of each column.
Run: .venv/Scripts/python.exe research/paper/export_paper.py
"""
from pathlib import Path

import win32com.client

HERE = Path(__file__).resolve().parent
DOCX = HERE / 'RepoDocAI_Research_Paper.docx'
PDF = HERE / 'RepoDocAI_Research_Paper.pdf'

word = win32com.client.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(DOCX), False, False, False)
    doc.Repaginate()
    print('pages:', doc.ComputeStatistics(2), 'words:', doc.ComputeStatistics(0))
    doc.ExportAsFixedFormat(str(PDF), 17)
    doc.Close(False)
finally:
    word.Quit()
print('saved', PDF)
