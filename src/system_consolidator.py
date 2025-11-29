import re
import json
import os
import csv
from datetime import datetime

# Paths
REPORT_PATH = "99_Working_Files/Preliminary_Evidence_Report.md"
LOG_PATH = "99_Working_Files/Logs/Review_Log.tsv"
OUTPUT_JSON = "99_Working_Files/Consolidated_Evidence.json"
OUTPUT_TIMELINE = "99_Working_Files/Project_Timeline.md"
OUTPUT_PROVENANCE = "99_Working_Files/Provenance_Report.md"

def parse_evidence_report(file_path):
    """Parses the markdown report into structured data."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Regex to find sections like "### 3.18 1911 Annual Report..."
    # Capture group 1: Section ID (e.g., 3.18)
    # Capture group 2: Title
    # Capture group 3: Optional ID in title (e.g., D726)
    section_pattern = re.compile(r'### (\d+(?:\.\d+)+)\s+(.*?)(?:\s+\((D\d+)\))?\n(.*?)(?=###|\Z)', re.DOTALL)
    
    evidence_items = []
    
    matches = section_pattern.findall(content)
    for match in matches:
        section_id, title, title_id, body = match
        
        # Extract Source Filename
        source_match = re.search(r'\*\*Source:\*\*\s+`?([^`\n]+)`?', body)
        source_file = source_match.group(1).strip() if source_match else "Unknown"
        
        # Determine ID: Use title ID if present, otherwise try to extract from source filename
        source_id = title_id
        if not source_id and source_file != "Unknown":
             # Try to find Dxxx in the source filename
             id_match = re.search(r'(D\d+)', source_file)
             if id_match:
                 source_id = id_match.group(1)
        
        if not source_id:
            source_id = "Unknown"
        
        # Extract Key Data / Facts
        key_data_match = re.search(r'\*\*Key Data:\*\*(.*?)(?=\*\*Forensic Analysis:|\*\*Significance:)', body, re.DOTALL)
        key_data = key_data_match.group(1).strip() if key_data_match else ""
        
        # Extract Analysis
        analysis_match = re.search(r'\*\*Forensic Analysis:\*\*(.*?)(?=\*\*Significance:)', body, re.DOTALL)
        analysis = analysis_match.group(1).strip() if analysis_match else ""
        
        # Extract Significance
        significance_match = re.search(r'\*\*Significance:\*\*(.*?)(?=$)', body, re.DOTALL)
        significance = significance_match.group(1).strip() if significance_match else ""
        
        # Extract Year from Title if possible
        year_match = re.search(r'\b(18|19|20)\d{2}\b', title)
        year = int(year_match.group(0)) if year_match else None

        evidence_items.append({
            "id": source_id,
            "section": section_id,
            "title": title,
            "year": year,
            "source_file": source_file,
            "key_data": key_data,
            "analysis": analysis,
            "significance": significance,
            "raw_body": body.strip()
        })
        
    return evidence_items

def parse_review_log(file_path):
    """Parses the TSV log."""
    reviews = {}
    if not os.path.exists(file_path):
        return reviews
        
    with open(file_path, 'r', encoding='utf-8-sig') as f: # Handle BOM
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            if 'FileID' in row and row['FileID']:
                # Normalize ID: remove whitespace
                fid = row['FileID'].strip()
                
                if 'D719' in fid:
                    print(f"DEBUG: Found row with D719. FID: '{fid}'")
                
                reviews[fid] = row
                
                # Also map Dxxx if the ID is Dxxx_Filename
                if '_' in fid:
                    short_id = fid.split('_')[0]
                    if short_id not in reviews:
                        reviews[short_id] = row
    return reviews

def generate_timeline(evidence_data):
    """Generates a markdown timeline from evidence data."""
    # Sort by year, then section
    sorted_evidence = sorted(evidence_data, key=lambda x: (x['year'] if x['year'] else 9999, x['section']))
    
    md = "# Pukaist Sovereignty: Forensic Timeline\n\n"
    md += "| Year | Event / Finding | Source | Significance |\n"
    md += "|------|-----------------|--------|--------------|\n"
    
    for item in sorted_evidence:
        year = item['year'] if item['year'] else "Undated"
        title = item['title'].replace("|", "-")
        source = f"[{item['id']}]"
        # Extract first sentence of significance for brevity
        sig_summary = item['significance'].split('.')[0].replace("\n", " ").replace("|", "-") + "."
        
        md += f"| {year} | {title} | {source} | {sig_summary} |\n"
        
    return md

def generate_provenance_report(evidence_data, review_data):
    """Generates a report checking if evidence sources are in the review log."""
    md = "# Provenance Audit Report\n\n"
    md += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
    
    md += "## Evidence Source Validation\n"
    md += "| Source ID | Status in Log | Relevance | Evidence Section |\n"
    md += "|-----------|---------------|-----------|------------------|\n"
    
    for item in evidence_data:
        sid = item['id']
        log_entry = review_data.get(sid)
        
        status = log_entry.get('Status', 'Unknown') if log_entry else "**MISSING**"
        relevance = log_entry.get('Relevance_Score', 'N/A') if log_entry else "N/A"
        section = item['section']
        
        md += f"| {sid} | {status} | {relevance} | {section} |\n"
        
    return md

def main():
    print("Parsing Evidence Report...")
    evidence = parse_evidence_report(REPORT_PATH)
    print(f"Found {len(evidence)} evidence items.")
    
    print("Parsing Review Log...")
    reviews = parse_review_log(LOG_PATH)
    print(f"Found {len(reviews)} review log entries.")
    if 'D719' not in reviews:
        print("DEBUG: D719 NOT FOUND in reviews keys.")
        # Print some keys to see what's going on
        print(f"Sample keys: {list(reviews.keys())[:10]}")
    else:
        print("DEBUG: D719 FOUND in reviews keys.")
    
    # Save JSON Database
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump({"evidence": evidence, "reviews": reviews}, f, indent=4)
    print(f"Saved structured database to {OUTPUT_JSON}")
    
    # Generate Timeline
    timeline_md = generate_timeline(evidence)
    with open(OUTPUT_TIMELINE, 'w', encoding='utf-8') as f:
        f.write(timeline_md)
    print(f"Saved timeline to {OUTPUT_TIMELINE}")
    
    # Generate Provenance Report
    provenance_md = generate_provenance_report(evidence, reviews)
    with open(OUTPUT_PROVENANCE, 'w', encoding='utf-8') as f:
        f.write(provenance_md)
    print(f"Saved provenance report to {OUTPUT_PROVENANCE}")

if __name__ == "__main__":
    main()
