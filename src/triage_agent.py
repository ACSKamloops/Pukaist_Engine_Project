import os
import shutil
import re
import logging
from collections import Counter

# Try to import pypdf, handle if missing
try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False
    print("WARNING: pypdf not found. PDFs will be treated as images/unreadable.")

# Configuration
WORKSPACE_ROOT = r"c:\Users\Astra\Documents\Pukaist\Reference Material"
STAGING_DIR = os.path.join(WORKSPACE_ROOT, "00_Staging_Area")
PRIMARY_DIR = os.path.join(WORKSPACE_ROOT, "02_Primary_Records")
OCR_QUEUE_DIR = os.path.join(WORKSPACE_ROOT, "07_Incoming_To_Process_OCR")
IRRELEVANT_DIR = os.path.join(WORKSPACE_ROOT, "05_Misc_Exhibits", "Irrelevant")
LOG_FILE = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Triage_Log.tsv")

# Keywords (The "Pukaist First" Filter)
# Must contain at least ONE of these to be considered "Relevant" automatically
REQUIRED_KEYWORDS = [
    r"Pukaist", r"Pokheitsk", r"Pokeist", r"Pokhaist",
    r"Tetlanetea", r"Tetlenitsa", r"Tetlenetza",
    r"Spatsum", r"Reserve No\. 10", r"IR 10", r"IR10",
    r"Cook'?s Ferry", r"Nlaka'?pamux", r"Thompson River"
]

# If these appear without Pukaist keywords, it's likely junk
EXCLUSION_KEYWORDS = [
    r"Cowichan", r"Nass", r"Skeena", r"Haida", r"Tsimshian", r"Nova Scotia", r"Micmac"
]

def setup_directories():
    for d in [PRIMARY_DIR, OCR_QUEUE_DIR, IRRELEVANT_DIR]:
        if not os.path.exists(d):
            os.makedirs(d)

def log_action(filename, status, reason, dest):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"{filename}\t{status}\t{reason}\t{dest}\n")
    print(f"[{status}] {filename}: {reason}")

def extract_text_from_pdf(filepath):
    if not PYPDF_AVAILABLE:
        return ""
    try:
        reader = PdfReader(filepath)
        text = ""
        # Read first 5 pages max to save time/memory for triage
        for i in range(min(len(reader.pages), 5)):
            page_text = reader.pages[i].extract_text()
            if page_text:
                text += page_text + " "
        return text
    except Exception as e:
        print(f"Error reading PDF {filepath}: {e}")
        return ""

def check_relevance(text):
    if not text or len(text) < 50:
        return "NO_TEXT"
    
    # Check Exclusions first (Fast Fail)
    # But only fail if NO positive keywords are found. 
    # If both exist (e.g. "Comparison of Cowichan and Pukaist"), it should pass.
    
    found_required = False
    for pattern in REQUIRED_KEYWORDS:
        if re.search(pattern, text, re.IGNORECASE):
            found_required = True
            break
            
    if found_required:
        return "RELEVANT"
        
    # If we are here, we didn't find a required keyword.
    # Check if we found an exclusion keyword to confirm it's junk
    for pattern in EXCLUSION_KEYWORDS:
        if re.search(pattern, text, re.IGNORECASE):
            return "IRRELEVANT_REGION"
            
    return "UNCERTAIN" # Has text, but no keywords. 

def process_staging():
    print("Starting Triage Agent...")
    print(f"Scanning {STAGING_DIR}...")
    
    files = [f for f in os.listdir(STAGING_DIR) if os.path.isfile(os.path.join(STAGING_DIR, f))]
    
    count_processed = 0
    
    for file in files:
        filepath = os.path.join(STAGING_DIR, file)
        ext = os.path.splitext(file)[1].lower()
        
        dest = None
        status = None
        reason = None
        
        # 1. Images -> OCR Queue
        if ext in ['.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp']:
            dest = OCR_QUEUE_DIR
            status = "QUEUED_OCR"
            reason = "Image File"
            
        # 2. PDFs -> Check Text
        elif ext == '.pdf':
            text = extract_text_from_pdf(filepath)
            relevance = check_relevance(text)
            
            if relevance == "NO_TEXT":
                dest = OCR_QUEUE_DIR
                status = "QUEUED_OCR"
                reason = "PDF (No Text)"
            elif relevance == "RELEVANT":
                dest = PRIMARY_DIR
                status = "PROMOTED"
                reason = "Relevant Text Found"
            elif relevance == "IRRELEVANT_REGION":
                dest = IRRELEVANT_DIR
                status = "REJECTED"
                reason = "Wrong Region"
            else:
                # Uncertain - Has text but no keywords. 
                # Safe bet: Keep in Primary for manual review, or OCR queue?
                # Let's put in Primary but mark as "Unclassified" in log
                dest = PRIMARY_DIR
                status = "PROMOTED_UNCERTAIN"
                reason = "Text found but no keywords"
                
        # 3. Word/Excel/Web -> Assume Relevant (User generated/collected)
        elif ext in ['.doc', '.docx', '.xls', '.xlsx', '.asp', '.shtml', '.html', '.htm']:
            dest = PRIMARY_DIR
            status = "PROMOTED"
            reason = "User Document"
            
        # 4. Other -> Leave in Staging? Or Move to Misc?
        else:
            # TSV, CSV, etc.
            dest = os.path.join(WORKSPACE_ROOT, "05_Misc_Exhibits")
            status = "MOVED_MISC"
            reason = f"File type {ext}"

        # Execute Move
        if dest:
            try:
                shutil.move(filepath, os.path.join(dest, file))
                log_action(file, status, reason, dest)
                count_processed += 1
            except Exception as e:
                print(f"Error moving {file}: {e}")
                
    print(f"Triage Complete. Processed {count_processed} files.")

if __name__ == "__main__":
    setup_directories()
    process_staging()
