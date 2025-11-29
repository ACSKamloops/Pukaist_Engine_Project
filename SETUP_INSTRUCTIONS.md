# Pukaist Engine - Setup Instructions

## Overview
This package contains the core logic, documentation, and agent protocols for the Pukaist Evidence Indexing System. It is designed to be initialized as a standalone GitHub repository for safe development and refinement.

## Directory Structure
*   `src/`: Python automation scripts (The Engine).
*   `docs/`: System architecture and protocols (The Constitution).
*   `agent_instructions/`: Role-specific prompts for AI agents.

## Instructions for the Setup Agent

**Goal:** Initialize this folder as a git repository and structure it for development.

### Step 1: Repository Initialization
1.  Move the contents of this package to the root of your new development folder (e.g., `Pukaist_Engine_Dev`).
2.  Initialize git:
    ```bash
    git init
    git branch -M main
    ```
3.  Create a `.gitignore` file with the following content to prevent data leakage:
    ```gitignore
    # Data & Logs
    *.tsv
    *.json
    *.txt
    *.log
    __pycache__/
    
    # OS
    .DS_Store
    Thumbs.db
    
    # Local Config
    config.py
    secrets.py
    ```

### Step 2: Environment Setup
1.  Ensure Python 3.10+ is installed.
2.  (Optional) Create a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate  # or venv\Scripts\activate on Windows
    ```

### Step 3: Verification
1.  Run `python src/refinement_workflow.py --help` to ensure the core engine is executable.
2.  Review `docs/agents.md` to understand the "Clerk Standard" and "CPR Protocol".

### Step 4: First Commit
1.  Stage all files: `git add .`
2.  Commit: `git commit -m "Initial commit: Pukaist Engine Core v1.0"`

## Development Guidelines
*   **Refinement:** Edit scripts in `src/` to improve logic or add features.
*   **Testing:** Create a `tests/` folder and add unit tests.
*   **Deployment:** Once refined, copy the updated scripts back to the live `Reference Material/99_Working_Files` directory.
