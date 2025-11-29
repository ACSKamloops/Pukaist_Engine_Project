import os
import shutil
import glob

BASE_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files"
ARCHIVE_DIR = os.path.join(BASE_DIR, "Archive", "Cleanup_Nov28")

if not os.path.exists(ARCHIVE_DIR):
    os.makedirs(ARCHIVE_DIR)

# Patterns to archive
patterns = [
    "analyze_batch_*.py",
    "temp_*",
    "check_*.py",
    "generate_*.py",
    "read_*.py",
    "submit_*.json",
    "submit_*.py",
    "test_*",
    "D*_Analysis_*.json",
    "Land_Reduction_Trespass_*.json",
    "Water_Rights_Fishing_*.json",
    "Governance_Sovereignty_*.json",
    "analysis_D*.txt",
    "*.bak",
    "debug_*.py",
    "cleanup_*.py", # Be careful with this one, but most look like one-offs
    "audit_*.py", # Keep audit_evidence_quality.py!
    "rechunk_*.py",
    "restore_*.py",
    "move_*.py"
]

# Whitelist of files to KEEP in root (Overrides patterns)
whitelist = [
    "refinement_workflow.py",
    "system_consolidator.py",
    "smart_queue_builder.py",
    "audit_evidence_quality.py", # KEEP THIS
    "manage_communication_log.py",
    "purge_noisy_files.py",
    "agent_workflow_template.py",
    "thematic_consolidator.py"
]

count = 0

for pattern in patterns:
    files = glob.glob(os.path.join(BASE_DIR, pattern))
    for f in files:
        filename = os.path.basename(f)
        if filename in whitelist:
            print(f"Skipping whitelisted file: {filename}")
            continue
            
        dest = os.path.join(ARCHIVE_DIR, filename)
        try:
            shutil.move(f, dest)
            print(f"Moved: {filename}")
            count += 1
        except Exception as e:
            print(f"Error moving {filename}: {e}")

print(f"Cleanup complete. Moved {count} files to {ARCHIVE_DIR}")