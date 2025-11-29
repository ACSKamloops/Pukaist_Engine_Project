import os
import re
import glob
from datetime import datetime

# Configuration
INPUT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Refined_Evidence"
OUTPUT_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Master_Chronology_Refined.md"

def parse_refined_files():
    all_events = []
    
    files = glob.glob(os.path.join(INPUT_DIR, "Refined_*.md"))
    print(f"Found {len(files)} refined evidence files.")

    for filepath in files:
        filename = os.path.basename(filepath)
        theme = filename.replace("Refined_", "").replace(".md", "")
        print(f"Processing {theme}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Split by Document Blocks
        # Regex looks for "## Document:"
        blocks = re.split(r'(?=## Document:)', content)
        
        for block in blocks:
            if not block.strip():
                continue
                
            # 1. Extract Year
            # Strategy A: Header (Most reliable) - Handles (1911), (c. 1890), (1890s)
            year_match = re.search(r'## Document:.*?\(\D*(\d{4})', block)
            
            if year_match:
                year = int(year_match.group(1))
            else:
                # Strategy B: Look for year in Source or Summary
                # We look for a year between 1800 and 2025
                fallback_match = re.search(r'\b(18|19|20)\d{2}\b', block)
                if fallback_match:
                    year = int(fallback_match.group(0))
                else:
                    # Strategy C: Default to Undated (9999)
                    year = 9999
            
            # 2. Extract ID
            id_match = re.search(r'## Document:\s*(D\d+)', block)
            doc_id = id_match.group(1) if id_match else "Unknown"
            
            # 3. Extract Source Title
            source_match = re.search(r'\*\*Source:\*\*\s*`?(.*?)`?\s*\|', block)
            source_title = source_match.group(1).strip() if source_match else "Unknown Source"
            
            # 4. Extract Evidence Rows
            # Look for table rows: | Page | Quote | Context |
            # We skip the header row
            table_rows = re.findall(r'\|\s*(\d+|[?])\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|', block)
            
            for page, quote, context in table_rows:
                # Filter out header rows or separators
                if "Verbatim Extract" in quote or "---" in quote:
                    continue
                    
                all_events.append({
                    "year": year,
                    "date": str(year), # Placeholder for full date if we had it
                    "event": context.strip(),
                    "quote": quote.strip(),
                    "source": f"{source_title} ({doc_id})",
                    "page": page.strip(),
                    "theme": theme
                })

    return all_events

def generate_markdown(events):
    # Sort by Year, then Theme
    sorted_events = sorted(events, key=lambda x: (x['year'], x['theme']))
    
    md = "# Master Chronology: Pukaist Sovereignty & Dispossession\n"
    md += "*Consolidated Timeline of Verified Evidence*\n\n"
    md += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    md += f"**Total Events:** {len(events)}\n\n"
    
    md += "| Year | Theme | Event / Context | Verbatim Evidence | Source |\n"
    md += "| :--- | :--- | :--- | :--- | :--- |\n"
    
    for e in sorted_events:
        # Sanitize pipes for markdown table
        event_text = e['event'].replace("|", "-")
        quote_text = e['quote'].replace("|", "-")
        source_text = e['source'].replace("|", "-")
        
        # Truncate very long quotes for readability (optional, keeping full for now)
        
        md += f"| **{e['year']}** | {e['theme']} | {event_text} | \"{quote_text}\" (p.{e['page']}) | {source_text} |\n"
        
    return md

if __name__ == "__main__":
    print("Starting Chronological Synthesis...")
    events = parse_refined_files()
    print(f"Extracted {len(events)} historical events.")
    
    if events:
        markdown_content = generate_markdown(events)
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        print(f"Successfully wrote timeline to: {OUTPUT_FILE}")
    else:
        print("No events found. Check input directory.")
