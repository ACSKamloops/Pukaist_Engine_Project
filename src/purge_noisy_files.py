import os
import csv
import shutil
import datetime
import glob

AUDIT_REPORT = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Quality_Audit_Report.tsv"
PROCESSED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records\Processed"
VISION_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
REVIEW_LOG_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"
REVIEWS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews\Consolidated"

def load_log():
    with open(REVIEW_LOG_PATH, 'r', encoding='utf-8') as f:
        return f.readlines()

def save_log(lines):
    with open(REVIEW_LOG_PATH, 'w', encoding='utf-8') as f:
        f.writelines(lines)

def find_source_file(file_id):
    # Look in Processed folder
    pattern = os.path.join(PROCESSED_DIR, f"{file_id}*")
    files = glob.glob(pattern)
    # Filter to ensure exact ID match (D1 vs D10)
    for f in files:
        fname = os.path.basename(f)
        if fname.startswith(f"{file_id}_") or fname.startswith(f"{file_id}."):
            return f
    return None

def purge_files():
    print("Starting Purge of Noisy Files...")
    
    if not os.path.exists(VISION_DIR):
        os.makedirs(VISION_DIR)

    log_lines = load_log()
    log_map = {line.split('\t')[0]: i for i, line in enumerate(log_lines)}
    
    count = 0
    
    with open(AUDIT_REPORT, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            if row["Status"] == "OK":
                continue
                
            file_id = row["FileID"]
            reason = row["Status"]
            review_path = row["FilePath"]
            
            print(f"Purging {file_id} ({reason})...")
            
            # 1. Move Source File
            source_path = find_source_file(file_id)
            if source_path:
                fname = os.path.basename(source_path)
                dest_path = os.path.join(VISION_DIR, fname)
                try:
                    shutil.move(source_path, dest_path)
                    print(f"  > Moved source to Vision Required")
                except Exception as e:
                    print(f"  > Error moving source: {e}")
            else:
                print(f"  > Source file not found in Processed")

            # 2. Update Log
            if file_id in log_map:
                idx = log_map[file_id]
                parts = log_lines[idx].strip().split('\t')
                while len(parts) < 7:
                    parts.append("")
                
                parts[1] = "Deferred"
                parts[2] = datetime.datetime.now().strftime("%Y-%m-%d")
                parts[5] = f"Audit Failed: {reason}" # Summary column
                
                log_lines[idx] = "\t".join(parts) + "\n"
                print(f"  > Log updated to Deferred")

            # 3. Delete Review File
            if os.path.exists(review_path):
                try:
                    os.remove(review_path)
                    print(f"  > Deleted review file")
                except Exception as e:
                    print(f"  > Error deleting review: {e}")
            
            count += 1

    save_log(log_lines)
    print(f"Purge Complete. Processed {count} files.")

if __name__ == "__main__":
    purge_files()