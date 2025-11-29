import os
import shutil
import csv
import re

# Paths
PRIMARY_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records"
PRESERVED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records\Source_Files_Preserved"
VISION_REQUIRED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"

def load_log():
    log_data = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            log_data = list(reader)
    return log_data

def save_log(log_data):
    if not log_data:
        return
    fieldnames = log_data[0].keys()
    with open(LOG_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
        writer.writeheader()
        writer.writerows(log_data)

def update_log_status(log_data, file_id, new_status, note):
    for row in log_data:
        if row['FileID'] == file_id:
            row['Status'] = new_status
            if note not in row.get('Summary', ''):
                current_summary = row.get('Summary', '')
                row['Summary'] = f"{current_summary} | {note}".strip(' |')
            return True
    return False

def is_noisy_page(text):
    if not text or not text.strip():
        return True # Empty page is suspicious if it was OCR'd
    
    clean_text = text.strip()
    
    # Check 1: Length (very short pages might be blank or noise)
    if len(clean_text) < 20:
        return True 
        
    # Check 2: Alphanumeric ratio
    alnum_count = sum(c.isalnum() for c in clean_text)
    ratio = alnum_count / len(clean_text)
    if ratio < 0.4: 
        return True
        
    # Check 3: Common words (English)
    common_words = {'the', 'and', 'of', 'to', 'in', 'is', 'that', 'it', 'for', 'as', 'with', 'on', 'at', 'by', 'page'}
    words = set(clean_text.lower().split())
    common_hits = words.intersection(common_words)
    
    # If text is substantial but has NO common words, it's likely gibberish
    if len(clean_text) > 100 and len(common_hits) < 2:
        return True
        
    return False

def verify_quality():
    log_data = load_log()
    
    # Find all _OCR.txt files
    files = [f for f in os.listdir(PRIMARY_DIR) if f.endswith('_OCR.txt')]
    print(f"Verifying {len(files)} OCR text files...")
    
    reverted_count = 0
    
    for filename in files:
        file_path = os.path.join(PRIMARY_DIR, filename)
        
        # Reconstruct source item name
        # The OCR script used: f"{item_name}_OCR.txt"
        source_item_name = filename[:-8] # Remove "_OCR.txt"
        file_id = source_item_name.split('_')[0]
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Split by pages
            # Regex to match "--- Page X ---" or "--- Page X (filename) ---"
            pages = re.split(r'\n--- Page \d+.*---\n', content)
            
            # The first element might be empty if file starts with separator
            if not pages[0].strip():
                pages = pages[1:]
                
            has_noise = False
            noisy_page_idx = -1
            
            for i, page_text in enumerate(pages):
                if is_noisy_page(page_text):
                    has_noise = True
                    noisy_page_idx = i + 1
                    break
            
            if has_noise:
                print(f"Detected noise in {filename} (Page {noisy_page_idx}). Reverting to Vision.")
                
                # 1. Find source in Preserved
                source_path = os.path.join(PRESERVED_DIR, source_item_name)
                
                if not os.path.exists(source_path):
                    # Try adding .pdf extension
                    if os.path.exists(source_path + ".pdf"):
                        source_path = source_path + ".pdf"
                        source_item_name = source_item_name + ".pdf"
                    elif os.path.exists(source_path + ".PDF"):
                        source_path = source_path + ".PDF"
                        source_item_name = source_item_name + ".PDF"
                
                if os.path.exists(source_path):
                    # 2. Move source to Vision Required
                    dest_path = os.path.join(VISION_REQUIRED_DIR, source_item_name)
                    if not os.path.exists(dest_path):
                        shutil.move(source_path, dest_path)
                    else:
                        print(f"  Warning: Destination {dest_path} exists. Source left in Preserved.")
                    
                    # 3. Delete bad text file
                    f.close() # Ensure closed before delete
                    os.remove(file_path)
                    
                    # 4. Update Log
                    update_log_status(log_data, file_id, "Deferred", f"Reverted: Page {noisy_page_idx} noisy. Vision Required.")
                    reverted_count += 1
                else:
                    print(f"  Error: Source file {source_item_name} not found in Preserved! Keeping text file.")
            
            else:
                # print(f"  {filename} passed quality check.")
                pass
                
        except Exception as e:
            print(f"Error processing {filename}: {e}")

    save_log(log_data)
    print(f"Verification Complete.")
    print(f"  Files Reverted to Vision: {reverted_count}")

if __name__ == "__main__":
    verify_quality()
