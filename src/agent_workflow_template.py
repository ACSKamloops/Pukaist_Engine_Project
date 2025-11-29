import os
import sys
import shutil
import datetime
import argparse
import glob
import re
import pypdf
import time
import zipfile
import xml.etree.ElementTree as ET

import subprocess

# Configuration
WORKSPACE_ROOT = r"c:\Users\Astra\Documents\Pukaist\Reference Material"
REVIEW_LOG_PATH = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Logs", "Review_Log.tsv")
LOCK_FILE = REVIEW_LOG_PATH + ".lock"
MASTER_EVIDENCE_LOG = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Logs", "Master_Evidence_Log.tsv")
JUNK_DIR = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Junk")
PRIMARY_RECORDS_DIR = os.path.join(WORKSPACE_ROOT, "02_Primary_Records")
OCR_OUTPUT_DIR = os.path.join(WORKSPACE_ROOT, "07_Incoming_To_Process_OCR", "Batch_Output")
REVIEWS_DIR = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Reviews")
VISION_REQUIRED_DIR = os.path.join(WORKSPACE_ROOT, "07_Incoming_To_Process_OCR", "Vision_Required")
OCR_INPUT_DIR = os.path.join(WORKSPACE_ROOT, "07_Incoming_To_Process_OCR")
REPORT_GENERATOR_SCRIPT = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "generate_narrative_and_timeline.py")
EXTRACTED_EVIDENCE_FILES = [
    os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Extracted_Evidence_PDF.txt"),
    os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Extracted_Evidence_HTML.txt"),
    os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Extracted_Evidence_Irregular.txt")
]
MASTER_INDEX_PATH = os.path.join(WORKSPACE_ROOT, "00_Index", "Master_Index_Expanded.tsv")
PROCESSED_DIR = os.path.join(WORKSPACE_ROOT, "02_Primary_Records", "Processed")

# Ensure Vision Directory Exists
if not os.path.exists(VISION_REQUIRED_DIR):
    os.makedirs(VISION_REQUIRED_DIR)
if not os.path.exists(PROCESSED_DIR):
    os.makedirs(PROCESSED_DIR)

# --- Helper Functions ---

KEYWORDS = [
    "Pukaist", "Pokheitsk", "Pokeist", "Pokhaist", "Toketic",
    "Spatsum", "Cook's Ferry", "Kamloops Agency", "Lytton",
    "Tetlanetea", "Tetlenitsa", "Titlanetea", "Tetlenetza",
    "Whitmetea", "O'Reilly", "Sproat", "McKenna", "Ditchburn", "McBride", "Tate",
    "Thompson River", "Nicola River", "Spences Bridge", "Pukaist Creek",
    "Reserve No. 10", "IR 10", "IR10",
    "Specific Claim", "Tribunal", "SCT-",
    "Amalgamation", "Encroachment", "Pre-emption",
    "Ah Chung", "Ah Yep"
]

def get_smart_context(text, window_size=3000):
    """
    Scans text for keywords and returns context windows around them.
    Simulates 'reading 2 pages before and after'.
    """
    if not text:
        return ""
        
    text_lower = text.lower()
    hits = []
    
    for kw in KEYWORDS:
        start = 0
        while True:
            idx = text_lower.find(kw.lower(), start)
            if idx == -1:
                break
            hits.append(idx)
            start = idx + len(kw)
            
    if not hits:
        return text[:5000] + "\n... [No Keywords Found - Showing First 5000 chars] ..."
        
    # Sort and merge ranges
    hits.sort()
    ranges = []
    for hit in hits:
        start = max(0, hit - window_size)
        end = min(len(text), hit + window_size)
        
        if not ranges:
            ranges.append([start, end])
        else:
            last_start, last_end = ranges[-1]
            if start <= last_end: # Overlap or adjacent
                ranges[-1][1] = max(last_end, end)
            else:
                ranges.append([start, end])
                
    # Extract text
    output = ""
    for i, (start, end) in enumerate(ranges):
        output += f"\n\n--- CONTEXT BLOCK {i+1} (Offset {start}-{end}) ---\n"
        output += text[start:end]
        
    return output

