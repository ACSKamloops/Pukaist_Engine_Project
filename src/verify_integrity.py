import csv
import os
import glob

LOG_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"
REVIEWS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews"

def verify_integrity():
    print("Starting Integrity Verification...")
    
    if not os.path.exists(LOG_PATH):
        print(f"Error: Log file not found at {LOG_PATH}")
        return

    reviewed_entries = []
    try:
        with open(LOG_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            for row in reader:
                if row['Status'] == 'Reviewed':
                    reviewed_entries.append(row)
    except Exception as e:
        print(f"Error reading log: {e}")
        return

    total_reviewed = len(reviewed_entries)
    print(f"Total 'Reviewed' entries in Log: {total_reviewed}")

    # Check for duplicates
    file_ids = [r['FileID'] for r in reviewed_entries]
    unique_ids = set(file_ids)
    if len(file_ids) != len(unique_ids):
        print(f"WARNING: Duplicate FileIDs found! Total: {len(file_ids)}, Unique: {len(unique_ids)}")
    else:
        print(f"All {len(unique_ids)} FileIDs are unique.")

    # Verify Review Files
    missing_files = 0
    valid_source = 0
    valid_context = 0
    
    print("\nChecking individual review files...")
    
    for entry in reviewed_entries:
        file_id = entry['FileID']
        review_path = os.path.join(REVIEWS_DIR, f"Review_{file_id}.md")
        
        if not os.path.exists(review_path):
            # print(f"MISSING: {review_path}")
            missing_files += 1
            continue
            
        try:
            with open(review_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Check Source
            if "**Source:**" in content:
                valid_source += 1
            
            # Check Context (Hits or Full Text)
            if "### Hit" in content or "## Full Document Text" in content:
                valid_context += 1
                
        except Exception as e:
            print(f"Error reading {review_path}: {e}")

    print("-" * 30)
    print(f"Files Found: {total_reviewed - missing_files}/{total_reviewed}")
    print(f"Valid Source Metadata: {valid_source}/{total_reviewed}")
    print(f"Valid Context/Content: {valid_context}/{total_reviewed}")
    
    if missing_files == 0 and valid_source == total_reviewed and valid_context == total_reviewed:
        print("\nSUCCESS: All entries are accounted for and contain required data.")
    else:
        print("\nWARNING: Some discrepancies found.")

if __name__ == "__main__":
    verify_integrity()
