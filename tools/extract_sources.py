from pathlib import Path
import sys
sys.stdout.reconfigure(encoding='utf-8')
from pypdf import PdfReader
from pptx import Presentation

out = Path('tmp/sources')
out.mkdir(parents=True, exist_ok=True)
for file in Path('documents').iterdir():
    if file.suffix == '.pdf':
        reader = PdfReader(file)
        text = '\n'.join(f'\n--- PAGE {i+1} ---\n{page.extract_text()}' for i, page in enumerate(reader.pages))
    elif file.suffix == '.pptx':
        deck = Presentation(file)
        text = '\n'.join(f'\n--- SLIDE {i+1} ---\n' + '\n'.join(s.text if s.has_text_frame else '\n'.join(' | '.join(c.text for c in row.cells) for row in s.table.rows) if s.has_table else '' for s in slide.shapes) for i, slide in enumerate(deck.slides))
    else:
        continue
    (out / (file.stem + '.txt')).write_text(text, encoding='utf-8')
    print(file.name, len(text))
