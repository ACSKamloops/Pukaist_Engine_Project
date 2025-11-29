import os
import re
import glob
import csv
import shutil
import argparse
from pathlib import Path

# Configuration
PRIMARY_RECORDS = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records"
VISION_REQUIRED = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
OUTPUT_REPORT = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Quality_Audit_Report.tsv"

def calculate_quality_scores(text):
    if not text or len(text.strip()) < 50:
        return 0.0, 0.0, 0.0, "Empty/Short"

    # 1. Stop Word Density
    common_words = {
        'the', 'and', 'of', 'to', 'in', 'is', 'that', 'it', 'for', 'on', 'with', 'as', 'by', 'at', 
        'this', 'from', 'or', 'an', 'be', 'are', 'was', 'were', 'not', 'have', 'has', 'had',
        'le', 'la', 'les', 'de', 'et', 'un', 'une', 'est', 'pour', 'dans', 'au', 'aux', 'par', 'sur' # French support
    }
    
    words = re.findall(r'\b[a-z]{2,}\b', text.lower())
    total_words = len(words)
    if total_words == 0:
        return 0.0, 1.0, 0.0, "No Words"
        
    stop_word_count = sum(1 for w in words if w in common_words)
    stop_word_density = stop_word_count / total_words

    # 2. Garbage Character Ratio (Non-Alphanumeric)
    # We exclude spaces and common punctuation from "garbage"
    clean_chars = len(re.findall(r'[a-zA-Z0-9\s\.,;:\-\'\"]', text))
    total_chars = len(text)
    garbage_ratio = 1.0 - (clean_chars / total_chars)

    # 3. Average Word Length
    avg_word_len = sum(len(w) for w in words) / total_words

    status = "OK"
    # Updated Thresholds per PESS Architecture
    if stop_word_density < 0.05: 
        status = "Low Stop Words (<5%)"
    if garbage_ratio > 0.40: 
        status = "High Garbage (>40%)"
    if avg_word_len > 20: 
        status = "Long Words (>20 chars)"
    
    return stop_word_density, garbage_ratio, avg_word_len, status

def audit_directory(target_dir, purge=False):
    print(f"Starting Quality Audit of {target_dir}...")
    
    # Scan for text files
    files = glob.glob(os.path.join(target_dir, "*.txt"))
    results = []
    purge_count = 0

    for file_path in files:
        filename = os.path.basename(file_path)
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"Error reading {filename}: {e}")
            continue
            
        density, garbage, avg_len, status = calculate_quality_scores(content)
        
        results.append({
            "Filename": filename,
            "Status": status,
            "StopWordDensity": f"{density:.2f}",
            "GarbageRatio": f"{garbage:.2f}",
            "AvgWordLen": f"{avg_len:.1f}",
            "FilePath": file_path
        })

        if status != "OK" and purge:
            # Move to Vision Required
            dest = os.path.join(VISION_REQUIRED, filename)
            os.makedirs(VISION_REQUIRED, exist_ok=True)
            shutil.move(file_path, dest)
            print(f"  [PURGED] {filename} -> {status}")
            purge_count += 1

    # Write Report
    with open(OUTPUT_REPORT, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["Filename", "Status", "StopWordDensity", "GarbageRatio", "AvgWordLen", "FilePath"], delimiter='\t')
        writer.writeheader()
        writer.writerows(results)
        
    # Summary
    bad_files = [r for r in results if r["Status"] != "OK"]
    print(f"Audit Complete. Scanned {len(results)} files.")
    print(f"Found {len(bad_files)} noisy files.")
    if purge:
        print(f"Purged {purge_count} files to {VISION_REQUIRED}")
    print(f"Report saved to {OUTPUT_REPORT}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit text quality and purge noisy files.")
    parser.add_argument("--target", default=PRIMARY_RECORDS, help="Directory to scan")
    parser.add_argument("--purge", action="store_true", help="Move failed files to Vision_Required")
    args = parser.parse_args()
    
    audit_directory(args.target, args.purge)