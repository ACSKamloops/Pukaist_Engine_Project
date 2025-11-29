import os
import re

# Configuration
SOURCE_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\07_Incoming_To_Process_OCR\Batch_Output"
OUTPUT_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Reviews"

# Expanded Keyword List for Deep Reading
KEYWORDS = [
    "Pukaist", "Pokheitsk", "Spatsum", "Cook's Ferry", "Cooks Ferry", "Lytton",
    "Sproat", "O'Reilly", "Ditchburn", "McKenna", "McBride", "Vowell",
    "Reserve", "Land", "Title", "Government", "Provincial", "Dominion",
    "Difficulty", "Obstruct", "Deny", "Refuse", "Amalgamation", "Pre-emption",
    "Survey", "Allotment", "Acre", "Boundary", "Right", "Fishing", "Graveyard"
]

def deep_read(file_id):
    # Find the file
    target_file = None
    for f in os.listdir(SOURCE_DIR):
        if f.startswith(file_id):
            target_file = os.path.join(SOURCE_DIR, f)
            break
    
    if not target_file:
        print(f"File {file_id} not found in Batch Output.")
        return

    print(f"Deep Reading: {target_file}")
    
    with open(target_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split into paragraphs (double newline usually separates paragraphs in OCR)
    paragraphs = content.split('\n\n')
    
    relevant_quotes = []
    
    for i, para in enumerate(paragraphs):
        clean_para = para.strip().replace('\n', ' ')
        if not clean_para:
            continue
            
        # Check for keywords
        hits = [k for k in KEYWORDS if k.lower() in clean_para.lower()]
        
        if hits:
            relevant_quotes.append({
                'index': i,
                'hits': hits,
                'text': clean_para
            })

    # Generate Review Note
    output_filename = f"Review_{file_id}.md"
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"# Deep Forensic Review: {file_id}\n")
        f.write(f"**Source File:** {os.path.basename(target_file)}\n")
        f.write(f"**Date:** {os.popen('date /t').read().strip()}\n")
        f.write(f"**Total Paragraphs Scanned:** {len(paragraphs)}\n")
        f.write(f"**Relevant Paragraphs Found:** {len(relevant_quotes)}\n\n")
        f.write("## Verbatim Evidence Log\n\n")
        
        for q in relevant_quotes:
            f.write(f"### Hit {q['index']} (Keywords: {', '.join(q['hits'])})\n")
            f.write(f"> {q['text']}\n\n")
            f.write("---\n")

    print(f"Review saved to {output_path}")

if __name__ == "__main__":
    # Process the requested files
    # Batch 3: High Priority Primary Records (LAC Correspondence)
    deep_read("D632")
    deep_read("D675")
    deep_read("D684")
    deep_read("D630")
