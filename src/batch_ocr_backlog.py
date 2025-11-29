import os
import sys
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import time
import datetime

# Configuration
SOURCE_DIRS = [
    r"c:\Users\Astra\Documents\Pukaist\Reference Material\05_Misc_Exhibits",
    r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records" # Added per general "OCR everything" intent, filtered by need
]
OUTPUT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Output"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Log.txt"
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Setup Tesseract
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

def log(message, console=False):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    if console:
        print(entry)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def is_processed(filename):
    # Check if text file exists
    txt_name = filename + ".txt"
    return os.path.exists(os.path.join(OUTPUT_DIR, txt_name))

def process_pdf(file_path):
    try:
        doc = fitz.open(file_path)
        full_text = ""
        
        # Log to file only, not console, to prevent buffer overflow
        log(f"Processing: {file_path} ({len(doc)} pages)", console=False)
        
        for page_num, page in enumerate(doc):
            # Render page to image
            pix = page.get_pixmap(dpi=300)
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            
            # OCR
            text = pytesseract.image_to_string(image)
            full_text += f"\n--- Page {page_num + 1} ---\n{text}"
            
            # Optional: Free up memory
            del pix
            del image

        return full_text
    except Exception as e:
        log(f"ERROR processing {file_path}: {e}", console=True)
        return None

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    log("Starting Batch OCR Process...", console=True)
    
    count = 0
    errors = 0
    skipped = 0
    total_files_processed_session = 0
    
    for source_dir in SOURCE_DIRS:
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.lower().endswith(".pdf"):
                    file_path = os.path.join(root, file)
                    
                    if is_processed(file):
                        # log(f"Skipping {file} (Already processed)")
                        skipped += 1
                        continue
                        
                    text_content = process_pdf(file_path)
                    
                    if text_content:
                        output_path = os.path.join(OUTPUT_DIR, file + ".txt")
                        with open(output_path, "w", encoding="utf-8") as f:
                            f.write(text_content)
                        log(f"Saved: {output_path}", console=False)
                        count += 1
                    else:
                        errors += 1
                    
                    total_files_processed_session += 1
                    if total_files_processed_session % 5 == 0:
                        print(f"Progress: Processed {count} files so far (Skipped {skipped}, Errors {errors})...")
                        
    log(f"Batch Complete. Processed: {count}, Skipped: {skipped}, Errors: {errors}", console=True)

if __name__ == "__main__":
    main()
