import os
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import datetime
import random

# Configuration
SOURCE_DIRS = [
    r"c:\Users\Astra\Documents\Pukaist\Reference Material\05_Misc_Exhibits",
    r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records"
]
OUTPUT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Output"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Smart_Batch_Log.txt"
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Setup Tesseract
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

def log(message, console=True):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    if console:
        print(entry)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def needs_ocr(file_path):
    """
    Determines if a PDF needs OCR by checking for existing text.
    Returns True if the file has minimal or no text.
    """
    try:
        doc = fitz.open(file_path)
        total_text_len = 0
        num_pages = len(doc)
        
        # Check a sample of pages
        # Strategy: Check first 10 pages + 5 random pages from the rest
        pages_to_check = []
        
        # First 10 pages (or all if < 10)
        for i in range(min(10, num_pages)):
            pages_to_check.append(i)
            
        # 5 random pages from the rest (if document is long enough)
        if num_pages > 10:
            remaining_pages = list(range(10, num_pages))
            random_sample = random.sample(remaining_pages, min(5, len(remaining_pages)))
            pages_to_check.extend(random_sample)
                
        # Deduplicate indices (just in case)
        pages_to_check = sorted(list(set(pages_to_check)))
        
        for i in pages_to_check:
            text = doc[i].get_text()
            total_text_len += len(text.strip())
            
            # Optimization: If we already found enough text, stop checking
            # Threshold: 100 characters of text implies it's searchable
            if total_text_len > 100:
                doc.close()
                return False
            
        doc.close()
        
        # If after checking sample pages we still have < 100 chars, it's probably an image scan
        return True
        
    except Exception as e:
        log(f"Error checking {file_path}: {e}", console=False)
        return False # Skip if we can't read it

def process_pdf(file_path):
    try:
        doc = fitz.open(file_path)
        full_text = ""
        
        log(f"OCRing: {os.path.basename(file_path)} ({len(doc)} pages)", console=True)
        
        for page_num, page in enumerate(doc):
            # Render page to image
            pix = page.get_pixmap(dpi=300)
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            
            # OCR
            text = pytesseract.image_to_string(image)
            full_text += f"\n--- Page {page_num + 1} ---\n{text}"
            
        return full_text
    except Exception as e:
        log(f"ERROR processing {file_path}: {e}", console=True)
        return None

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    log("Starting Smart Batch OCR Process...", console=True)
    
    processed_count = 0
    skipped_count = 0
    
    for source_dir in SOURCE_DIRS:
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.lower().endswith(".pdf"):
                    file_path = os.path.join(root, file)
                    output_path = os.path.join(OUTPUT_DIR, file + ".txt")
                    
                    # Skip if already processed
                    if os.path.exists(output_path):
                        skipped_count += 1
                        continue

                    # Check if it actually needs OCR
                    if needs_ocr(file_path):
                        text_content = process_pdf(file_path)
                        if text_content:
                            with open(output_path, "w", encoding="utf-8") as f:
                                f.write(text_content)
                            processed_count += 1
                    else:
                        # log(f"Skipping {file} (Text layer detected)", console=False)
                        skipped_count += 1
                        
                    if (processed_count + skipped_count) % 10 == 0:
                        print(f"Scanned {processed_count + skipped_count} files. OCR'd: {processed_count}. Skipped: {skipped_count}.")

    log(f"Smart Batch Complete. OCR'd: {processed_count}, Skipped: {skipped_count}", console=True)

if __name__ == "__main__":
    main()
