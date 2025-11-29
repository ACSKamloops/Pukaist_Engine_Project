import os
import csv
import re
import shutil
from datetime import datetime

# Configuration
WORKSPACE_ROOT = r"c:\Users\Astra\Documents\Pukaist\Reference Material"
PRIMARY_RECORDS = os.path.join(WORKSPACE_ROOT, "02_Primary_Records")
MASTER_INDEX = os.path.join(WORKSPACE_ROOT, "00_Index", "Master_Index_Expanded.tsv")

def get_next_id(current_max):
    return current_max + 1

def load_max_id():
    max_id = 0
    if not os.path.exists(MASTER_INDEX):
        return 0
    
    with open(MASTER_INDEX, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            sid = row.get('StableID', '')
            match = re.match(r'D(\d+)', sid)
            if match:
                num = int(match.group(1))
                if num > max_id:
                    max_id = num
    return max_id

def main():
    print("--- Post-OCR Indexer & Renamer ---")
    
    # 1. Get starting ID
    current_max = load_max_id()
    print(f"Current Max ID: D{current_max}")
    next_id = current_max + 1
    
    # 2. Find unindexed OCR files
    files_to_process = []
    for filename in os.listdir(PRIMARY_RECORDS):
        # Target: Files ending in _OCR.txt that DO NOT start with D-Number
        if filename.endswith("_OCR.txt") and not re.match(r'^D\d+', filename):
            files_to_process.append(filename)
            
    files_to_process.sort() # Deterministic order
    print(f"Found {len(files_to_process)} unindexed OCR files.")
    
    if not files_to_process:
        print("No files to process.")
        return

    # 3. Process
    new_rows = []
    renamed_count = 0
    
    for old_filename in files_to_process:
        # Generate new ID
        stable_id = f"D{next_id}"
        
        # Construct new filename: D123_PRIM_OriginalName.txt
        # Clean up the original name slightly to remove double extensions if needed
        clean_name = old_filename.replace("_OCR.txt", "")
        new_filename = f"{stable_id}_PRIM_{clean_name}_OCR.txt"
        
        old_path = os.path.join(PRIMARY_RECORDS, old_filename)
        new_path = os.path.join(PRIMARY_RECORDS, new_filename)
        
        # Rename
        try:
            os.rename(old_path, new_path)
            renamed_count += 1
            
            # Create Index Entry
            row = {
                'StableID': stable_id,
                'Filename': new_filename,
                'Category': 'PRIM',
                'SourceType': 'OCR_Result',
                'Provenance': 'Scribe_Agent',
                'Jurisdiction': 'Unknown', # Will be filled by Analyst later
                'People_Entities': '',
                'Geography': '',
                'Time_Date': '',
                'EvidenceType': 'Primary',
                'Reliability': 'Unverified',
                'OCR_Status': 'Yes',
                'Status': 'Pending', # Ready for Smart Queue
                'Notes': f"Auto-indexed from OCR batch. Original: {old_filename}",
                'FilePath': new_path
            }
            new_rows.append(row)
            
            print(f"[{stable_id}] Renamed {old_filename} -> {new_filename}")
            next_id += 1
            
        except Exception as e:
            print(f"Error renaming {old_filename}: {e}")

    # 4. Append to Master Index
    if new_rows:
        headers = ['StableID','Filename','Category','SourceType','Provenance','Jurisdiction','People_Entities','Geography','Time_Date','EvidenceType','Reliability','OCR_Status','Status','Notes','FilePath']
        
        # Check if file exists to write headers
        file_exists = os.path.exists(MASTER_INDEX)
        
        with open(MASTER_INDEX, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers, delimiter='\t')
            if not file_exists:
                writer.writeheader()
            writer.writerows(new_rows)
            
        print(f"Successfully added {len(new_rows)} entries to Master Index.")
        print(f"New Max ID: D{next_id - 1}")

if __name__ == "__main__":
    main()
