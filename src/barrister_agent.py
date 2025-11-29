import os
import re
import argparse

# Configuration
DOSSIER_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Master_Evidence_Dossier.md"
INDEX_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Master_Index_Expanded.tsv"
LOG_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Barrister_Log.tsv"
STAGING_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Drafts\Thematic_Staging"
OUTPUT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Drafts"
FINAL_OUTPUT = os.path.join(OUTPUT_DIR, "Draft_Specific_Claim.md")

# Legal Themes & Keywords
THEMES = {
    "Fiduciary_Duty_Negligence": [
        "duty", "protect", "negligence", "fail", "omission", "breach", "trust", "best interest"
    ],
    "Land_Reduction_Trespass": [
        "reduce", "cut off", "trespass", "encroach", "acre", "survey", "boundary", "reserve", "10", "spatsum"
    ],
    "Water_Rights_Fishing": [
        "water", "fish", "creek", "river", "irrigation", "ditch", "license", "riparian"
    ],
    "Governance_Sovereignty": [
        "chief", "council", "band", "nation", "sovereign", "title", "right", "jurisdiction"
    ],
    "Coercion_Duress": [
        "force", "threat", "pressure", "sign", "agree", "consent", "illegal"
    ]
}

def load_index():
    """
    Loads the Master Index into a dictionary for metadata lookup.
    Returns: { 'D123': { 'Filename': ..., 'Category': ..., 'FilePath': ... } }
    """
    index_data = {}
    if not os.path.exists(INDEX_PATH):
        print("Warning: Master Index not found. Metadata will be limited.")
        return index_data

    print("Loading Master Index...")
    with open(INDEX_PATH, 'r', encoding='utf-8') as f:
        header = f.readline().strip().split('\t')
        # Map column names to indices
        col_map = {name: i for i, name in enumerate(header)}
        
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) > 1:
                d_id = parts[0] # Assuming StableID is first
                
                # Safely get values
                def get_val(col_name):
                    idx = col_map.get(col_name)
                    if idx is not None and idx < len(parts):
                        return parts[idx]
                    return "N/A"

                index_data[d_id] = {
                    'Filename': get_val('Filename'),
                    'Category': get_val('Category'),
                    'Provenance': get_val('Provenance'),
                    'Year': get_val('Time_Date'),
                    'FilePath': get_val('FilePath')
                }
    return index_data

def build_queue():
    """
    Scans the Dossier for headers and builds a byte-offset index.
    """
    print(f"Scanning {DOSSIER_PATH} for evidence blocks...")
    
    if not os.path.exists(DOSSIER_PATH):
        print("Error: Dossier not found.")
        return

    entries = []
    current_id = None
    start_offset = 0
    
    with open(DOSSIER_PATH, 'rb') as f:
        # We read line by line in binary mode to track byte offsets accurately
        offset = 0
        for line in f:
            line_len = len(line)
            try:
                decoded = line.decode('utf-8', errors='ignore')
            except:
                decoded = ""
            
            # Check for header: ## D... or ## [D...
            match = re.match(r'^## \[?(D\d+)', decoded)
            if match:
                # If we were tracking a block, close it
                if current_id:
                    length = offset - start_offset
                    entries.append((current_id, start_offset, length, "Pending"))
                
                # Start new block
                current_id = match.group(1)
                start_offset = offset
            
            offset += line_len
        
        # Add the last block
        if current_id:
            length = offset - start_offset
            entries.append((current_id, start_offset, length, "Pending"))

    # Write to Log
    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        f.write("SourceID\tOffset\tLength\tStatus\n")
        for entry in entries:
            f.write(f"{entry[0]}\t{entry[1]}\t{entry[2]}\t{entry[3]}\n")
            
    print(f"Queue built. Found {len(entries)} evidence blocks.")
    print(f"Log saved to: {LOG_PATH}")

