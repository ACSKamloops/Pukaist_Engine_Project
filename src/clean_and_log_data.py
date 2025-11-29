import re
import os

def clean_and_log_data():
    # Paths
    backup_path = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Refined_Evidence\Refined_Land_Reduction_Trespass.md.bak3"
    current_file_path = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Refined_Evidence\Refined_Land_Reduction_Trespass.md"
    log_path = r"c:\Users\Astra\Documents\Pukaist\Reference Material\99_Working_Files\Master_Data_Cleaning_Log.md"
    
    # ---------------------------------------------------------
    # PHASE 1 & 2: Unified Processing from Backup
    # ---------------------------------------------------------
    print("Processing from Backup (Reconstructing all phases)...")
    
    if not os.path.exists(backup_path):
        print(f"Error: Backup file not found at {backup_path}")
        return

    with open(backup_path, 'r', encoding='utf-8') as f:
        content_bak = f.read().replace('\r\n', '\n')
    
    blocks = re.split(r'\n(?=> \*\*Batch ID:\*\*)', content_bak)
    
    # Logic from restore_cooks_ferry_data.py
    exclusion_keywords = [
        "Pine Creek", "Manitoba", "Saskatchewan", "Alberta", "Birtle", 
        "Waterhen", "Pincher Creek", "Rat Portage", "Lake Winnipeg", 
        "Assiniboine", "Muskoka", "Caughnawaga", "Six Nations", "Brantford",
        "Nova Scotia", "Lunenburg", "Bridgewater", "Halifax", "Micmac",
        "Blood Agency", "Peigan", "Blackfoot", "Sarcee", "Stoney",
        "Edmonton", "Calgary", "Regina", "Winnipeg", "Battleford",
        "Qu'Appelle", "Carlton", "Duck Lake", "Saddle Lake", "Onion Lake",
        "Hobbema", "Touchwood", "Crooked Lake", "File Hills", "Muscowpetung",
        "Pelly", "Keeseekoowenin", "Waywayseecappo", "Valley River",
        "Gambler's", "Rolling River", "Riding Mountain", "Cote", "Key",
        "Keeseekoose", "Fishing Lake", "Nut Lake", "Kinistino", "Pas",
        "Chemawawin", "Moose Lake", "Cumberland", "Shoal Lake", "Red Earth",
        "Grand Rapids", "Pelican Narrows", "Cross Lake", "Norway House",
        "Poplar River", "Berens River", "Jackhead", "Fisher River",
        "Bloodvein", "Loon Straits", "Hollow-water", "Black River",
        "Little Grand Rapids", "Pekangekum", "Brokenhead", "Fort Alexander",
        "St. Peter's", "Rosseau River", "Long Plain", "Swan Lake",
        "Sandy Bay", "Lake Manitoba", "Ebb and Flow", "Fairford",
        "Little Saskatchewan", "Lake St. Martin", "Crane River",
        "Waterhen River", "Shoal River", "Thunderchild", "Moosomin",
        "Sweet Grass", "Poundmaker", "Little Pine", "Red Pheasant",
        "Stony Plain", "Alexander", "Michel", "Enoch", "Paul",
        "White Whale Lake", "Lake Ste. Anne", "Morley", "Belly River",
        "Lesser Slave Lake", "Peace River", "Athabaska", "Grouard",
        "Sturgeon Lake", "Wabiskaw", "Whitefish Lake", "Fort Vermilion",
        "Bird Tail Creek", "Assiniboine Sioux", "Caradoc", "Bear Creek",
        "Sucker Creek", "Stoney Point", "Thessalon", "Timiskaming",
        "Williams Lake Agency", "Soda Creek", "Canoe Creek", "Dog Creek",
        "Alkali Lake", "Clinton", "Fountain", "Pavilion", "Lillooet",
        "Bridge River", "Anderson Lake", "O'Kanagan", "Stuart's Lake",
        "Babine", "Skeena", "Massett", "Clayoquot", "Ucluelet", "Nootka",
        "Cowichan", "Kootenay", "Nass", "Treaty No."
    ]
    
    inclusion_keywords = [
        "Cook's Ferry", "Pukaist", "Spatsum", "Nepa", "Lytton", 
        "Kamloops", "Thompson River", "Nicola", "O'Reilly", "Sproat", 
        "Tetlanetea", "Reserve No. 10", "Reserve No. 11", "Pemynoos",
        "Pokheitsk", "Nkatsam", "Whitmata", "Chief Tetlenitsa",
        "Deadman's Creek", "Bonaparte", "Ashcroft", "Oregon Jack Creek",
        "Coldwater"
    ]

    web_noise_indicators = [
        "Ontario Map", "Quebec Map (New)", "Toggle navigation", 
        "Quick Search", "Payment Centre", "Counters Page", 
        "Subscribe", "Tourist Regions", "Vancouver, Coast, & Mountains >",
        "New Brunswick Map", "Newfoundland Map", "Nova Scotia Map", "PEI Map"
    ]

    phase1_removed = []
    phase2_removed = []
    final_blocks = []

    for block in blocks:
        # --- PHASE 1 CHECK ---
        is_p1_remove = False
        p1_reason = ""
        
        if "## Document: D1720" in block or "## Document: D1721" in block or "## Document: D1725" in block:
            block_lower = block.lower()
            for kw in exclusion_keywords:
                if kw.lower() in block_lower:
                    is_p1_remove = True
                    p1_reason = kw
                    break
            
            if is_p1_remove:
                for kw in inclusion_keywords:
                    if kw.lower() in block_lower:
                        is_p1_remove = False
                        break
            
            if is_p1_remove:
                if "D1157_PRIM_Water_Rights_Report_CooksFerry.json" in block:
                    is_p1_remove = False
                elif "bootanie" in block_lower:
                    is_p1_remove = False
        
        if is_p1_remove:
            phase1_removed.append({"content": block, "reason": f"Keyword: {p1_reason}"})
            continue # Skip to next block

        # --- PHASE 2 CHECK ---
        is_p2_remove = False
        hit_count = 0
        matched_indicators = []
        
        for indicator in web_noise_indicators:
            if indicator in block:
                hit_count += 1
                matched_indicators.append(indicator)
        
        if hit_count >= 2:
            is_p2_remove = True
        
        if is_p2_remove:
            phase2_removed.append({"content": block, "reason": f"Web Noise Indicators: {', '.join(matched_indicators)}"})
            continue # Skip to next block

        # --- KEEP ---
        final_blocks.append(block)

    # ---------------------------------------------------------
    # WRITE LOG
    # ---------------------------------------------------------
    print(f"Writing Master Log to {log_path}...")
    
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write("# Master Data Cleaning Log\n\n")
        
        f.write("## Phase 1: Geographic & Agency Filtering (Completed)\n")
        f.write(f"**Action:** Removed blocks containing keywords for irrelevant provinces (MB, SK, AB, ON) or agencies.\n")
        f.write(f"**Count:** {len(phase1_removed)} blocks removed.\n\n")
        
        for i, item in enumerate(phase1_removed, 1):
            f.write(f"### P1-Item {i}\n")
            f.write(f"**Reason:** {item['reason']}\n")
            f.write("```markdown\n")
            f.write(item['content'].strip())
            f.write("\n```\n\n")
            
        f.write("---\n\n")
        
        f.write("## Phase 2: Web Noise Removal (Completed)\n")
        f.write(f"**Action:** Removed blocks containing website navigation menus and footer links.\n")
        f.write(f"**Count:** {len(phase2_removed)} blocks removed.\n\n")
        
        for i, item in enumerate(phase2_removed, 1):
            f.write(f"### P2-Item {i}\n")
            f.write(f"**Reason:** {item['reason']}\n")
            f.write("```markdown\n")
            f.write(item['content'].strip())
            f.write("\n```\n\n")

    # ---------------------------------------------------------
    # UPDATE FILE
    # ---------------------------------------------------------
    print(f"Updating {current_file_path}...")
    
    new_content = "\n".join(final_blocks)
    with open(current_file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print("Done.")
    print(f"Phase 1 Removed: {len(phase1_removed)}")
    print(f"Phase 2 Removed: {len(phase2_removed)}")
    print(f"Final Block Count: {len(final_blocks)}")

if __name__ == "__main__":
    clean_and_log_data()
