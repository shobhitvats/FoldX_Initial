# Visualization Issue - Quick Fix Guide

## Problem
The Molecule3dViewer component from dash-bio requires specific data format and may have compatibility issues with the current dash version.

## Solutions

### Option 1: Use Simple Text Display (Quick Fix - Working Now)
The dashboard currently shows PDB structure info without 3D rendering. This is functional for predictions.

### Option 2: Use NGL Viewer (Recommended for Production)
dash-bio's Molecule3dViewer can be replaced with a more robust solution:

1. Install nglview or use iframe-based viewer
2. Or use dash-bio's updated components

### Option 3: Use Py3Dmol (Best for Interactive Viewing)
```python
# Install: pip install py3Dmol
import py3Dmol

# In callback, create viewer:
viewer = py3Dmol.view()
viewer.addModel(pdb_content, 'pdb')
viewer.setStyle({'cartoon': {'color': 'spectrum'}})
viewer.zoomTo()
```

## Current Status
✅ **File Upload**: Working
✅ **Residue Dropdown**: Auto-populated from PDB
✅ **Mutation List**: Working  
⚠️ **3D Visualization**: Simplified (no molecular viewer)
✅ **Prediction Button**: Should work (backend integration complete)

## Testing the Prediction Button

1. Upload 1TUP.pdb file
2. Select a residue from dropdown
3. Select a mutant amino acid
4. Click "Add Mutation"
5. Click "Predict ΔΔG"

The button should send request to backend and display results.

## If Prediction Button Not Working

Check these:
1. Backend is running on port 5000
2. Frontend logs: `tail -f logs/frontend.log`
3. Backend logs: `tail -f logs/backend.log`
4. Test API directly: `curl -X POST http://localhost:5000/predict_ddg -F "pdb_file=@1TUP.pdb" -F "mutations=[\"EA42G\"]"`
