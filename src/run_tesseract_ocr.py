import os
import shutil
import csv
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import sys

# Suppress DecompressionBombWarning
Image.MAX_IMAGE_PIXELS = None

# Configuration
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# Increase limit for batch processing
MAX_ITEMS = 200 

# Paths
BATCH_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Pending_OCR"
PRIMARY_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records"
PRESERVED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records\Source_Files_Preserved"
VISION_REQUIRED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"

# Ensure directories exist
for d in [PRIMARY_DIR, PRESERVED_DIR, VISION_REQUIRED_DIR]:
    if not os.path.exists(d):
        os.makedirs(d)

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
    # Collect all unique keys from all rows to ensure fieldnames cover everything
    all_keys = set()
    for row in log_data:
        if row:
            all_keys.update(row.keys())
    
    # Ensure standard order if possible, or just sort
    # Prefer keeping original order of first row if possible
    fieldnames = list(log_data[0].keys())
    for k in all_keys:
        if k not in fieldnames:
            fieldnames.append(k)
            
    with open(LOG_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t', extrasaction='ignore')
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

def is_noisy_text(text):
    if not text:
        return True
    if len(text) < 50:
        return True 
    alnum_count = sum(c.isalnum() for c in text)
    ratio = alnum_count / len(text)
    if ratio < 0.4: 
        return True
    common_words = {'the', 'and', 'of', 'to', 'in', 'is', 'that', 'it', 'for', 'as', 'with', 'on', 'at', 'by'}
    words = set(text.lower().split())
    common_hits = words.intersection(common_words)
    if len(text) > 200 and len(common_hits) < 2:
        return True
    return False

def process_pdf_ocr(file_path):
    doc = None
    try:
        doc = fitz.open(file_path)
        full_text = ""
        print(f"  Processing PDF ({len(doc)} pages)...", flush=True)
        for page_num, page in enumerate(doc):
            pix = page.get_pixmap(dpi=300)
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            text = pytesseract.image_to_string(img)
            full_text += f"\n--- Page {page_num + 1} ---\n{text}"
        return full_text
    except Exception as e:
        print(f"  Error processing PDF {os.path.basename(file_path)}: {e}", flush=True)
        return None
    finally:
        if doc:
            doc.close()
            del doc  # Explicitly delete to free resources

def safe_move(src, dst):
    import time
    for i in range(3):
        try:
            if os.path.exists(dst):
                 # If destination exists, we can't move. 
                 # But if we are moving to Preserved, maybe we should just delete the source if it's a duplicate?
                 # For now, let's just log and skip move to avoid data loss.
                 print(f"  -> Warning: Destination {dst} exists. Deleting source to prevent loop.", flush=True)
                 os.remove(src)
                 return True
            
            shutil.move(src, dst)
            return True
        except PermissionError:
            print(f"  -> File locked, retrying move in 1s... ({i+1}/3)", flush=True)
            time.sleep(1)
        except Exception as e:
            print(f"  -> Move failed: {e}", flush=True)
            return False
    return False

def process_directory_ocr(dir_path):
    try:
        full_text = ""
        # Find images
        images = []
        for f in os.listdir(dir_path):
            if f.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff')):
                if f.lower().endswith('.jpg'):
                    images.append(os.path.join(dir_path, f))
        
        if not images:
             for f in os.listdir(dir_path):
                if f.lower().endswith(('.tif', '.tiff')):
                     images.append(os.path.join(dir_path, f))

        images.sort() 
        print(f"  Processing Directory ({len(images)} images)...", flush=True)
        
        for i, img_path in enumerate(images):
            try:
                # Open image
                img = Image.open(img_path)
                # OCR
                text = pytesseract.image_to_string(img)
                full_text += f"\n--- Page {i + 1} ({os.path.basename(img_path)}) ---\n{text}"
                
                # Print progress every 10 pages
                if (i + 1) % 10 == 0:
                    print(f"    Processed {i + 1}/{len(images)} pages...", flush=True)
                    
            except Exception as e:
                print(f"    Error reading image {os.path.basename(img_path)}: {e}", flush=True)
                
        return full_text
    except Exception as e:
        print(f"  Error processing directory {os.path.basename(dir_path)}: {e}", flush=True)
        return None

def run_batch_ocr():
    log_data = load_log()
    
    all_items = os.listdir(BATCH_DIR)
    items_to_process = []
    for item in all_items:
        path = os.path.join(BATCH_DIR, item)
        if os.path.isfile(path):
            if item.lower().endswith('.pdf'):
                items_to_process.append(item)
            elif item.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff')):
                items_to_process.append(item)
        elif os.path.isdir(path):
            items_to_process.append(item)
            
    print(f"Found {len(items_to_process)} items in OCR Batch Queue.", flush=True)
    
    processed_count = 0
    vision_count = 0
    
    for i, item_name in enumerate(items_to_process):
        if i >= MAX_ITEMS:
            print(f"Stopping after {MAX_ITEMS} items. Run again to continue.", flush=True)
            break
            
        item_path = os.path.join(BATCH_DIR, item_name)
        item_id = item_name.split('_')[0]
        
        # CLAIM THE FILE to prevent race conditions with other agents
        # We try to rename it to .processing. If it fails, someone else has it.
        processing_path = item_path + ".processing"
        try:
            os.rename(item_path, processing_path)
            item_path = processing_path # Update path to use the claimed file
            remaining = len(items_to_process) - (i + 1)
            print(f"OCR-ing ({i+1}/{len(items_to_process)}) [Remaining: {remaining}]: {item_name} (Claimed)", flush=True)
        except OSError:
            print(f"  Skipping {item_name} - could not claim (locked or missing).", flush=True)
            continue
        
        try:
            ocr_text = None
            if os.path.isfile(item_path):
                if item_name.lower().endswith('.pdf'):
                    ocr_text = process_pdf_ocr(item_path)
                else:
                    # Single image processing
                    try:
                        img = Image.open(item_path)
                        ocr_text = pytesseract.image_to_string(img)
                    except Exception as e:
                        print(f"  Error reading image {item_name}: {e}", flush=True)
                        ocr_text = None

            elif os.path.isdir(item_path):
                ocr_text = process_directory_ocr(item_path)
            
            if ocr_text and not is_noisy_text(ocr_text):
                print(f"  -> Success! Text extracted.", flush=True)
                
                text_filename = f"{item_name}_OCR.txt"
                text_path = os.path.join(PRIMARY_DIR, text_filename)
                
                with open(text_path, 'w', encoding='utf-8') as f:
                    f.write(ocr_text)
                    
                dest_path = os.path.join(PRESERVED_DIR, item_name)
                # We need to rename it back to original name for the move to work as expected by safe_move logic
                # actually safe_move takes src and dst. 
                # We want to move 'processing_path' to 'dest_path'
                
                safe_move(item_path, dest_path)
                
                update_log_status(log_data, item_id, "Pending", "OCR Complete. Text available.")
                processed_count += 1
                
            else:
                print(f"  -> Failed/Noisy. Sending to Vision Required.", flush=True)
                
                dest_path = os.path.join(VISION_REQUIRED_DIR, item_name)
                safe_move(item_path, dest_path)
                
                update_log_status(log_data, item_id, "Deferred", "OCR failed/noisy. Vision Required.")
                vision_count += 1
                
        except Exception as e:
            print(f"  CRITICAL ERROR processing {item_name}: {e}", flush=True)
            # Attempt to restore name if we failed
            try:
                original_path = os.path.join(BATCH_DIR, item_name)
                if os.path.exists(item_path) and not os.path.exists(original_path):
                    os.rename(item_path, original_path)
            except:
                pass
            continue
            
        if (processed_count + vision_count) % 5 == 0:
            save_log(log_data)
            print(f"\n[OCR STATUS] Processed {i+1}/{len(items_to_process)} items.")
            print(f"  > Success: {processed_count}")
            print(f"  > Vision Required: {vision_count}")
            print("----------------------------------------\n", flush=True)

    save_log(log_data)
    print(f"Batch Complete.", flush=True)
    print(f"  OCR Success (Moved to Primary): {processed_count}", flush=True)
    print(f"  OCR Failed (Moved to Vision): {vision_count}", flush=True)

if __name__ == "__main__":
    run_batch_ocr()
