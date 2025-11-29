import os
import shutil
import datetime

# Configuration
SOURCE_ROOT = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process\APS_Backlog\02_Primary_Records\APS_Collections"
OCR_DEST = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Pending_OCR"
TEXT_DEST = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records\Unsorted"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Logs\Review_Log.tsv"
START_ID = 844

def get_next_id(current_id):
    return f"D{current_id}"

def log_entry(file_id, status, notes=""):
    date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    entry = f"{file_id}\t{status}\t{date_str}\tGatekeeper\t{notes}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry)

def process_collections():
    current_id = START_ID
    
    # Walk through the collections
    for root, dirs, files in os.walk(SOURCE_ROOT):
        # We only want to process the leaf directories that contain the actual files
        # If a directory has subdirectories, we skip it (unless it also has files we want to process separately, but let's assume leaf nodes for now)
        
        # Heuristic: If a folder contains image files, it's a candidate for OCR batching.
        has_images = any(f.lower().endswith(('.jpg', '.jpeg', '.tiff', '.tif', '.png')) for f in files)
        has_text = any(f.lower().endswith(('.pdf', '.txt', '.doc', '.docx')) for f in files)
        
        if has_images:
            # It's an image batch
            folder_name = os.path.basename(root)
            stable_id = get_next_id(current_id)
            new_folder_name = f"{stable_id}_{folder_name}"
            dest_path = os.path.join(OCR_DEST, new_folder_name)
            
            print(f"Processing Image Batch: {folder_name} -> {stable_id}")
            
            try:
                # Move the entire folder
                shutil.move(root, dest_path)
                log_entry(stable_id, "Deferred", f"Moved to OCR Queue: {new_folder_name}")
                current_id += 1
            except Exception as e:
                print(f"Error moving {root}: {e}")
                
        elif has_text:
            # It's a text batch (or single files)
            # If it's just text files, we might want to move them individually or as a folder?
            # The instructions say "Moves text files to 02_Primary_Records".
            # Let's move the files individually if they are text.
            
            for f in files:
                if f.lower().endswith(('.pdf', '.txt', '.doc', '.docx')):
                    stable_id = get_next_id(current_id)
                    new_filename = f"{stable_id}_PRIM_{f}"
                    dest_path = os.path.join(TEXT_DEST, new_filename)
                    
                    print(f"Processing Text File: {f} -> {stable_id}")
                    
                    try:
                        shutil.move(os.path.join(root, f), dest_path)
                        log_entry(stable_id, "Pending", f"Moved to Primary Records: {new_filename}")
                        current_id += 1
                    except Exception as e:
                        print(f"Error moving {f}: {e}")

if __name__ == "__main__":
    if not os.path.exists(TEXT_DEST):
        os.makedirs(TEXT_DEST)
    if not os.path.exists(OCR_DEST):
        os.makedirs(OCR_DEST)
        
    process_collections()
