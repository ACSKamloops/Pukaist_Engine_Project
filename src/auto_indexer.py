#!/usr/bin/env python3
"""
Safe, review-first index proposal generator.
- Scans 07_Incoming_To_Process recursively.
- Heuristic tagging: source type (IAAR, Minutes_of_Decision), jurisdiction/people hits, years.
- Writes Proposed_Index_Entries.tsv for manual review.
- Does NOT rename or move files. No rename script generation.
"""
import os
import re
from pathlib import Path

ROOT = Path('.').resolve()
INCOMING = ROOT / '07_Incoming_To_Process'
PROPOSED = ROOT / '99_Working_Files' / 'Proposed_Index_Entries.tsv'

KEYWORDS = {
    'jurisdiction': [
        ('Pukaist', ['pukaist', 'pokheitsk', 'pokeist', 'pokhaist', 'pokheitshk', 'toketic']),
        ('Spatsum', ['spatsum']),
        ("Cook's Ferry", ['cook\'s ferry', 'cooks ferry', 'cook ferry']),
        ('Kamloops Agency', ['kamloops agency', 'kamloops district', 'kamloops division']),
        ('Lytton', ['lytton agency', 'lytton district', 'lytton']),
    ],
    'people': [
        ('Tetlanetea', ['tetlanetea', 'tetlenitsa', 'titlanetea', 'tetlenetza', 'johnnie tetlanetea']),
        ('Whitmetea', ['whitmetea', 'whitemetea', 'johnny whitmetea']),
        ("O'Reilly", ["o'reilly", 'oreilly']),
        ('Sproat', ['sproat']),
        ('McKenna', ['mckenna']),
        ('Ditchburn', ['ditchburn']),
        ('McBride', ['mcbride']),
    ],
}

IAAR_HINT = re.compile(r'indaffannrep|annual report of the department of indian affairs', re.I)
PDF_EXT = {'.pdf'}
TEXT_EXT = {'.txt', '.tsv', '.md', '.html'}


def needs_ocr(path: Path) -> str:
    if path.suffix.lower() == '.pdf':
        return 'No (Needs OCR)'
    return 'Yes'


def guess_source_type(path: Path, content: str) -> str:
    name = path.name.lower()
    if IAAR_HINT.search(name) or IAAR_HINT.search(content):
        return 'IAAR'
    if 'minutes of decision' in content.lower():
        return 'Minutes_of_Decision'
    if 'index' in name:
        return 'Index'
    return ''


def find_hits(playbook, text):
    hits = []
    lower = text.lower()
    for canon, variants in playbook:
        if any(v in lower for v in variants):
            hits.append(canon)
    return '; '.join(sorted(set(hits)))


def extract_years(text: str):
    years = re.findall(r'(18|19|20)\d{2}', text)
    return '; '.join(sorted(set(years)))


def load_text(path: Path):
    try:
        if path.suffix.lower() in TEXT_EXT:
            return path.read_text(errors='ignore')
        # For PDFs, avoid heavy deps; just use filename as hint
        return path.name
    except Exception:
        return ''


def walk_files():
    for root, dirs, files in os.walk(INCOMING):
        for f in files:
            yield Path(root) / f


def main():
    rows = []
    for path in walk_files():
        text = load_text(path)
        source_type = guess_source_type(path, text)
        jurisdiction = find_hits(KEYWORDS['jurisdiction'], text)
        people = find_hits(KEYWORDS['people'], text)
        years = extract_years(text)
        ocr = needs_ocr(path)
        row = {
            'StableID': '',  # assign manually
            'Filename': path.name,
            'Category': '',
            'SourceType': source_type,
            'Provenance': 'Incoming',
            'Jurisdiction': jurisdiction,
            'People_Entities': people,
            'Geography': '',
            'Time_Date': years,
            'EvidenceType': 'Primary' if source_type else '',
            'Reliability': 'Unverified',
            'OCR_Status': ocr,
            'Status': 'NotStarted',
            'Notes': f'Original: {path.name}',
            'FilePath': str(path),
        }
        rows.append(row)

    PROPOSED.parent.mkdir(parents=True, exist_ok=True)
    headers = ['StableID','Filename','Category','SourceType','Provenance','Jurisdiction','People_Entities','Geography','Time_Date','EvidenceType','Reliability','OCR_Status','Status','Notes','FilePath']
    with PROPOSED.open('w', encoding='utf-8') as f:
        f.write('\t'.join(headers) + '\n')
        for r in rows:
            f.write('\t'.join(r[h] for h in headers) + '\n')

    print(f"Wrote {len(rows)} rows to {PROPOSED}")


if __name__ == '__main__':
    main()
