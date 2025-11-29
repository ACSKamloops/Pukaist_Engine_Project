import os
import csv
import re
import sys

# Configuration
WORKSPACE_ROOT = r"c:\Users\Astra\Documents\Pukaist\Reference Material"
MASTER_INDEX = os.path.join(WORKSPACE_ROOT, "00_Index", "Master_Index_Expanded.tsv")
OUTPUT_QUEUE = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Refinement_Queue_Smart.tsv")
QUEUES_DIR = os.path.join(WORKSPACE_ROOT, "99_Working_Files", "Queues")
PROCESSED_DIR = os.path.join(WORKSPACE_ROOT, "02_Primary_Records", "Processed")

# Context Window (Characters)
CONTEXT_PADDING = 2000 

# Keywords
GLOBAL_KEYWORDS = [
    "Pukaist", "Pokheitsk", "Pokeist", "Pokhaist", "Toketic",
    "Spatsum", "Reserve No. 10", "IR 10", "IR10", "Reserve No. 11", "IR 11", "IR11",
    "Cook's Ferry", "Cooks Ferry", "Tetlanetea", "Tetlenitsa", "Teetleneetsah",
    "Nlaka'pamux", "Thompson River", "Lytton Agency", "Kamloops Agency", "Indian Reserve",
    "Chief", "Band", "Department of Indian Affairs", "DIA"
]

# Exclude Keywords (Poison Pills - If snippet contains these, discard)
EXCLUDE_KEYWORDS = [
    "Cowichan", "Kootenay", "Nass", "Skeena", "Babine", "Manitoba", "Treaty No."
]

THEMES = {
    "Land_Reduction_Trespass": [
        "Survey", "Acre", "Boundary", "Trespass", "Encroach", "Railway", "CPR", "Right of Way", 
        "Pre-emption", "Reduction", "Cut-off", "McKenna", "Sproat", "O'Reilly", "Reserve Commission"
    ],
    "Governance_Sovereignty": [
        "Chief", "Council", "Election", "Vote", "Headman", "Sovereignty", "Title", "Jurisdiction",
        "Self-government", "Authority", "Petition", "Memorial", "Delegation"
    ],
    "Fiduciary_Duty_Negligence": [
        "Trust Fund", "Account", "Money", "Payment", "Fraud", "Negligence", "Breach", "Agent",
        "Mismanagement", "Audit", "Interest", "Capital", "Revenue"
    ],
    "Water_Rights_Fishing": [
        "Water", "Ditch", "Irrigation", "Creek", "River", "Fishing", "Salmon", "License", "Record",
        "Riparian", "Flow", "Diversion", "Dam"
    ],
    "Coercion_Duress": [
        "Force", "Threat", "Sign", "Consent", "Surrender", "Police", "Arrest", "Jail", "Pressure",
        "Intimidation", "Refusal", "Protest"
    ]
}

def expand_to_boundary(text, index, direction='end', limit=1500):
    """
    Expands the index to the nearest sentence ending or paragraph break
    to avoid cutting text in mid-sentence.
    """
    if direction == 'end':
        # Slice the text starting from index
        chunk = text[index:min(len(text), index + limit)]
        # Look for paragraph break or sentence end (. ? ! followed by whitespace)
        match = re.search(r'(\n\s*\n|[\.\?!]\s)', chunk)
        if match:
            # print(f"DEBUG: Found boundary at {index + match.end()} (offset {match.end()})")
            return index + match.end()
        # Fallback to nearest space
        match = re.search(r'\s', chunk)
        if match:
            # print(f"DEBUG: Fallback to space at {index + match.end()}")
            return index + match.end()
            
    elif direction == 'start':
        # Slice text ending at index
        start_search = max(0, index - limit)
        chunk = text[start_search:index]
        # Look for paragraph break or sentence end (searching from right)
        # We want the LAST match in the chunk
        matches = list(re.finditer(r'(\n\s*\n|[\.\?!]\s)', chunk))
        if matches:
            return start_search + matches[-1].end()
        # Fallback to nearest space
        matches = list(re.finditer(r'\s', chunk))
        if matches:
            return start_search + matches[-1].end()
            
    return index

