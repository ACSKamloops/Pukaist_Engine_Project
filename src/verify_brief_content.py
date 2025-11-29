import os
import re

TARGET_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Thematic_Briefs\Land_Reduction_Trespass.md"

def generate_manifest():
    if not os.path.exists(TARGET_FILE):
        print("File not found.")
        return

    print(f"Scanning {os.path.basename(TARGET_FILE)}...")
    print(f"File Size: {os.path.getsize(TARGET_FILE) / (1024*1024):.2f} MB")
    
    doc_count = 0
    with open(TARGET_FILE, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith("## Document D"):
                doc_count += 1
                if doc_count <= 10:
                    print(f"  Found: {line.strip()}")
    
    print(f"\nTotal Documents Found: {doc_count}")

if __name__ == "__main__":
    generate_manifest()