def process_batch(batch_size=50):
    """
    Processes the next N pending items from the queue.
    """
    if not os.path.exists(LOG_PATH):
        print("Error: Queue not found. Run with --mode build-queue first.")
        return

    # Load Index for Metadata
    index_data = load_index()

    # Read Queue
    queue = []
    with open(LOG_PATH, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    header = lines[0]
    for line in lines[1:]:
        parts = line.strip().split('\t')
        if len(parts) == 4:
            queue.append({'id': parts[0], 'offset': int(parts[1]), 'length': int(parts[2]), 'status': parts[3]})

    # Find Pending
    pending = [item for item in queue if item['status'] == 'Pending']
    if not pending:
        print("No pending items found.")
        return

    batch = pending[:batch_size]
    print(f"Processing batch of {len(batch)} items...")

    # Ensure staging dir exists
    if not os.path.exists(STAGING_DIR):
        os.makedirs(STAGING_DIR)

    # Process
    with open(DOSSIER_PATH, 'rb') as f:
        for item in batch:
            f.seek(item['offset'])
            content_bytes = f.read(item['length'])
            content = content_bytes.decode('utf-8', errors='ignore')
            
            # Enhance Content with Metadata
            d_id = item['id']
            meta = index_data.get(d_id, {})
            
            # Construct Header
            enhanced_header = f"## Document {d_id}\n"
            if meta:
                enhanced_header += f"**Title:** `{meta.get('Filename', 'Unknown')}`  \n"
                enhanced_header += f"**Date:** {meta.get('Year', 'N/A')} | **Category:** {meta.get('Category', 'N/A')} | **Provenance:** {meta.get('Provenance', 'N/A')}  \n"
                
                # Create Relative Link
                abs_path = meta.get('FilePath', '')
                if abs_path and os.path.exists(abs_path):
                    # Try to make it relative to the output file location for portability
                    # But for now, absolute path or simple file URI is safer for local VS Code use
                    file_uri = f"file:///{abs_path.replace(os.sep, '/')}"
                    enhanced_header += f"**Source:** [Open File]({file_uri})  \n"
            
            enhanced_header += "\n"
            
            # Replace the original "## D..." header line in content with our enhanced one
            # We assume the first line is the header
            lines = content.split('\n', 1)
            if len(lines) > 1:
                body = lines[1]
            else:
                body = content

            final_content = enhanced_header + body

            # Categorize
            categorized = False
            content_lower = content.lower()
            
            for theme, keywords in THEMES.items():
                if any(kw in content_lower for kw in keywords):
                    theme_file = os.path.join(STAGING_DIR, f"{theme}.md")
                    with open(theme_file, 'a', encoding='utf-8') as tf:
                        tf.write(f"\n{final_content}\n---\n")
                    categorized = True
            
            if not categorized:
                theme_file = os.path.join(STAGING_DIR, "Uncategorized.md")
                with open(theme_file, 'a', encoding='utf-8') as tf:
                    tf.write(f"\n{final_content}\n---\n")
            
            # Update status in memory
            item['status'] = 'Complete'

    # Update Log File
    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        f.write(header)
        for item in queue:
            f.write(f"{item['id']}\t{item['offset']}\t{item['length']}\t{item['status']}\n")
            
    print(f"Batch complete. {len(pending) - len(batch)} items remaining.")

def compile_brief():
    """
    Merges staging files into the final brief.
    """
    if not os.path.exists(STAGING_DIR):
        print("No staging directory found.")
        return

    print("Compiling final brief...")
    
    with open(FINAL_OUTPUT, 'w', encoding='utf-8') as out:
        out.write("# Draft Specific Claim: Statement of Facts\n")
        out.write("**Generated by:** The Barrister Agent\n")
        out.write(f"**Date:** {os.popen('date /t').read().strip()}\n\n")
        
        for filename in os.listdir(STAGING_DIR):
            if filename.endswith(".md"):
                theme_name = filename.replace(".md", "").replace("_", " ")
                out.write(f"## Theme: {theme_name}\n\n")
                
                with open(os.path.join(STAGING_DIR, filename), 'r', encoding='utf-8') as infile:
                    out.write(infile.read())
                
                out.write("\n\n")
                
    print(f"Draft compiled at: {FINAL_OUTPUT}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Barrister Agent: Legal Narrative Assembler")
    parser.add_argument("--mode", choices=["build-queue", "process-batch", "compile"], required=True, help="Action to perform")
    parser.add_argument("--batch", type=int, default=50, help="Number of items to process in batch mode")
    
    args = parser.parse_args()
    
    if args.mode == "build-queue":
        build_queue()
    elif args.mode == "process-batch":
        process_batch(args.batch)
    elif args.mode == "compile":
        compile_brief()
