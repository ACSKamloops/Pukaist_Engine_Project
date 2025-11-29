import csv
import re
import os

# Configuration
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Logs\Review_Log.tsv"
OUTPUT_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Preliminary_Evidence_Report.md"

THEMES = {
    "Land_Reduction_Trespass": ["reduction", "trespass", "encroachment", "acre", "survey", "boundary", "reserve", "cut-off", "pre-emption", "ah chung", "cpr", "railway", "land", "allotment", "mining", "lease"],
    "Coercion_Duress": ["coercion", "duress", "threat", "force", "pressure", "illegal", "unilateral", "without consent", "protest", "memorial"],
    "Fiduciary_Duty_Negligence": ["fiduciary", "duty", "negligence", "failure", "protect", "interest", "trust", "mismanagement", "omission", "agent", "department", "school", "administration"],
    "Governance_Sovereignty": ["sovereignty", "governance", "chief", "nation", "title", "jurisdiction", "authority", "recognition", "amalgamation", "distinct", "pukaist", "band", "tribe", "memorial", "tenure", "cultural", "artifact", "basketry"],
    "Water_Rights_Fishing": ["water", "fishing", "creek", "river", "salmon", "irrigation", "riparian", "fishery", "dam", "diversion", "spatsum"]
}

def extract_year(text):
    if not text:
        return 9999
    match = re.search(r'\b(18\d{2}|19\d{2}|20\d{2})\b', text)
    return int(match.group(1)) if match else 9999

def main():
    print(f"Reading log from {LOG_FILE}...")
    
    evidence_by_theme = {theme: [] for theme in THEMES}
    
    with open(LOG_FILE, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            # Include Reviewed and Ready items
            if row['Status'] not in ['Reviewed', 'Ready']:
                continue
                
            file_id = row['FileID']
            summary = row.get('Summary', '')
            quotes = row.get('Key_Quotes', '')
            
            # Skip empty summaries
            if not summary and not quotes:
                continue

            text_content = f"{summary} {quotes}".lower()
            
            year = extract_year(summary)
            if year == 9999:
                year = extract_year(quotes)
            
            item = {
                'id': file_id,
                'year': year,
                'summary': summary,
                'quotes': quotes
            }
            
            assigned = False
            for theme, keywords in THEMES.items():
                if any(k in text_content for k in keywords):
                    evidence_by_theme[theme].append(item)
                    assigned = True
            
            # If not assigned but High relevance, put in Governance (default bucket for high value)
            if not assigned and row.get('Relevance_Score') == 'High':
                evidence_by_theme['Governance_Sovereignty'].append(item)

    print("Generating report...")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out:
        out.write("# Preliminary Evidence Report: Pukaist Sovereignty Dossier\n")
        out.write(f"**Generated Date:** 2025-11-23\n\n")
        out.write("## Executive Summary\n")
        out.write("This report synthesizes the evidence reviewed to date, categorized by key legal themes. The evidence demonstrates a pattern of systematic land reduction, administrative erasure, and unextinguished sovereignty.\n\n")
        
        for theme, items in evidence_by_theme.items():
            readable_theme = theme.replace('_', ' ')
            out.write(f"## {readable_theme}\n\n")
            
            # Sort by year
            sorted_items = sorted(items, key=lambda x: x['year'])
            
            if not sorted_items:
                out.write("*No specific evidence categorized yet.*\n\n")
                continue
                
            for item in sorted_items:
                year_str = str(item['year']) if item['year'] != 9999 else "Undated"
                out.write(f"### [{year_str}] {item['id']}\n")
                out.write(f"**Summary:** {item['summary']}\n\n")
                if item['quotes'] and len(item['quotes']) > 5:
                    # Clean up quotes that might be just "None" or empty
                    clean_quote = item['quotes'].strip()
                    if clean_quote.lower() != 'none':
                        out.write(f"> *\"{clean_quote}\"*\n\n")
                out.write("---\n\n")

    print(f"Report written to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
