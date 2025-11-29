import os
import re

BRIEFS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Thematic_Briefs"
OUTPUT_REPORT = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Gap_Analysis_Report.md"

import os
import re

BRIEFS_DIR = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Thematic_Briefs"
OUTPUT_REPORT = r"c:\Users\Astra\Documents\Pukaist\Reference Material\01_Internal_Reports\Gap_Analysis_Report.md"
INDEX_PATH = r"c:\Users\Astra\Documents\Pukaist\Reference Material\00_Index\Master_Index_Expanded.tsv"

def load_index_years():
    """
    Loads all years from the Master Index.
    Returns: { year: [list of IDs] }
    """
    index_years = {}
    if not os.path.exists(INDEX_PATH):
        return index_years
        
    with open(INDEX_PATH, 'r', encoding='utf-8') as f:
        header = f.readline().strip().split('\t')
        # We assume Time_Date is col 8 (based on previous debug)
        
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) > 8:
                d_id = parts[0]
                date_str = parts[8]
                # Extract years
                matches = re.findall(r'\b(?:18|19|20)\d{2}\b', date_str)
                for y in matches:
                    year = int(y)
                    if year not in index_years:
                        index_years[year] = []
                    index_years[year].append(d_id)
    return index_years

def analyze_gaps():
    print("Starting Gap Analysis...")
    
    index_data = load_index_years()
    print(f"Loaded {len(index_data)} years from Index.")
    if 1890 in index_data:
        print(f"1890 found in Index: {index_data[1890]}")
    else:
        print("1890 NOT found in Index.")
    
    if not os.path.exists(BRIEFS_DIR):
        print("Error: Briefs directory not found.")
        return

    report_content = "# Forensic Gap Analysis Report\n"
    report_content += f"**Generated:** {os.popen('date /t').read().strip()}\n\n"
    report_content += "## Executive Summary\n"
    report_content += "This analysis identifies chronological gaps in the evidentiary record. "
    report_content += "It compares the *Processed Evidence* (Thematic Briefs) against the *Master Index* to detect processing failures.\n\n"

    files = [f for f in os.listdir(BRIEFS_DIR) if f.endswith(".md") and f != "Master_Evidence_Compilation.md"]
    
    for filename in files:
        filepath = os.path.join(BRIEFS_DIR, filename)
        theme_name = filename.replace(".md", "").replace("_", " ")
        
        print(f"Analyzing {filename}...")
        
        years = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                # Extract Date: **Date:** 1916 | ...
                match = re.search(r'\*\*Date:\*\*\s*(\d{4})', line)
                if match:
                    years.append(int(match.group(1)))
        
        years = sorted(list(set(years)))
        if "Land_Reduction_Trespass" in filename:
            print(f"Years found in {filename}: {years}")
        
        report_content += f"## Theme: {theme_name}\n"
        
        if not years:
            report_content += "*No dated evidence found.*\n\n"
            continue

        min_year = years[0]
        max_year = years[-1]
        
        report_content += f"**Range:** {min_year} - {max_year}\n"
        
        # Identify Gaps
        gaps = []
        current_gap_start = None
        
        for y in range(min_year, max_year + 1):
            if y not in years:
                if current_gap_start is None:
                    current_gap_start = y
            else:
                if current_gap_start is not None:
                    gap_length = y - current_gap_start
                    if gap_length >= 3: # Only report gaps of 3+ years
                        gaps.append((current_gap_start, y - 1))
                    current_gap_start = None
        
        if gaps:
            report_content += "**Identified Gaps (3+ years):**\n"
            for start, end in gaps:
                # Check Index for these years
                missing_in_brief_but_in_index = []
                for gap_y in range(start, end + 1):
                    if gap_y in index_data:
                        missing_in_brief_but_in_index.extend(index_data[gap_y])
                
                missing_ids = sorted(list(set(missing_in_brief_but_in_index)))
                
                report_content += f"- **{start} - {end}** ({end - start + 1} years)\n"
                if missing_ids:
                    report_content += f"  - ⚠️ **POTENTIAL DATA LOSS:** The Master Index contains {len(missing_ids)} documents for this period that are missing from this Brief.\n"
                    report_content += f"  - **Missing IDs:** {', '.join(missing_ids[:10])}...\n"
                else:
                    report_content += "  - *Confirmed Gap: No documents in Master Index.*\n"
        else:
            report_content += "**No significant gaps found.**\n"
            
        report_content += "\n---\n\n"

    with open(OUTPUT_REPORT, 'w', encoding='utf-8') as f:
        f.write(report_content)
        
    print(f"Analysis complete. Report saved to: {OUTPUT_REPORT}")

if __name__ == "__main__":
    analyze_gaps()