def update_master_index_path(file_id, new_path):
    """Updates the FilePath in the Master Index."""
    if not os.path.exists(MASTER_INDEX_PATH):
        return

    try:
        with open(MASTER_INDEX_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        header = lines[0].strip().split('\t')
        try:
            id_idx = header.index("StableID")
            path_idx = header.index("FilePath")
        except ValueError:
            return # Malformed header

        updated = False
        for i in range(1, len(lines)):
            parts = lines[i].strip().split('\t')
            if len(parts) > id_idx and parts[id_idx] == file_id:
                # Pad if necessary
                while len(parts) <= path_idx:
                    parts.append("")
                parts[path_idx] = new_path
                lines[i] = "\t".join(parts) + "\n"
                updated = True
                break
        
        if updated:
            with open(MASTER_INDEX_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)
                
    except Exception as e:
        print(f"Error updating Master Index: {e}")

def check_provenance(file_id):
    """
    Checks if the file has a valid Provenance in the Master Index.
    Returns (True, None) if valid, or (False, Reason) if invalid.
    """
    if not os.path.exists(MASTER_INDEX_PATH):
        return False, "Master Index not found"

    # Try to extract StableID if file_id looks like a filename
    search_id = file_id
    if "_" in file_id and not file_id.startswith("D"): # Handle cases where ID might not start with D if that ever happens, but mostly to be safe. Actually, just split.
        pass
    
    if "_" in file_id:
        parts = file_id.split("_")
        if parts[0].startswith("D") and parts[0][1:].isdigit():
             search_id = parts[0]

    try:
        with open(MASTER_INDEX_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        # Find the row
        header = lines[0].strip().split('\t')
        try:
            prov_idx = header.index("Provenance")
            id_idx = header.index("StableID")
        except ValueError:
            return False, "Index Header Malformed (Missing Provenance or StableID)"

        for line in lines[1:]:
            parts = line.strip().split('\t')
            if len(parts) > id_idx and parts[id_idx] == search_id:
                if len(parts) <= prov_idx:
                    return False, "Provenance Field Missing"
                
                provenance = parts[prov_idx].strip()
                if not provenance or provenance.lower() in ['incoming', 'unknown', 'none', '']:
                    return False, f"Invalid Provenance: '{provenance}'"
                
                return True, None
        
        return False, "File ID not found in Master Index"

    except Exception as e:
        return False, f"Error reading Index: {e}"

def is_noisy_text(text):
    """
    Determines if the text is too noisy/garbled for reliable analysis.
    """
    if not text or len(text.strip()) < 50:
        return True # Too short to be useful
        
    common_words = {'the', 'and', 'of', 'to', 'in', 'is', 'that', 'it', 'for', 'on', 'with', 'as', 'by', 'at'}
    # Sample first 1000 chars to save time
    sample = text[:1000].lower()
    words = set(re.findall(r'\b[a-z]{2,}\b', sample))
    
    # Intersection of found words and common words
    hits = words.intersection(common_words)
    
    # If we find fewer than 3 common words in a 1000 char sample, it's likely garbage
    if len(hits) < 3:
        return True
        
    return False

def move_to_vision_required(file_id):
    file_path, _ = find_source_file(file_id)
    if file_path:
        filename = os.path.basename(file_path)
        dest = os.path.join(VISION_REQUIRED_DIR, filename)
        try:
            shutil.move(file_path, dest)
            return dest
        except Exception as e:
            print(f"Error moving file: {e}")
            return file_path
    return None

def move_to_ocr_queue(file_id):
    file_path, _ = find_source_file(file_id)
    if file_path:
        filename = os.path.basename(file_path)
        dest = os.path.join(OCR_INPUT_DIR, filename)
        try:
            if not os.path.exists(OCR_INPUT_DIR):
                os.makedirs(OCR_INPUT_DIR)
            shutil.move(file_path, dest)
            print(f"Moved {filename} to OCR queue: {dest}")
            return dest
        except Exception as e:
            print(f"Error moving file to OCR queue: {e}")
            return file_path
    return None

def acquire_lock(timeout=10):
    """Acquires a file lock to prevent race conditions."""
    start_time = time.time()
    while os.path.exists(LOCK_FILE):
        if time.time() - start_time > timeout:
            print("Timeout waiting for lock.")
            return False
        time.sleep(0.5)
    
    try:
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
        return True
    except Exception as e:
        print(f"Error acquiring lock: {e}")
        return False

def release_lock():
    """Releases the file lock."""
    if os.path.exists(LOCK_FILE):
        try:
            os.remove(LOCK_FILE)
        except Exception as e:
            print(f"Error releasing lock: {e}")

def setup_logs():
    if not os.path.exists(MASTER_EVIDENCE_LOG):
        with open(MASTER_EVIDENCE_LOG, 'w', encoding='utf-8') as f:
            f.write("StableID\tDate\tRelevance\tSummary\tKey_Entities\tFile_Location\n")
    
    if not os.path.exists(JUNK_DIR):
        os.makedirs(JUNK_DIR)
    
    if not os.path.exists(REVIEWS_DIR):
        os.makedirs(REVIEWS_DIR)

def claim_next_task(specific_id=None):
    """Atomically finds and claims the next pending task."""
    if not acquire_lock():
        return None, None

    try:
        if not os.path.exists(REVIEW_LOG_PATH):
            print("Error: Review Log not found.")
            return None, None

        with open(REVIEW_LOG_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        target_id = None
        line_index = -1

        # Find Pending
        for i, line in enumerate(lines[1:]):
            parts = line.strip().split('\t')
            if len(parts) > 1:
                current_id = parts[0]
                status = parts[1]
                
                if specific_id:
                    if current_id == specific_id:
                        target_id = current_id
                        line_index = i + 1
                        break
                elif status == "Pending" or status == "Ready":
                    target_id = current_id
                    line_index = i + 1
                    break
        
        if target_id:
            # Mark InProgress
            parts = lines[line_index].strip().split('\t')
            while len(parts) < 7:
                parts.append("")
            
            parts[1] = "InProgress"
            parts[2] = datetime.datetime.now().strftime("%Y-%m-%d")
            parts[3] = "AI_Agent"
            
            lines[line_index] = "\t".join(parts) + "\n"
            
            with open(REVIEW_LOG_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            return target_id, line_index
            
        return None, None

    finally:
        release_lock()

def update_log_status(line_index, status, relevance="", summary="", key_quotes=""):
    """Updates the status of a specific line in the log."""
    if not acquire_lock():
        return

    try:
        with open(REVIEW_LOG_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        parts = lines[line_index].strip().split('\t')
        while len(parts) < 7:
            parts.append("")
            
        parts[1] = status
        if status == "InProgress":
            parts[2] = datetime.datetime.now().strftime("%Y-%m-%d")
            parts[3] = "AI_Agent"
        elif status == "Reviewed": # Changed from Ready to Reviewed to match taxonomy
            parts[4] = relevance
            parts[5] = summary
            if key_quotes:
                if len(parts) > 6:
                    parts[6] = key_quotes
                else:
                    parts.append(key_quotes)
            
        lines[line_index] = "\t".join(parts) + "\n"
        
        with open(REVIEW_LOG_PATH, 'w', encoding='utf-8') as f:
            f.writelines(lines)
    finally:
        release_lock()

def find_source_file(file_id):
    """Locates the source file (OCR text or original)."""
    # 1. Check OCR Batch Output (Preferred for PDFs)
    # Use stricter pattern to avoid D58 matching D589
    ocr_pattern = os.path.join(OCR_OUTPUT_DIR, f"{file_id}_*.txt")
    ocr_files = glob.glob(ocr_pattern)
    if not ocr_files:
        ocr_pattern = os.path.join(OCR_OUTPUT_DIR, f"{file_id}.*.txt")
        ocr_files = glob.glob(ocr_pattern)
        
    if ocr_files:
        return ocr_files[0], "OCR_TEXT"
        
    # 2. Check All Relevant Directories
    search_dirs = [
        os.path.join(WORKSPACE_ROOT, "02_Primary_Records"),
        os.path.join(WORKSPACE_ROOT, "03_Academic_Scholarship"),
        os.path.join(WORKSPACE_ROOT, "04_News_Media"),
        os.path.join(WORKSPACE_ROOT, "05_Misc_Exhibits")
    ]

    for search_dir in search_dirs:
        if os.path.exists(search_dir):
            for root, dirs, files in os.walk(search_dir):
                for file in files:
                    # Strict matching to avoid D36 matching D365
                    if file == file_id or file.startswith(file_id + "_") or file.startswith(file_id + "."):
                        return os.path.join(root, file), "PRIMARY"
                
    return None, None

def extract_text(file_path, file_type):
    """Extracts text from the file."""
    text_content = ""
    
    if file_type == "OCR_TEXT":
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text_content = f.read()
        except Exception as e:
            return f"Error reading OCR text: {e}"

    elif file_path.lower().endswith('.pdf'):
        try:
            reader = pypdf.PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text_content += extracted + "\n---\n"
            if not text_content:
                return "PDF_NO_TEXT"
        except Exception as e:
            return f"Error reading PDF: {e}"

    elif file_path.lower().endswith('.docx'):
        try:
            with zipfile.ZipFile(file_path) as z:
                xml_content = z.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            paragraphs = []
            for p in tree.iter():
                if p.tag.endswith('}t'):
                    if p.text:
                        paragraphs.append(p.text)
            text_content = '\n'.join(paragraphs)
            if not text_content:
                return "DOCX_NO_TEXT"
        except Exception as e:
            return f"Error reading DOCX: {e}"

    elif file_path.lower().endswith('.doc'):
        return "DOC_FORMAT_NOT_SUPPORTED"

    else:
        # HTML or other text
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            # Simple HTML cleanup
            text_content = re.sub(r'<[^>]+>', ' ', content)
        except Exception as e:
            return f"Error reading text file: {e}"
            
    return text_content

def move_to_junk(file_id):
    file_path, _ = find_source_file(file_id)
    if file_path:
        filename = os.path.basename(file_path)
        dest = os.path.join(JUNK_DIR, filename)
        try:
            shutil.move(file_path, dest)
            return dest
        except Exception as e:
            print(f"Error moving file: {e}")
            return file_path
    return None

def get_existing_hits(file_id):
    """Searches extracted evidence files for existing hits for this file ID."""
    hits = []
    for filepath in EXTRACTED_EVIDENCE_FILES:
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                # Split by separator
                blocks = content.split("==================================================")
                for block in blocks:
                    if f"## Source: {file_id}" in block or f"## Source: {file_id} " in block:
                        hits.append(block.strip())
    return hits

# --- Main Modes ---

def mode_get_task(args):
    """Finds next task, claims it, and prints content."""
    file_id, line_index = claim_next_task(args.id)
    
    if not file_id:
        if args.id:
            print(f"Task {args.id} not found or not available.")
        else:
            print("NO_TASKS_PENDING")
        return

    # --- PROVENANCE CHECK (LEGAL STANDARD) ---
    is_valid, reason = check_provenance(file_id)
    if not is_valid:
        print(f"TASK BLOCKED: Provenance Check Failed for {file_id}.")
        print(f"Reason: {reason}")
        print("Action Required: Update Master_Index_Expanded.tsv with valid Source/Provenance before processing.")
        # Revert status to Pending so it can be fixed and retried
        update_log_status(line_index, "Pending", "", "Blocked: Invalid Provenance")
        return
    # -----------------------------------------

    file_path, file_type = find_source_file(file_id)
    
    if not file_path:
        print(f"ERROR: Source file for {file_id} not found.")
        update_log_status(line_index, "Deferred", "", "Source file missing")
        return

    # Claiming is already done by claim_next_task
    
    # Extract content
    content = extract_text(file_path, file_type)
    
    if content == "PDF_NO_TEXT":
        print(f"ERROR: PDF {file_id} has no text. Needs OCR.")
        move_to_ocr_queue(file_id)
        update_log_status(line_index, "Deferred", "", "Needs OCR - Moved to Queue")
        return
        
    if is_noisy_text(content):
        print(f"ERROR: Text for {file_id} is too noisy/garbled. Moving to Vision Required.")
        move_to_vision_required(file_id)
        update_log_status(line_index, "Deferred", "", "Moved to Vision Required (Noisy Text)")
        return

    # Get Existing Hits
    existing_hits = get_existing_hits(file_id)

    print(f"TASK_ID: {file_id}")
    print(f"FILE_PATH: {file_path}")
    
    if existing_hits:
        print("\n" + "="*40)
        print(f"*** PRE-ANALYSIS: FOUND {len(existing_hits)} AUTOMATED HITS ***")
        print("="*40)
        for hit in existing_hits:
            print(hit)
            print("-" * 20)
        print("="*40 + "\n")
    else:
        print("\n[No automated hits found for this file]\n")

    print("-" * 40)
    # Use Smart Context to show relevant sections
    smart_content = get_smart_context(content)
    print(smart_content)
    print("-" * 40)
    print("INSTRUCTIONS: Analyze the text above. Determine Relevance (High/Medium/Low/Junk) and write a Summary.")
    print("If automated hits are present, verify them and include relevant quotes in your summary or as key quotes.")

def mode_submit_task(args):
    """Updates logs with review results."""
    file_id = args.id
    relevance = args.relevance
    summary = args.summary
    key_quotes = args.quotes if args.quotes else "None"
    
    # Find the line index again (inefficient but safe)
    # We assume the file is currently InProgress or Pending
    target_line_index = -1
    
    # Need to acquire lock to find line index
    if not acquire_lock():
        print("Error: Could not acquire lock to find file ID.")
        return

    try:
        with open(REVIEW_LOG_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for i, line in enumerate(lines):
                if line.startswith(file_id + "\t"):
                    target_line_index = i
                    break
    finally:
        release_lock()
    
    if target_line_index == -1:
        print(f"Error: File ID {file_id} not found in log.")
        return

    setup_logs()
    
    final_location = "Unknown"
    
    if relevance.lower() == "junk":
        print(f"Moving {file_id} to Junk...")
        final_location = move_to_junk(file_id) or "Not Found"
    else:
        # Move to Processed
        path, _ = find_source_file(file_id)
        if path and os.path.exists(path):
            filename = os.path.basename(path)
            dest = os.path.join(PROCESSED_DIR, filename)
            try:
                shutil.move(path, dest)
                final_location = dest
                print(f"Moved {file_id} to Processed: {dest}")
                # Update Master Index
                update_master_index_path(file_id, dest)
            except Exception as e:
                print(f"Error moving to Processed: {e}")
                final_location = path
        else:
            final_location = "Not Found"

    print(f"Updating logs for {file_id}...")
    update_log_status(target_line_index, "Reviewed", relevance, summary, key_quotes)
    
    # Append to Master Evidence Log
    if acquire_lock():
        try:
            with open(MASTER_EVIDENCE_LOG, 'a', encoding='utf-8') as f:
                f.write(f"{file_id}\t{datetime.datetime.now().strftime('%Y-%m-%d')}\t{relevance}\t{summary}\t{key_quotes}\t{final_location}\n")
        finally:
            release_lock()
        
    print("Task submitted successfully.")

    # Trigger Report Regeneration
    print("Triggering automatic report update...")
    try:
        result = subprocess.run(["python", REPORT_GENERATOR_SCRIPT], capture_output=True, text=True)
        if result.returncode == 0:
            print("Reports updated successfully.")
        else:
            print(f"Warning: Report update failed.\n{result.stderr}")
    except Exception as e:
        print(f"Warning: Could not run report generator: {e}")

def main():
    parser = argparse.ArgumentParser(description="AI Agent Workflow Template")
    subparsers = parser.add_subparsers(dest="command")
    
    # Get Task Command
    get_task_parser = subparsers.add_parser("get-task", help="Get the next pending task and content")
    get_task_parser.add_argument("--id", help="Optional: Specific StableID to claim")
    
    # Submit Task Command
    submit_parser = subparsers.add_parser("submit-task", help="Submit review results")
    submit_parser.add_argument("--id", required=True, help="StableID of the file")
    submit_parser.add_argument("--relevance", required=True, choices=["High", "Medium", "Low", "Junk"], help="Relevance score")
    submit_parser.add_argument("--summary", required=True, help="Short summary of findings")
    submit_parser.add_argument("--quotes", help="Key verbatim quotes found")

    args = parser.parse_args()
    
    if args.command == "get-task":
        mode_get_task(args)
    elif args.command == "submit-task":
        mode_submit_task(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
