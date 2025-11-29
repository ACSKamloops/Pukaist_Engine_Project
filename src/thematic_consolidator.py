import os
import re
import json
import datetime
import glob

# Paths
REFINED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Refined_Evidence"
OUTPUT_DOSSIER = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Master_Evidence_Dossier_Refined.md"
OUTPUT_TIMELINE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Project_Timeline.md"
OUTPUT_JSON = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Consolidated_Evidence.json"

def parse_refined_files():
    print("Scanning Refined Evidence files...")
    refined_files = glob.glob(os.path.join(REFINED_DIR, "Refined_*.md"))
    
    all_documents = []
    
    for filepath in refined_files:
        print(f"Processing {os.path.basename(filepath)}...")
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Split by separator
        blocks = content.split('---')
        
        for block in blocks:
            if not block.strip():
                continue
                
            doc_data = {}
            
            # Extract Header: ## Document: D1234 (Year)
            header_match = re.search(r'## Document: (D\d+) \((.*?)\)', block)
            if header_match:
                doc_data['id'] = header_match.group(1)
                doc_data['date_str'] = header_match.group(2)
            else:
                continue # Skip blocks without valid header
                
            # Extract Source & Provenance
            source_match = re.search(r'\*\*Source:\*\*\s*(.*?)\s*\|\s*\*\*Provenance:\*\*\s*(.*)', block)
            if source_match:
                doc_data['source'] = source_match.group(1).strip()
                doc_data['provenance'] = source_match.group(2).strip()
                
            # Extract Summary
            summary_match = re.search(r'\*\*Summary:\*\*\s*(.*?)\n', block, re.DOTALL)
            if summary_match:
                doc_data['summary'] = summary_match.group(1).strip()
                
            # Extract Table Rows (Verbatim Extracts)
            # Look for lines starting with |
            extracts = []
            lines = block.split('\n')
            in_table = False
            for line in lines:
                if line.strip().startswith('| Page |'):
                    in_table = True
                    continue
                if in_table and line.strip().startswith('| :---'):
                    continue
                if in_table and line.strip().startswith('|'):
                    parts = [p.strip() for p in line.split('|')]
                    if len(parts) >= 4: # Empty, Page, Quote, Context, Empty
                        page = parts[1]
                        quote = parts[2]
                        context = parts[3]
                        if page and quote and "Verbatim Extract" not in quote:
                            extracts.append({
                                'page': page,
                                'quote': quote,
                                'context': context
                            })
                if in_table and not line.strip().startswith('|') and line.strip():
                    in_table = False
            
            doc_data['extracts'] = extracts
            
            # Extract Batch/Task ID
            meta_match = re.search(r'\*\*Batch ID:\*\*\s*`(.*?)`\s*\|\s*\*\*Task ID:\*\*\s*`(.*?)`', block)
            if meta_match:
                doc_data['batch_id'] = meta_match.group(1)
                doc_data['task_id'] = meta_match.group(2)
                
            all_documents.append(doc_data)
            
    return all_documents

def generate_dossier(documents):
    print(f"Generating Dossier with {len(documents)} documents...")
    
    # Sort by ID
    documents.sort(key=lambda x: int(x['id'][1:]) if x['id'][1:].isdigit() else 999999)
    
    content = "# Master Evidence Dossier (Refined)\n"
    content += f"**Generated:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    content += "**Scope:** Consolidated high-value evidence from thematic refinement queues.\n\n"
    
    for doc in documents:
        content += f"## {doc['id']} ({doc.get('date_str', 'Unknown')})\n"
        content += f"**Source:** {doc.get('source', 'Unknown')} | **Provenance:** {doc.get('provenance', 'Unknown')}\n\n"
        content += f"**Summary:** {doc.get('summary', 'No summary provided.')}\n\n"
        
        if doc.get('extracts'):
            content += "| Page | Verbatim Extract | Context |\n"
            content += "| :--- | :--- | :--- |\n"
            for ext in doc['extracts']:
                content += f"| {ext['page']} | {ext['quote']} | {ext['context']} |\n"
        
        content += "\n---\n\n"
        
    with open(OUTPUT_DOSSIER, 'w', encoding='utf-8') as f:
        f.write(content)
        
def generate_timeline(documents):
    print("Generating Timeline...")
    
    timeline_events = []
    
    for doc in documents:
        date_str = doc.get('date_str', '')
        # Try to extract a year
        year_match = re.search(r'\b(18\d{2}|19\d{2}|20\d{2})\b', date_str)
        if year_match:
            year = int(year_match.group(1))
            timeline_events.append({
                'year': year,
                'date_display': date_str,
                'id': doc['id'],
                'summary': doc.get('summary', '')[:200] + "..." if len(doc.get('summary', '')) > 200 else doc.get('summary', '')
            })
            
    # Sort by Year
    timeline_events.sort(key=lambda x: x['year'])
    
    content = "# Project Timeline: Pukaist Dispossession & Sovereignty\n"
    content += f"**Generated:** {datetime.datetime.now().strftime('%Y-%m-%d')}\n\n"
    
    current_year = 0
    for event in timeline_events:
        if event['year'] != current_year:
            content += f"## {event['year']}\n"
            current_year = event['year']
            
        content += f"*   **[{event['id']}]** ({event['date_display']}): {event['summary']}\n"
        
    with open(OUTPUT_TIMELINE, 'w', encoding='utf-8') as f:
        f.write(content)

def save_json(documents):
    print("Saving JSON database...")
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(documents, f, indent=2)

if __name__ == "__main__":
    docs = parse_refined_files()
    generate_dossier(docs)
    generate_timeline(docs)
    save_json(docs)
    print("Consolidation Complete.")
