import os
import re
import datetime
import glob
import shutil

REVIEWS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews"
CONSOLIDATED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews\Consolidated"
MASTER_DOSSIER_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Master_Evidence_Dossier.md"

def consolidate_reviews():
    print("Consolidating individual reviews into Master Evidence Dossier...")
    
    if not os.path.exists(CONSOLIDATED_DIR):
        os.makedirs(CONSOLIDATED_DIR)
    
    # Header
    content = "# Master Evidence Dossier\n"
    content += f"**Last Updated:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    content += "**Purpose:** This document contains the consolidated verbatim evidence extracted from all reviewed Primary Records.\n\n"
    content += "---\n\n"

    # Find all review files (New and Already Consolidated)
    new_reviews = glob.glob(os.path.join(REVIEWS_DIR, "Review_D*.md"))
    old_reviews = glob.glob(os.path.join(CONSOLIDATED_DIR, "Review_D*.md"))
    
    all_reviews = new_reviews + old_reviews
    
    # Sort by ID (D1, D2, D10, etc.)
    def get_id(filepath):
        match = re.search(r'Review_(D\d+)', os.path.basename(filepath))
        if match:
            # Return tuple (length, string) to sort numerically (D2 before D10)
            s = match.group(1)
            return (len(s), s)
        return (0, "")
        
    all_reviews.sort(key=get_id)
    
    count = 0
    for review_path in all_reviews:
        with open(review_path, 'r', encoding='utf-8') as f:
            review_content = f.read()
            
        # Extract relevant sections
        # We want: Source, Date, Status, and the "Keyword Hits" section
        
        # Parse Source
        source_match = re.search(r'\*\*Source:\*\*\s*(.*)', review_content)
        source = source_match.group(1).strip() if source_match else "Unknown"
        
        # Parse ID
        id_match = re.search(r'Review_(D\d+)', os.path.basename(review_path))
        file_id = id_match.group(1) if id_match else "Unknown"
        
        # Parse Hits
        hits_match = re.search(r'## Keyword Hits \(Automated\)(.*?)## Summary', review_content, re.DOTALL)
        hits_content = hits_match.group(1).strip() if hits_match else ""
        
        # Only include if there are hits or if it's marked High relevance (we can't check relevance easily here without parsing more, 
        # but usually hits imply relevance. If hits_content is empty, maybe skip?)
        
        if not hits_content:
            continue
            
        count += 1
        content += f"## {file_id}: {source}\n"
        content += f"**Review Date:** {datetime.datetime.now().strftime('%Y-%m-%d')}\n\n" # Using current date as compilation date
        content += hits_content + "\n\n"
        content += "---\n\n"

    with open(MASTER_DOSSIER_PATH, 'w', encoding='utf-8') as f:
        f.write(content)
        
    print(f"Consolidated {count} reviews into {MASTER_DOSSIER_PATH}")
    
    # Cleanup: Move new reviews to Consolidated folder
    moved_count = 0
    for review_path in new_reviews:
        filename = os.path.basename(review_path)
        dest_path = os.path.join(CONSOLIDATED_DIR, filename)
        try:
            shutil.move(review_path, dest_path)
            moved_count += 1
        except Exception as e:
            print(f"Error moving {filename}: {e}")
            
    if moved_count > 0:
        print(f"Moved {moved_count} processed reviews to {CONSOLIDATED_DIR}")

if __name__ == "__main__":
    consolidate_reviews()
