import os
import sys
import datetime
import argparse
import uuid

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "Agent_Communication_Log.md")
ARCHIVE_FILE = os.path.join(BASE_DIR, "Agent_Communication_Log_Archive.md")

# Config
MAX_ENTRIES = 20  # Keep the log short for context window efficiency

def ensure_log_exists():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', encoding='utf-8') as f:
            f.write("# Agent Communication Log\n\n")
            f.write("## Purpose\nThis file is a rolling log of agent activities. Old entries are archived.\n\n")
            f.write("| ID | Timestamp | Agent | Status | Message | Next Steps |\n")
            f.write("| :--- | :--- | :--- | :--- | :--- | :--- |\n")

def migrate_log_format():
    """Migrates existing log to include ID column if missing."""
    if not os.path.exists(LOG_FILE):
        return

    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # Check if migration is needed
    needs_migration = False
    for line in lines:
        if "| Timestamp | Agent |" in line:
            needs_migration = True
            break
    
    if not needs_migration:
        return

    new_lines = []
    for line in lines:
        if "| Timestamp | Agent |" in line:
            new_lines.append("| ID | Timestamp | Agent | Status | Message | Next Steps |\n")
        elif "| :--- | :--- |" in line:
            new_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |\n")
        elif line.strip().startswith("|") and line.count("|") == 6: # Old format has 6 pipes for 5 columns (start/end included)
            # Generate ID for existing entry
            entry_id = str(uuid.uuid4())[:8]
            # Insert ID at the beginning
            parts = line.split("|")
            # parts[0] is empty string before first pipe
            # parts[1] is Timestamp
            new_line = f"| {entry_id} |" + "|".join(parts[1:])
            new_lines.append(new_line)
        else:
            new_lines.append(line)
            
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    print("Log migrated to include IDs.")

def read_log(lines_to_read=10):
    ensure_log_exists()
    migrate_log_format() # Ensure format is correct before reading
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Find table start
    table_start = 0
    for i, line in enumerate(lines):
        if "| :--- |" in line:
            table_start = i + 1
            break
    
    header = lines[:table_start]
    entries = lines[table_start:]
    
    # Return header + last N entries
    recent_entries = entries[-lines_to_read:] if len(entries) > lines_to_read else entries
    
    print("".join(header))
    print("... (older entries archived) ...\n")
    print("".join(recent_entries))

def write_log(agent, status, message, next_steps):
    ensure_log_exists()
    migrate_log_format() # Ensure format is correct before writing
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    entry_id = str(uuid.uuid4())[:8]
    
    # Sanitize inputs to prevent breaking markdown table
    message = message.replace("|", "-").replace("\n", " ")
    next_steps = next_steps.replace("|", "-").replace("\n", " ")
    
    entry = f"| {entry_id} | {timestamp} | {agent} | {status} | {message} | {next_steps} |\n"
    
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(entry)
    
    rotate_log()
    print(f"Entry added for {agent} (ID: {entry_id}).")

def rotate_log():
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    table_start = 0
    for i, line in enumerate(lines):
        if "| :--- |" in line:
            table_start = i + 1
            break
            
    if table_start == 0: return 
    
    header = lines[:table_start]
    entries = lines[table_start:]
    
    if len(entries) > MAX_ENTRIES:
        to_archive = entries[:-MAX_ENTRIES]
        keep = entries[-MAX_ENTRIES:]
        
        # Append to archive
        with open(ARCHIVE_FILE, 'a', encoding='utf-8') as f:
            # Add header to archive if it's new
            if os.path.getsize(ARCHIVE_FILE) == 0:
                 f.write("# Agent Communication Log Archive\n\n| ID | Timestamp | Agent | Status | Message | Next Steps |\n| :--- | :--- | :--- | :--- | :--- | :--- |\n")
            for line in to_archive:
                f.write(line)
                
        # Rewrite main log
        with open(LOG_FILE, 'w', encoding='utf-8') as f:
            f.writelines(header + keep)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage Agent Communication Log")
    subparsers = parser.add_subparsers(dest="command")
    
    # Read command
    read_parser = subparsers.add_parser("read", help="Read the latest log entries")
    
    # Write command
    write_parser = subparsers.add_parser("write", help="Add a new log entry")
    write_parser.add_argument("--agent", required=True, help="Agent Name")
    write_parser.add_argument("--status", required=True, choices=["GREEN", "YELLOW", "RED", "BLUE"], help="Status Code")
    write_parser.add_argument("--message", required=True, help="Status Message")
    write_parser.add_argument("--next", required=True, help="Next Steps")
    
    args = parser.parse_args()
    
    if args.command == "read":
        read_log()
    elif args.command == "write":
        write_log(args.agent, args.status, args.message, args.next)
    else:
        parser.print_help()
