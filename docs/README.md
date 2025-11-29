# Working Files Directory Map
*Strictly Enforced Structure - Do Not Clutter Root*

This directory is the engine room of the Pukaist Indexing Project. To prevent bloat, files must be placed in their designated subfolders.

## 📂 Root (`99_Working_Files/`)
**Content:** CORE INFRASTRUCTURE ONLY.
**Rule:** Only scripts that are part of the permanent, daily workflow belong here.
*   `refinement_workflow.py`: Main engine for distributing tasks to agents.
*   `system_consolidator.py`: Aggregates logs and updates the Master Dossier.
*   `smart_queue_builder.py`: Scans Primary Records to build work queues.
*   `audit_evidence_quality.py`: Quality control gate for OCR/Text.
*   `manage_communication_log.py`: Inter-agent messaging system.

## 📂 Utilities (`99_Working_Files/Utilities/`)
**Content:** Helper scripts, one-off tools, and maintenance scripts.
**Rule:** If you write a script to fix a specific bug or run a one-time analysis, SAVE IT HERE.
*   *Examples:* `fix_dates.py`, `debug_queue.py`, `one_time_migration.py`.

## 📂 Evidence Staging (`99_Working_Files/Evidence_Staging/`)
**Content:** Intermediate data files generated during processing.
**Rule:** Agents write their raw JSON/Text outputs here before consolidation.
*   `JSON_Analyses/`: Archived individual task submissions.
*   `Extracted_Text/`: Raw text dumps from PDFs.

## 📂 Queues (`99_Working_Files/Queues/`)
**Content:** Active work queues for agents.
**Rule:** Machine-generated TSV files only. Do not manually edit unless fixing corruption.
*   `Queue_Land_Reduction_Trespass.tsv`, etc.

## 📂 Logs (`99_Working_Files/Logs/`)
**Content:** Historical logs and audit trails.
**Rule:** Rotate large logs from root to here periodically.

## 📂 Archive (`99_Working_Files/Archive/`)
**Content:** Retired scripts and superseded data.
**Rule:** Never delete code; move it here.

---
**MAINTENANCE PROTOCOL:**
1.  **Weekly:** Run `organize_workspace.py` (if available) or manually move loose files to `Utilities` or `Archive`.
2.  **Daily:** Delete empty `temp_*` files.
