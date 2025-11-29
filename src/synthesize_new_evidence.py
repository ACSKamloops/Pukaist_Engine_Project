import os
import re
import datetime

# Paths
REPORT_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\Preliminary_Evidence_Report.md"
LOG_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"
REVIEWS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews"

def get_existing_ids(report_path):
    """Extracts IDs already present in the report."""
    if not os.path.exists(report_path):
        return set()
    
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Match `Source: `D123`` or `Source: D123`
    ids = set(re.findall(r'Source:\s*`?(D\d+)`?', content))
    return ids

def get_reviewed_ids(log_path):
    """Extracts IDs marked as Reviewed in the log."""
    reviewed = []
    if not os.path.exists(log_path):
        return reviewed
        
    with open(log_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines[1:]: # Skip header
        parts = line.strip().split('\t')
        if len(parts) > 1:
            fid = parts[0]
            status = parts[1]
            if status == "Reviewed":
                reviewed.append(fid)
    return reviewed

def parse_review_file(file_id):
    """Extracts summary and quotes from a review file."""
    path = os.path.join(REVIEWS_DIR, f"Review_{file_id}.md")
    if not os.path.exists(path):
        return None
        
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Extract Summary
    # Look for "## Summary" and take the text after it
    summary_match = re.search(r'## Summary\s+(.*?)(?=$|##)', content, re.DOTALL)
    summary = summary_match.group(1).strip() if summary_match else "No summary available."
    
    # Extract Quotes (Hits)
    # Look for "### Hit" blocks and take the quote block
    quotes = []
    hit_matches = re.findall(r'> (.*?)\n', content)
    for q in hit_matches:
        clean_q = q.strip()
        if clean_q and "**Note:**" not in clean_q and len(clean_q) > 20:
            quotes.append(clean_q)
            
    # Limit quotes to top 2-3
    selected_quotes = quotes[:2]
    
    # Extract Year from filename or content
    # Try to find year in ID or content
    year = "Undated"
    year_match = re.search(r'\b(18|19|20)\d{2}\b', content)
    if year_match:
        year = year_match.group(0)
        
    return {
        "id": file_id,
        "year": year,
        "summary": summary,
        "quotes": selected_quotes
    }

def main():
    print("Synthesizing new evidence...")
    
    existing_ids = get_existing_ids(REPORT_PATH)
    print(f"Found {len(existing_ids)} existing IDs in report.")
    
    reviewed_ids = get_reviewed_ids(LOG_PATH)
    print(f"Found {len(reviewed_ids)} reviewed IDs in log.")
    
    new_ids = [fid for fid in reviewed_ids if fid not in existing_ids]
    print(f"Found {len(new_ids)} NEW items to add.")
    
    if not new_ids:
        print("No new evidence to add.")
        return

    new_content = "\n\n## 3. New Evidence (Pending Integration)\n"
    new_content += "> **Note:** This section contains recently processed evidence that has not yet been categorized.\n\n"
    
    count = 0
    for fid in new_ids:
        data = parse_review_file(fid)
        if not data:
            continue
            
        # Skip if summary is empty or generic
        if "No summary" in data['summary'] and not data['quotes']:
            continue

        # Format Entry
        entry = f"**{data['year']} | Source: `{data['id']}`**\n"
        entry += f"*   **Fact:** {data['summary']}\n"
        if data['quotes']:
            q_text = '", "'.join(data['quotes'])
            entry += f"*   **Verbatim:** *\"{q_text}\"*\n"
        entry += "\n"
        
        new_content += entry
        count += 1
        
    if count > 0:
        with open(REPORT_PATH, 'a', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Successfully added {count} new items to {REPORT_PATH}")
    else:
        print("No valid content found in new items.")

if __name__ == "__main__":
    main()
