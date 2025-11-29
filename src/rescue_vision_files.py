import os
import shutil
import re
from bs4 import BeautifulSoup
import datetime

# Configuration
VISION_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Vision_Required"
PRIMARY_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\02_Primary_Records\Unsorted"
LOG_FILE = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Review_Log.tsv"
JUNK_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Junk"

if not os.path.exists(JUNK_DIR):
    os.makedirs(JUNK_DIR)

def update_log_status(file_id, status, notes=""):
    """Updates the status of a specific file in the log."""
    # This is a simplified version that reads the whole log. 
    # In a real concurrent system, we'd use locking, but for this rescue op it's fine.
    
    try:
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        updated_lines = []
        found = False
        
        for line in lines:
            parts = line.strip().split('\t')
            if len(parts) > 0 and parts[0] == file_id:
                # Update this line
                while len(parts) < 7:
                    parts.append("")
                parts[1] = status
                parts[2] = datetime.datetime.now().strftime("%Y-%m-%d")
                parts[3] = "Rescue_Agent"
                if notes:
                    parts[4] = f"{parts[4]} | {notes}"
                found = True
                updated_lines.append("\t".join(parts) + "\n")
            else:
                updated_lines.append(line)
                
        with open(LOG_FILE, 'w', encoding='utf-8') as f:
            f.writelines(updated_lines)
            
        return found
    except Exception as e:
        print(f"Error updating log for {file_id}: {e}")
        return False

def is_junk_html(text):
    """Detects common 404/Not Found patterns."""
    junk_markers = [
        "Record not found",
        "Page not found",
        "404 Not Found",
        "Error 404",
        "The page you are looking for might have been removed",
        "Nous ne pouvons trouver cette page Web",
        "Information archivée dans le Web",
        "Information Archived on the Web"
    ]
    
    for marker in junk_markers:
        if marker.lower() in text.lower():
            return True
    return False

def extract_text_from_html(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            soup = BeautifulSoup(f, 'html.parser')
            
        # Kill all script and style elements
        for script in soup(["script", "style"]):
            script.extract()    

        text = soup.get_text()
        
        # Break into lines and remove leading and trailing space on each
        lines = (line.strip() for line in text.splitlines())
        # Break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        # Drop blank lines
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        return text
    except Exception as e:
        print(f"Error parsing HTML {file_path}: {e}")
        return None

def rescue_files():
    print("Starting Rescue Operation...")
    rescued_count = 0
    junk_count = 0
    
    for filename in os.listdir(VISION_DIR):
        file_path = os.path.join(VISION_DIR, filename)
        
        # Extract ID
        match = re.match(r"(D\d+)_", filename)
        if not match:
            continue
            
        file_id = match.group(1)
        
        # Handle HTML Files
        if filename.lower().endswith('.html') or filename.lower().endswith('.htm'):
            text = extract_text_from_html(file_path)
            
            if not text:
                continue
                
            if is_junk_html(text):
                print(f"Identified JUNK: {filename}")
                shutil.move(file_path, os.path.join(JUNK_DIR, filename))
                update_log_status(file_id, "Superseded", "Identified as Junk/404 during rescue")
                junk_count += 1
            elif len(text) > 500: # If it has substantial text
                print(f"Rescuing HTML: {filename}")
                shutil.move(file_path, os.path.join(PRIMARY_DIR, filename))
                update_log_status(file_id, "Pending", "Rescued from Vision Queue (Valid HTML)")
                rescued_count += 1
            else:
                print(f"Leaving in Vision (Too short/ambiguous): {filename}")

        # Handle Text Files (that were marked noisy)
        elif filename.lower().endswith('.txt'):
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                # If it has a reasonable amount of text and isn't just symbols
                alphanum_ratio = sum(c.isalnum() for c in content) / len(content) if len(content) > 0 else 0
                
                if len(content) > 200 and alphanum_ratio > 0.5:
                    print(f"Rescuing Text: {filename}")
                    shutil.move(file_path, os.path.join(PRIMARY_DIR, filename))
                    update_log_status(file_id, "Pending", "Rescued from Vision Queue (Valid Text)")
                    rescued_count += 1
            except Exception as e:
                print(f"Error reading text file {filename}: {e}")

    print(f"Rescue Complete. Rescued: {rescued_count}, Junked: {junk_count}")

if __name__ == "__main__":
    rescue_files()