def load_index():
    print("Loading Master Index...")
    index_data = {}
    if not os.path.exists(MASTER_INDEX):
        print("Master Index not found!")
        return index_data
        
    with open(MASTER_INDEX, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            stable_id = row['StableID']
            # Store full row for metadata
            index_data[stable_id] = row
    return index_data

def get_all_text_files():
    """
    Walks the Primary Records directory to find all text files.
    Returns a list of (full_path, filename).
    """
    text_files = []
    search_root = os.path.join(WORKSPACE_ROOT, "02_Primary_Records")
    
    print(f"Scanning for text files in {search_root}...")
    
    for root, dirs, files in os.walk(search_root):
        for file in files:
            if file.lower().endswith((".txt", ".html", ".htm")):
                full_path = os.path.join(root, file)
                text_files.append((full_path, file))
                
    return text_files

def extract_id_from_filename(filename):
    """
    Extracts D-ID from filename (e.g., D123_... -> D123).
    """
    match = re.match(r"^(D\d+)", filename)
    if match:
        return match.group(1)
    return None

def scan_file(file_path, doc_id):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return []

    # 1. Global Filter
    if not any(k.lower() in text.lower() for k in GLOBAL_KEYWORDS):
        return [] # Skip file if no Pukaist context

    tasks = []
    
    # 2. Theme Scanning
    for theme, keywords in THEMES.items():
        hits = []
        for kw in keywords:
            # Find all occurrences
            for match in re.finditer(re.escape(kw), text, re.IGNORECASE):
                start = max(0, match.start() - CONTEXT_PADDING)
                end = min(len(text), match.end() + CONTEXT_PADDING)
                hits.append((start, end))
        
        if not hits:
            continue
            
        # Merge overlapping hits
        hits.sort()
        merged = []
        if hits:
            curr_start, curr_end = hits[0]
            for next_start, next_end in hits[1:]:
                if next_start < curr_end: # Overlap
                    curr_end = max(curr_end, next_end)
                else:
                    merged.append((curr_start, curr_end))
                    curr_start, curr_end = next_start, next_end
            merged.append((curr_start, curr_end))

        # AGGREGATE SEQUENTIAL HITS (Super-Task Creation)
        # Combine sequential hits into larger blocks up to 40,000 characters
        # to preserve narrative flow and reduce fragmentation.
        aggregated_tasks = []
        if merged:
            curr_chunk_start = merged[0][0]
            curr_chunk_end = merged[0][1]
            
            for next_start, next_end in merged[1:]:
                # Calculate potential new length if we merge up to the end of the next hit
                # This includes the gap between them.
                potential_length = next_end - curr_chunk_start
                
                if potential_length <= 40000:
                    # Extend the current chunk to include the next hit
                    curr_chunk_end = next_end
                else:
                    # Close current chunk and start a new one
                    aggregated_tasks.append((curr_chunk_start, curr_chunk_end))
                    curr_chunk_start = next_start
                    curr_chunk_end = next_end
            aggregated_tasks.append((curr_chunk_start, curr_chunk_end))
            
        # Create Tasks from Aggregated Chunks
        for i, (start, end) in enumerate(aggregated_tasks):
            # Snap to boundaries (Smart Edges)
            # Ensure we don't start/end in the middle of a sentence
            safe_start = expand_to_boundary(text, start, 'start')
            safe_end = expand_to_boundary(text, end, 'end')
            
            # Check for Poison Keywords in the snippet
            snippet = text[safe_start:safe_end]
            if any(bad_word.lower() in snippet.lower() for bad_word in EXCLUDE_KEYWORDS):
                continue

            length = safe_end - safe_start
            task_id = f"{theme}_{doc_id}_{i}"
            
            tasks.append({
                'TaskID': task_id,
                'Theme': theme,
                'DocumentID': doc_id,
                'SourcePath': file_path,
                'Offset': safe_start,
                'Length': length,
                'Status': 'Pending'
            })
            
    return tasks

def main():
    # 1. Load Index Metadata
    index_map = load_index()
    print(f"Found {len(index_map)} entries in Master Index.")
    
    # 2. Find actual text files on disk
    text_files = get_all_text_files()
    print(f"Found {len(text_files)} text files on disk.")
    
    all_tasks = []
    processed_count = 0
    skipped_count = 0
    orphaned_count = 0
    
    for file_path, filename in text_files:
        # Extract ID
        doc_id = extract_id_from_filename(filename)
        
        if not doc_id:
            # print(f"Skipping {filename}: No ID found.")
            continue

        # DEBUG: Only process D1026 to debug boundary issue
        # if doc_id != "D1026": continue
            
        # Check if in Index (Optional: Process anyway if we want to be aggressive)
        # For now, we process everything that looks like a D-file, 
        # but we can flag if it's missing from index.
        if doc_id not in index_map:
            orphaned_count += 1
            # print(f"Warning: {doc_id} not in Master Index.")
        
        # Scan content
        tasks = scan_file(file_path, doc_id)
        if tasks:
            all_tasks.extend(tasks)
            processed_count += 1
        else:
            skipped_count += 1
            
    print(f"Processed {processed_count} relevant files (contained keywords).")
    print(f"Skipped {skipped_count} files (Text found, but no keywords).")
    print(f"Found {orphaned_count} orphaned files (on disk but not in index).")
    print(f"Generated {len(all_tasks)} smart tasks.")
    
    # Save Master Queue
    with open(OUTPUT_QUEUE, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['TaskID', 'Theme', 'DocumentID', 'SourcePath', 'Offset', 'Length', 'Status']
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
        writer.writeheader()
        writer.writerows(all_tasks)
        
    print(f"Saved smart queue to {OUTPUT_QUEUE}")
    
    # Split into Thematic Queues
    if not os.path.exists(QUEUES_DIR):
        os.makedirs(QUEUES_DIR)
        
    # Clear old queues
    for f in os.listdir(QUEUES_DIR):
        if f.endswith('.tsv'):
            os.remove(os.path.join(QUEUES_DIR, f))

    tasks_by_theme = {}
    for t in all_tasks:
        theme = t['Theme']
        if theme not in tasks_by_theme:
            tasks_by_theme[theme] = []
        tasks_by_theme[theme].append(t)
        
    for theme, t_list in tasks_by_theme.items():
        q_path = os.path.join(QUEUES_DIR, f"Queue_{theme}.tsv")
        with open(q_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
            writer.writeheader()
            writer.writerows(t_list)
        print(f"Created {q_path} ({len(t_list)} tasks)")

if __name__ == "__main__":
    main()
