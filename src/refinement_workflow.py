import argparse
import csv
import os
import sys
import json
import datetime
import re

# Force UTF-8 output for Windows terminals/redirection
sys.stdout.reconfigure(encoding='utf-8')

QUEUE_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Refinement_Queue_Batched.tsv"
QUEUES_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Queues"
REFINED_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Refined_Evidence"
TASK_CONTENT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Evidence_Staging\Task_Content"
FLAGGED_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Flagged_Tasks.tsv"
MASTER_QUEUE_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Refinement_Queue_Smart.tsv"

def update_master_status(task_ids, new_status):
    """
    Synchronizes status changes from shards back to the Master Queue.
    """
    if not os.path.exists(MASTER_QUEUE_FILE):
        # If master queue doesn't exist (e.g. legacy mode), skip sync
        return

    tasks = []
    updated_count = 0
    
    try:
        # Read Master Queue
        with open(MASTER_QUEUE_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            fieldnames = reader.fieldnames
            tasks = list(reader)
        
        # Update Status
        task_id_set = set(task_ids) if isinstance(task_ids, (list, set)) else {task_ids}
        
        for task in tasks:
            if task['TaskID'] in task_id_set:
                # Only update if status is actually changing
                if task['Status'] != new_status:
                    task['Status'] = new_status
                    updated_count += 1
        
        if updated_count > 0:
            with open(MASTER_QUEUE_FILE, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
                writer.writeheader()
                writer.writerows(tasks)
            print(f"Synced {updated_count} tasks to Master Queue ({new_status}).")
            
    except Exception as e:
        print(f"Warning: Failed to sync to Master Queue: {e}")

def get_batch(target_theme=None):
    """
    Retrieves a batch of Pending tasks from the queue up to the character limit.
    """
    BATCH_CHAR_LIMIT = 40000

    if target_theme:
        queue_file = os.path.join(QUEUES_DIR, f"Queue_{target_theme}.tsv")
        if not os.path.exists(queue_file):
            print(f"Queue file for theme '{target_theme}' not found.")
            return
    else:
        # Fallback: find any queue with pending tasks
        queue_files = [f for f in os.listdir(QUEUES_DIR) if f.endswith('.tsv')]
        if not queue_files:
            print("No thematic queues found.")
            return
        
        queue_file = None
        for qf in queue_files:
            temp_path = os.path.join(QUEUES_DIR, qf)
            with open(temp_path, 'r', encoding='utf-8') as f:
                if 'Pending' in f.read():
                    queue_file = temp_path
                    break
        
        if not queue_file:
            print("NO_TASKS_PENDING in any queue.")
            return

    print(f"Using Queue: {os.path.basename(queue_file)}")
    
    tasks = []
    batch_tasks = []
    current_batch_size = 0
    tasks_modified = False
    
    # Read Queue
    with open(queue_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        fieldnames = reader.fieldnames
        tasks = list(reader)
        
    # Select Batch
    for task in tasks:
        if task['Status'] == 'Pending':
            task_len = int(task['Length'])
            
            # If batch is empty, take it regardless of size (handle massive files)
            if not batch_tasks:
                batch_tasks.append(task)
                current_batch_size += task_len
                task['Status'] = 'InProgress' # Lock it
                tasks_modified = True
                
                # If this single task exceeds limit, stop here
                if current_batch_size >= BATCH_CHAR_LIMIT:
                    break
            else:
                # Check if adding next task exceeds limit
                if current_batch_size + task_len <= BATCH_CHAR_LIMIT:
                    batch_tasks.append(task)
                    current_batch_size += task_len
                    task['Status'] = 'InProgress' # Lock it
                    tasks_modified = True
                else:
                    # Limit reached
                    break
    
    if not batch_tasks:
        print("NO_TASKS_PENDING")
        return

    print(f"BATCH SELECTED: {len(batch_tasks)} tasks ({current_batch_size} chars)")

    # Write updated queue (Locking)
    if tasks_modified:
         with open(queue_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
            writer.writeheader()
            writer.writerows(tasks)

    # Ensure content dir exists
    if not os.path.exists(TASK_CONTENT_DIR):
        os.makedirs(TASK_CONTENT_DIR)

    # Prepare Batch Output
    batch_id = f"{target_theme or 'Batch'}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    STRICT_RULES = {
        "role": "Clerk/Archivist (NOT Analyst)",
        "neutrality": "STRICT NEUTRALITY REQUIRED. No opinions, no conclusions, no 'suggests/implies'.",
        "verbatim_only": "Extract exact text only. Do not summarize unless explicitly asked for a 'factual description'.",
        "context_refresh": "You must re-read your specific Agent Instructions file after every 5 tasks.",
        "format": "Output must be valid JSON. Do not include markdown formatting outside the JSON structure.",
        "no_hallucination": "Do not invent connections. If the text does not explicitly state it, do not write it.",
        "provenance_check": "Verify the document actually relates to Pukaist/Nlaka'pamux before extracting evidence.",
        "temporal_integrity": "Date field MUST be a 4-digit Year (YYYY) or 'Undated'. 'Unknown' is FORBIDDEN.",
        "zero_tolerance": "Any deviation from the 'Clerk' standard will result in task rejection.",
        "required_output_schema": {
            "batch_id": "Must match input batch_id",
            "results": [
                {
                    "task_id": "Must match input task_id",
                    "doc_id": "Required",
                    "title": "Required",
                    "date": "Required (YYYY) or 'Undated'",
                    "provenance": "Required",
                    "relevance": "High/Medium/Low",
                    "summary": "Required",
                    "key_evidence": [{"quote": "...", "page": "..."}]
                }
            ]
        }
    }

    output_data = {
        "batch_id": batch_id,
        "theme": target_theme,
        "system_instructions": STRICT_RULES,
        "tasks": []
    }

    # Read Content
    try:
        for task in batch_tasks:
            task_content = ""
            batch_config = task.get('BatchConfig', '')
            
            if batch_config:
                # Handle Pre-Batched Task (Legacy or specific grouping)
                sub_tasks = json.loads(batch_config)
                for i, sub in enumerate(sub_tasks, 1):
                    with open(sub['SourcePath'], 'rb') as f:
                        f.seek(int(sub['Offset']))
                        content_bytes = f.read(int(sub['Length']))
                        sub_content = content_bytes.decode('utf-8', errors='ignore')
                    
                    task_content += f"--- SUB-TASK {i}/{len(sub_tasks)}: {sub['TaskID']} (Doc: {sub['DocumentID']}) ---\n"
                    task_content += sub_content + "\n\n"
            else:
                # Handle Single Task
                source_path = task['SourcePath']
                offset = int(task['Offset'])
                length = int(task['Length'])
                
                # 1. Read the main content
                with open(source_path, 'rb') as f:
                    f.seek(offset)
                    content_bytes = f.read(length)
                    task_content = content_bytes.decode('utf-8', errors='ignore')

                # 2. HEADER RECOVERY PROTOCOL
                # Scan backwards to find the nearest page number or header
                try:
                    search_window = 4000 # Look back 4000 bytes
                    start_read = max(0, offset - search_window)
                    read_len = offset - start_read
                    
                    if read_len > 0:
                        with open(source_path, 'rb') as f:
                            f.seek(start_read)
                            pre_chunk = f.read(read_len)
                            pre_text = pre_chunk.decode('utf-8', errors='ignore')
                            
                        # Look for "--- Page X ---" or standard headers
                        # We want the LAST occurrence in the pre-text
                        header_matches = list(re.finditer(r"(--- Page \d+ ---|Page \d+\s*$|^\f\d+)", pre_text, re.MULTILINE))
                        
                        if header_matches:
                            last_header = header_matches[-1].group(0).strip()
                            # Prepend to content with a marker
                            task_content = f"[METADATA: Found nearby header: {last_header}]\n\n" + task_content
                except Exception as e:
                    print(f"Warning: Header recovery failed for {task['TaskID']}: {e}")

            output_data['tasks'].append({
                "task_id": task['TaskID'],
                "doc_id": task['DocumentID'],
                "title": f"Document {task['DocumentID']}", # Placeholder
                "filename": os.path.basename(task['SourcePath']),
                "content": task_content
            })

        # Write to unique JSON file
        output_filename = f"{batch_id}_Input.json"
        output_path = os.path.join(TASK_CONTENT_DIR, output_filename)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)
            
        # Output Metadata for Agent
        print(f"BATCH_ID: {batch_id}")
        print(f"TASK_COUNT: {len(batch_tasks)}")
        print(f"CONTENT_FILE: {output_path}")
        
    except Exception as e:
        print(f"Error reading batch: {e}")

def format_json_to_markdown(json_input):
    """
    Parses JSON input (file path or dict/string) and converts it to a Markdown block.
    """
    try:
        data = None
        if isinstance(json_input, str):
            if os.path.exists(json_input):
                with open(json_input, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                try:
                    data = json.loads(json_input)
                except json.JSONDecodeError:
                    return json_input # Return as-is if not JSON
        elif isinstance(json_input, dict):
            data = json_input
            
        if not data:
            return "Error: Empty data"

        # Check if it's a batch result
        batch_id = data.get('batch_id', 'Unknown Batch')
        results = data.get('results', [data]) # Treat single object as list of 1
        
        md_output = ""
        
        for result in results:
            doc_id = result.get('doc_id', result.get('document_id', 'Unknown ID'))
            task_id = result.get('task_id', 'Unknown Task')
            title = result.get('title', 'Unknown Title')
            date = result.get('date', 'Unknown Date')
            provenance = result.get('provenance', 'Unknown Provenance')
            relevance = result.get('relevance', 'Unspecified')
            
            # Skip Low relevance items in final report to reduce noise
            if relevance.lower() == 'low':
                continue

            summary = result.get('summary', 'No Summary')
            
            # Header
            md_output += f"## Document: {doc_id} ({date})\n"
            md_output += f"**Source:** `{title}` | **Provenance:** {provenance}\n\n"
            md_output += f"**Summary:** {summary}\n\n"
            
            # Evidence Table
            md_output += "| Page | Verbatim Extract | Context |\n"
            md_output += "| :--- | :--- | :--- |\n"
            
            evidence_list = result.get('key_evidence', result.get('quotes', []))
            
            for item in evidence_list:
                if isinstance(item, str):
                    quote = item.replace('\n', ' ').strip()
                    page = "?"
                    item_significance = ""
                else:
                    quote = item.get('quote', item.get('text', '')).replace('\n', ' ').strip()
                    page = item.get('page', '?')
                    item_significance = item.get('significance', '').replace('\n', ' ').strip()
                
                # Escape pipes in content to prevent breaking table
                quote = quote.replace('|', '\\|')
                item_significance = item_significance.replace('|', '\\|')
                
                md_output += f"| {page} | {quote} | {item_significance} |\n"

            md_output += "\n"
            
            # Footer (Metadata)
            md_output += f"> **Batch ID:** `{batch_id}` | **Task ID:** `{task_id}`\n"
            md_output += "---\n\n"
            
        return md_output
    except Exception as e:
        return f"Error parsing JSON: {e}"

def flag_task(task_id, reason, target_theme=None):
    """
    Flags a task as problematic and moves it to a separate investigation queue.
    """
    # Determine Queue File
    queue_file = None
    if target_theme:
        queue_file = os.path.join(QUEUES_DIR, f"Queue_{target_theme}.tsv")
    else:
        # Try to find the task in any queue
        for qf in os.listdir(QUEUES_DIR):
            if qf.endswith('.tsv'):
                temp_path = os.path.join(QUEUES_DIR, qf)
                with open(temp_path, 'r', encoding='utf-8') as f:
                    if task_id in f.read():
                        queue_file = temp_path
                        break
    
    if not queue_file or not os.path.exists(queue_file):
        print(f"Could not find queue file for task {task_id}")
        return

    tasks = []
    updated = False
    target_task = None
    
    # Read Queue
    with open(queue_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        fieldnames = reader.fieldnames
        tasks = list(reader)
        
    # Update Status
    for task in tasks:
        if task['TaskID'] == task_id:
            task['Status'] = 'Flagged'
            target_task = task
            updated = True
            break
            
    if not updated:
        print(f"Task {task_id} not found in {queue_file}.")
        return

    # Write to Flagged File
    file_exists = os.path.exists(FLAGGED_FILE)
    with open(FLAGGED_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter='\t')
        if not file_exists:
            writer.writerow(['TaskID', 'DocumentID', 'Theme', 'Reason', 'Timestamp', 'OriginalSource'])
        
        writer.writerow([
            task_id,
            target_task.get('DocumentID', 'Unknown'),
            target_task.get('Theme', 'Unknown'),
            reason,
            datetime.datetime.now().isoformat(),
            target_task.get('SourcePath', 'Unknown')
        ])

    # Write Queue Back
    with open(queue_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
        writer.writeheader()
        writer.writerows(tasks)

    # SYNC TO MASTER
    update_master_status(task_id, 'Flagged')

    # AUTO-MOVE PROTOCOL: If reason indicates OCR failure, move source file to Vision Pipeline
    if "OCR" in reason.upper() or "NOISY" in reason.upper() or "VISION" in reason.upper():
        source_path = target_task.get('SourcePath')
        if source_path and os.path.exists(source_path):
            import shutil
            vision_dir = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
            if not os.path.exists(vision_dir):
                os.makedirs(vision_dir)
            
            filename = os.path.basename(source_path)
            dest_path = os.path.join(vision_dir, filename)
            
            try:
                # Check if destination exists to avoid overwrite error (or handle it)
                if os.path.exists(dest_path):
                    base, ext = os.path.splitext(filename)
                    dest_path = os.path.join(vision_dir, f"{base}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}{ext}")

                shutil.move(source_path, dest_path)
                print(f"*** AUTOMATED ACTION: Moved source file to Vision Pipeline ***")
                print(f"Source: {source_path}")
                print(f"Destination: {dest_path}")
            except Exception as e:
                print(f"Error moving file to vision pipeline: {e}")
        
    remaining = sum(1 for t in tasks if t['Status'] == 'Pending')
    print(f"Task {task_id} flagged for investigation: {reason}")
    print(f"TASKS REMAINING IN QUEUE: {remaining}")
    return True

def validate_submission(markdown_content):
    """
    Enforces strict 'Clerk' standards and metadata integrity.
    Returns (bool, list_of_errors).
    """
    errors = []
    
    # 1. Metadata Integrity
    if "Unknown ID" in markdown_content:
        errors.append("CRITICAL: 'Unknown ID' detected. You must extract the Document ID.")
    if "No Summary" in markdown_content:
        errors.append("CRITICAL: 'No Summary' detected. You must provide a summary.")
    if "Unknown Provenance" in markdown_content:
        errors.append("CRITICAL: 'Unknown Provenance' detected. You must identify the source.")

    # 2. Temporal Integrity (Strict Regex)
    # Matches "## Document: D... (YYYY)" or "## Document: D... (Undated)"
    # Also checks for "Unknown Date" explicitly
    if "Unknown Date" in markdown_content:
        errors.append("CRITICAL: 'Unknown Date' is FORBIDDEN. Use a 4-digit Year (YYYY) or 'Undated'.")
    
    # Check for valid year format in headers
    header_pattern = re.compile(r"## Document: .* \((.*?)\)")
    for match in header_pattern.finditer(markdown_content):
        date_str = match.group(1)
        if date_str != "Undated" and not re.search(r"(18|19|20)\d{2}", date_str) and "Modern" not in date_str:
             errors.append(f"WARNING: Invalid Date Format '{date_str}'. Must contain YYYY or be 'Undated'/'Modern'.")

    # 3. Clerk Standard (Forbidden Words)
    forbidden_words = [
        "suggests", "implies", "likely", "possibly", "appears to be", 
        "seems to", "opinion", "speculates", "presumably"
    ]
    
    lower_content = markdown_content.lower()
    for word in forbidden_words:
        # Check for word boundaries to avoid false positives
        if re.search(r"\b" + re.escape(word) + r"\b", lower_content):
            errors.append(f"VIOLATION: Forbidden opinion word '{word}' detected. Use factual language only.")

    # 4. Content Quality
    if len(markdown_content) < 100:
        errors.append("VIOLATION: Submission is too short (< 100 chars).")

    return len(errors) == 0, errors

def submit_task(task_id, refined_content, source_file=None, target_theme=None):
    """
    Saves the refined content and updates the queue.
    Supports batch submissions if refined_content is a JSON string/dict with multiple results.
    """
    # Parse content to identify tasks to update
    task_ids_to_complete = set()
    
    # If task_id is provided (legacy single mode), add it
    if task_id and task_id != "BATCH" and task_id != "None":
        task_ids_to_complete.add(task_id)
        
    try:
        if isinstance(refined_content, str) and refined_content.strip().startswith('{'):
            data = json.loads(refined_content)
            if 'results' in data:
                for r in data['results']:
                    if 'task_id' in r:
                        task_ids_to_complete.add(r['task_id'])
            elif 'task_id' in data:
                task_ids_to_complete.add(data['task_id'])
    except:
        pass # Fallback to just using the passed task_id
        
    if not task_ids_to_complete:
        print("No Task IDs found to update.")
        return

    # Determine Queue File
    queue_file = None
    if target_theme:
        queue_file = os.path.join(QUEUES_DIR, f"Queue_{target_theme}.tsv")
    else:
        # Try to find the queue based on the first task_id
        first_task_id = next(iter(task_ids_to_complete))
        for qf in os.listdir(QUEUES_DIR):
            if qf.endswith('.tsv'):
                temp_path = os.path.join(QUEUES_DIR, qf)
                with open(temp_path, 'r', encoding='utf-8') as f:
                    if first_task_id in f.read():
                        queue_file = temp_path
                        break
    
    if not queue_file or not os.path.exists(queue_file):
        print(f"Could not find queue file for task(s).")
        return

    tasks = []
    updated_count = 0
    target_theme_val = target_theme
    
    # Read Queue
    with open(queue_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        fieldnames = reader.fieldnames
        tasks = list(reader)
        
    # Update Status
    for task in tasks:
        if task['TaskID'] in task_ids_to_complete:
            task['Status'] = 'Complete'
            if not target_theme_val:
                target_theme_val = task['Theme']
            updated_count += 1
            
    if updated_count == 0:
        print(f"No matching tasks found in {queue_file}.")
        return

    # Save Refined Content
    if not os.path.exists(REFINED_DIR):
        os.makedirs(REFINED_DIR)
        
    output_file = os.path.join(REFINED_DIR, f"Refined_{target_theme_val}.md")
    
    # Generate Markdown
    final_markdown = ""
    if isinstance(refined_content, str) and refined_content.strip().startswith('{'):
         final_markdown = format_json_to_markdown(refined_content)
    else:
         final_markdown = refined_content # Assume it's already markdown
    
    # --- VALIDATION GATE (HARDENED) ---
    is_valid, errors = validate_submission(final_markdown)
    
    if not is_valid:
        print("\n!!! SUBMISSION REJECTED !!!")
        print("The following violations were found:")
        for err in errors:
            print(f"  - {err}")
        print("\nPlease correct your analysis and resubmit.")
        return False
    # ----------------------------------

    # Write Queue Back
    with open(queue_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
        writer.writeheader()
        writer.writerows(tasks)
        
    # SYNC TO MASTER
    update_master_status(task_ids_to_complete, 'Complete')
        
    # Move Source File to Archive (Organization)
    if source_file and os.path.exists(source_file):
        try:
            archive_dir = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Evidence_Staging\JSON_Analyses"
            if not os.path.exists(archive_dir):
                os.makedirs(archive_dir)
                
            file_name = os.path.basename(source_file)
            dest_path = os.path.join(archive_dir, file_name)
            
            # If file is already in the destination, don't move/copy, just leave it
            if os.path.abspath(source_file) != os.path.abspath(dest_path):
                import shutil
                shutil.copy2(source_file, dest_path)
                os.replace(source_file, dest_path)
                print(f"Moved analysis file to: {dest_path}")
            else:
                print(f"Analysis file already in archive: {dest_path}")
                
        except Exception as e:
            print(f"Warning: Could not organize analysis file: {e}")
    
    # Append to Output File
    with open(output_file, 'a', encoding='utf-8') as f:
        f.write(final_markdown)

    remaining = sum(1 for t in tasks if t['Status'] == 'Pending')
    print(f"Batch completed. {updated_count} tasks updated.")
    print(f"Content appended to {output_file}")
    print(f"TASKS REMAINING IN QUEUE: {remaining}")
    return True

def reset_queue(target_theme=None):
    """
    Resets 'InProgress' tasks to 'Pending' for a specific queue or all queues.
    """
    if target_theme:
        queue_files = [os.path.join(QUEUES_DIR, f"Queue_{target_theme}.tsv")]
    else:
        queue_files = [os.path.join(QUEUES_DIR, f) for f in os.listdir(QUEUES_DIR) if f.endswith('.tsv')]
    
    for queue_file in queue_files:
        if not os.path.exists(queue_file):
            print(f"Queue file not found: {queue_file}")
            continue
            
        print(f"Resetting queue: {os.path.basename(queue_file)}")
        tasks = []
        reset_count = 0
        
        with open(queue_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            fieldnames = reader.fieldnames
            tasks = list(reader)
            
        for task in tasks:
            if task['Status'] == 'InProgress':
                task['Status'] = 'Pending'
                reset_count += 1
                
        if reset_count > 0:
            with open(queue_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter='\t')
                writer.writeheader()
                writer.writerows(tasks)
            print(f"  - Reset {reset_count} tasks to Pending.")
        else:
            print("  - No InProgress tasks found.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest='command')
    
    # Get Task
    get_parser = subparsers.add_parser('get-task')
    get_parser.add_argument('--theme', help="Specific theme queue to pull from (e.g., Land_Reduction_Trespass)")
    
    # Submit Task
    submit_parser = subparsers.add_parser('submit-task')
    submit_parser.add_argument('--id', help="Task ID (Optional if using json-file)")
    submit_parser.add_argument('--theme', help="Specific theme queue to update")
    group = submit_parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--content', help="Refined Markdown Content")
    group.add_argument('--content-file', help="Path to file containing Refined Markdown Content")
    group.add_argument('--json-file', help="Path to JSON analysis file")

    # Flag Task
    flag_parser = subparsers.add_parser('flag-task')
    flag_parser.add_argument('--id', required=True, help="Task ID")
    flag_parser.add_argument('--theme', help="Specific theme queue to update")
    flag_parser.add_argument('--reason', required=True, help="Reason for flagging (e.g., 'Noise', 'Corrupt', 'Wrong File')")
    
    # Reset Queue
    reset_parser = subparsers.add_parser('reset-queue')
    reset_parser.add_argument('--theme', help="Specific theme queue to reset (Optional, defaults to all)")

    args = parser.parse_args()
    
    if args.command == 'get-task':
        get_batch(args.theme)
    elif args.command == 'flag-task':
        flag_task(args.id, args.reason, args.theme)
    elif args.command == 'reset-queue':
        reset_queue(args.theme)
    elif args.command == 'submit-task':
        content = ""
        source_file = None
        
        if args.json_file:
            with open(args.json_file, 'r', encoding='utf-8') as f:
                content = f.read()
            source_file = args.json_file
        elif args.content_file:
            with open(args.content_file, 'r', encoding='utf-8') as f:
                content = f.read()
            source_file = args.content_file
        else:
            # Handle newlines in content argument if passed via command line
            content_arg = args.content.replace("\\n", "\n")
            content = content_arg
            
        submit_task(args.id, content, source_file, args.theme)
    else:
        parser.print_help()
