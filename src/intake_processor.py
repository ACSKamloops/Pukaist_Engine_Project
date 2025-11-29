#!/usr/bin/env python3
"""
Pukaist Intake Processor (Layer 0)
- Implements the "One Way In" protocol.
- Assigns StableIDs (DOC-XXXXXX).
- Calculates SHA-256 hashes.
- Enforces WORM storage (moves originals to 01_Originals_WORM).
- Creates Metadata Sidecars (.json).
- Routes files to Primary Records (Text) or OCR Queue (Images).
"""

import os
import shutil
import hashlib
import json
import re
import datetime
from pathlib import Path

# --- Configuration ---
ROOT = Path('.').resolve()
INCOMING_DIR = ROOT / '07_Incoming_To_Process'
WORM_DIR = ROOT / '01_Originals_WORM'
PRIMARY_DIR = ROOT / '02_Primary_Records'
OCR_QUEUE_DIR = ROOT / '07_Incoming_To_Process_OCR'
DUPLICATE_DIR = ROOT / '05_Misc_Exhibits' / 'Duplicates'
MASTER_INDEX = ROOT / '00_Index' / 'Master_Index_Expanded.tsv'

# Ensure directories exist
for d in [WORM_DIR, PRIMARY_DIR, OCR_QUEUE_DIR, DUPLICATE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --- Helpers ---

def calculate_sha256(file_path):
    """Calculates the SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def get_next_stable_id():
    """Scans the Master Index to find the next available DOC-ID."""
    max_id = 0
    if MASTER_INDEX.exists():
        with open(MASTER_INDEX, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.split('\t')
                if len(parts) > 0:
                    match = re.match(r'DOC-(\d+)', parts[0])
                    if match:
                        num = int(match.group(1))
                        if num > max_id:
                            max_id = num
                    # Legacy D### support
                    match_legacy = re.match(r'D(\d+)', parts[0])
                    if match_legacy:
                        num = int(match_legacy.group(1))
                        if num > max_id:
                            max_id = num
    
    next_id = max_id + 1
    return f"DOC-{next_id:06d}"

def is_text_file(file_path):
    """Determines if a file is text-ready based on extension."""
    return file_path.suffix.lower() in ['.txt', '.md', '.json', '.tsv', '.csv', '.html']

def load_existing_hashes():
    """Loads all known hashes from the Master Index to prevent duplicates."""
    hashes = set()
    if MASTER_INDEX.exists():
        with open(MASTER_INDEX, 'r', encoding='utf-8') as f:
            header = f.readline().strip().split('\t')
            try:
                hash_idx = header.index('SHA256_Hash')
                for line in f:
                    parts = line.strip().split('\t')
                    if len(parts) > hash_idx:
                        hashes.add(parts[hash_idx])
            except ValueError:
                pass # Hash column might not exist yet
    return hashes

# --- Main Logic ---

def process_intake():
    print("Starting Intake Process...")
    existing_hashes = load_existing_hashes()
    processed_count = 0
    duplicate_count = 0

    # Walk through incoming files
    for root, _, files in os.walk(INCOMING_DIR):
        for filename in files:
            file_path = Path(root) / filename
            
            # Skip hidden files
            if filename.startswith('.'):
                continue

            print(f"Processing: {filename}")

            # 1. Calculate Hash
            file_hash = calculate_sha256(file_path)

            # 2. Check Duplicates
            if file_hash in existing_hashes:
                print(f"  -> Duplicate detected! Moving to {DUPLICATE_DIR}")
                shutil.move(str(file_path), str(DUPLICATE_DIR / filename))
                duplicate_count += 1
                continue

            # 3. Assign ID
            stable_id = get_next_stable_id()
            print(f"  -> Assigned ID: {stable_id}")

            # 4. Move to WORM (Rename with ID to preserve link)
            worm_filename = f"{stable_id}_{filename}"
            worm_path = WORM_DIR / worm_filename
            shutil.move(str(file_path), str(worm_path))
            print(f"  -> Secured in WORM: {worm_path}")

            # 5. Create Metadata Sidecar
            metadata = {
                "stable_id": stable_id,
                "original_filename": filename,
                "sha256_hash": file_hash,
                "ingest_date": datetime.datetime.now().isoformat(),
                "provenance": "Incoming_To_Process",
                "file_type": file_path.suffix,
                "worm_path": str(worm_path)
            }
            
            sidecar_path = PRIMARY_DIR / f"{stable_id}.json"
            with open(sidecar_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            print(f"  -> Created Sidecar: {sidecar_path}")

            # 6. Route Working Copy
            if is_text_file(file_path):
                # Copy text directly to Primary
                dest_path = PRIMARY_DIR / f"{stable_id}{file_path.suffix}"
                shutil.copy2(str(worm_path), str(dest_path))
                status = "Pending"
                ocr_status = "Yes"
                print(f"  -> Routed to Primary Records (Text)")
            else:
                # Copy images/PDFs to OCR Queue
                dest_path = OCR_QUEUE_DIR / f"{stable_id}{file_path.suffix}"
                shutil.copy2(str(worm_path), str(dest_path))
                status = "Deferred"
                ocr_status = "No"
                print(f"  -> Routed to OCR Queue")

            # 7. Update Master Index
            # Ensure header exists if file is new
            if not MASTER_INDEX.exists():
                with open(MASTER_INDEX, 'w', encoding='utf-8') as f:
                    f.write("StableID\tFilename\tCategory\tSourceType\tProvenance\tJurisdiction\tPeople_Entities\tGeography\tTime_Date\tEvidenceType\tReliability\tOCR_Status\tStatus\tNotes\tFilePath\tSHA256_Hash\n")

            # Append row
            row = [
                stable_id,
                filename,
                "MISC", # Default Category
                "Unknown", # Default SourceType
                "Incoming",
                "", "", "", "", # Keywords empty initially
                "Primary",
                "Unverified",
                ocr_status,
                status,
                f"Original: {filename}",
                str(dest_path),
                file_hash
            ]
            
            with open(MASTER_INDEX, 'a', encoding='utf-8') as f:
                f.write('\t'.join(row) + '\n')
            
            # Update local hash set to prevent duplicates within same batch
            existing_hashes.add(file_hash)
            processed_count += 1

    print(f"Intake Complete. Processed: {processed_count}, Duplicates: {duplicate_count}")

if __name__ == "__main__":
    process_intake()
