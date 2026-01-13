#!/bin/bash
# Change to the target directory
cd /srv/BI/TM/01-PCC/12-sales_force || { echo "Failed to change directory"; exit 1; }

# Activate the virtual environment
source /srv/BI/TM/01-PCC/12-sales_force/venv/bin/activate

# Check if the virtual environment was activated
if [[ "/srv/BI/TM/01-PCC/12-sales_force/venv" != "" ]]; then
  echo "Virtual environment activated"
  # Run Streamlit
  python3 main.py
else
  echo "Failed to activate virtual environment"
fi
