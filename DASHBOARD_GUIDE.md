# Dashboard User Guide
## DNA-Protein Interaction Explorer

**Version**: 1.0.0  
**Date**: October 8, 2025  
**For**: Prof. Saikrishnan Kayarat's Lab, IISER Pune

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [User Interface Overview](#user-interface-overview)
3. [Step-by-Step Tutorial](#step-by-step-tutorial)
4. [Understanding Results](#understanding-results)
5. [Advanced Features](#advanced-features)
6. [Troubleshooting](#troubleshooting)
7. [Technical Details](#technical-details)

---

## 🚀 Quick Start

### Prerequisites

1. **Backend API running**: Flask server must be running on port 5000
2. **Python 3.9+** with required packages installed
3. **Web browser**: Modern browser (Chrome, Firefox, Safari, Edge)

### Starting the Dashboard

```bash
# Method 1: Using quickstart script
./quickstart.sh

# Method 2: Manual start
source venv/bin/activate
python dashboard.py
```

### Access the Dashboard

Open your web browser and navigate to:
```
http://localhost:8050
```

---

## 🖥️ User Interface Overview

### Layout

The dashboard is divided into two main sections:

#### Left Panel - Control Panel (Blue Card)
- **PDB Upload**: Upload your protein structure
- **Residue Selection**: Choose which residue to mutate
- **Mutant Selection**: Select the target amino acid
- **Mutation List**: View and manage your mutations
- **Predict Button**: Submit for ΔΔG calculation

#### Right Panel - Visualization & Results (White Card)
- **3D Viewer**: Interactive molecular structure viewer
- **Results Display**: Formatted prediction results with interpretation

### Status Indicators

- 🟢 **Green Alert**: Successful operation
- 🟡 **Yellow Alert**: Warning or backend unavailable
- 🔴 **Red Alert**: Error occurred

---

## 📖 Step-by-Step Tutorial

### Example: Analyzing McrBC Mutations

#### Step 1: Upload PDB File

1. Click the **"Upload PDB File"** button in the Control Panel
2. Select your PDB file (e.g., `mcrbc_structure.pdb`)
3. Wait for confirmation message: ✅ "Success! Loaded [filename] with [N] residues"

**What happens**:
- File is validated for correct PDB format
- Structure is parsed using Biopython
- All residues are extracted and listed
- 3D structure is rendered in the viewer

#### Step 2: Select Residue to Mutate

1. Click the **"Select Residue to Mutate"** dropdown
2. Browse through available residues (format: `Chain-Position (SingleLetter/ThreeLetter)`)
3. Example: Select `A-42 (E/GLU)` (Glutamic acid on chain A at position 42)

**Tip**: Use the search function in the dropdown to quickly find specific residues

#### Step 3: Choose Mutant Amino Acid

1. Click the **"Select Mutant Amino Acid"** dropdown
2. Choose the amino acid you want to mutate to
3. Example: Select `G (GLY)` to mutate Glutamic acid to Glycine

#### Step 4: Add Mutation to List

1. Click **"Add Mutation"** button
2. The mutation appears in the list as `EA42G`
3. Repeat steps 2-4 to add more mutations

**Multiple Mutations**:
- Add as many mutations as needed
- Each mutation is processed independently
- Remove mutations by clicking the trash icon 🗑️

#### Step 5: Predict ΔΔG

1. Click the **"Predict ΔΔG"** button (green, bottom of Control Panel)
2. A loading spinner appears while processing
3. Wait for results (typically 30-120 seconds depending on protein size)

**What happens**:
- PDB file and mutation list sent to backend API
- FoldX runs RepairPDB on the structure
- FoldX calculates ΔΔG for each mutation
- Results are parsed and formatted
- 3D viewer highlights mutated residues in red

#### Step 6: Interpret Results

Results appear in a formatted table:

| Mutation | ΔΔG (kcal/mol) | Stability Effect | Interpretation |
|----------|----------------|------------------|----------------|
| EA42G | +2.15 | 🔴 Destabilizing | Likely reduces stability |
| YC100A | -0.87 | 🟡 Neutral | Minimal effect on stability |

---

## 📊 Understanding Results

### ΔΔG Values

**ΔΔG = G(mutant) - G(wild-type)**

- **Positive ΔΔG**: Mutation *increases* free energy → Less stable
- **Negative ΔΔG**: Mutation *decreases* free energy → More stable
- **ΔΔG ≈ 0**: Neutral effect on stability

### Classification Guide

| ΔΔG Range (kcal/mol) | Symbol | Effect | Typical Interpretation |
|----------------------|--------|--------|------------------------|
| > +3.0 | 🔴 | Highly Destabilizing | Major loss of stability, likely non-functional |
| +2.0 to +3.0 | 🔴 | Destabilizing | Significant stability loss |
| +1.0 to +2.0 | 🟠 | Moderately Destabilizing | May reduce stability, monitor function |
| -1.0 to +1.0 | 🟡 | Neutral | Minimal effect, likely tolerated |
| -2.0 to -1.0 | 🟢 | Stabilizing | Increases stability |
| < -2.0 | 🟢 | Highly Stabilizing | Significant stability gain |

### Biological Interpretation

#### Destabilizing Mutations (Positive ΔΔG)

**Possible Effects**:
- Reduced protein lifetime
- Increased aggregation propensity
- Loss of function
- Altered binding affinity

**Research Questions**:
- Is the residue important for structural integrity?
- Does it participate in key interactions?
- Could this explain experimental observations?

#### Stabilizing Mutations (Negative ΔΔG)

**Possible Effects**:
- Increased protein stability
- Enhanced resistance to denaturation
- Potential for protein engineering
- May affect flexibility/dynamics

**Research Questions**:
- Does increased stability affect function?
- Is flexibility important at this site?
- Could this improve protein production?

#### Neutral Mutations (ΔΔG ≈ 0)

**Possible Effects**:
- Minimal structural impact
- Conservative substitution
- Likely tolerated by protein

**Research Questions**:
- Is this position tolerant to substitutions?
- Could it be involved in non-structural roles?
- Are there compensatory effects?

---

## 🎨 Advanced Features

### 3D Structure Visualization

#### Navigation

- **Rotate**: Click and drag
- **Zoom**: Scroll wheel or pinch gesture
- **Pan**: Right-click and drag (or two-finger drag on trackpad)

#### Highlighting Mutated Residues

After prediction, mutated residues are automatically highlighted in **red**:
- **Ball-and-stick** representation for clarity
- **Larger radius** to stand out
- **Red color** for easy identification

#### Viewing Styles

The default view shows:
- **Cartoon**: Backbone structure colored by spectrum
- **Sticks**: Side chains visible

### Mutation List Management

#### Adding Multiple Mutations

```
Example workflow for systematic analysis:
1. Add EA42G (Glu→Gly at A:42)
2. Add EA42A (Glu→Ala at A:42)
3. Add EA42V (Glu→Val at A:42)
4. Add EA42L (Glu→Leu at A:42)
→ Compare effects of different substitutions at same position
```

#### Removing Mutations

- Click the **trash icon** 🗑️ next to any mutation
- Mutation is removed immediately
- No need to re-upload PDB file

### Batch Analysis

For analyzing many mutations:

1. **Systematic Scanning**: Test all possible substitutions at critical residues
2. **Hotspot Analysis**: Focus on known functional residues
3. **Conservative vs. Radical**: Compare similar vs. different amino acids

---

## 🔧 Troubleshooting

### Common Issues

#### 1. Backend Not Reachable

**Error**: "Backend: Not reachable - Start Flask server"

**Solution**:
```bash
# Terminal 1: Start backend API
cd /home/vats/Desktop/Ratul/FoldX_Initial
source venv/bin/activate
python app.py

# Terminal 2: Start dashboard
python dashboard.py
```

#### 2. PDB Upload Failed

**Error**: "Invalid PDB format: No ATOM records found"

**Solution**:
- Verify file is valid PDB format
- Check file contains ATOM or HETATM records
- Try opening in PyMOL or other viewer first
- Remove any extra headers or comments

#### 3. No Residues Found

**Error**: "No valid residues found in PDB file"

**Solution**:
- File may contain only HETATM records (ligands, water)
- Ensure protein atoms are labeled as ATOM
- Check chains are properly defined

#### 4. Prediction Timeout

**Error**: "The prediction request took too long"

**Solution**:
- Reduce number of mutations (try < 20 at once)
- Use smaller protein structures
- Increase timeout in backend configuration
- Check FoldX is functioning correctly

#### 5. 3D Viewer Not Loading

**Symptom**: Blank space where structure should appear

**Solution**:
- Refresh browser page
- Clear browser cache
- Try different browser
- Check browser console for JavaScript errors

### Browser Compatibility

**Recommended Browsers**:
- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+

**Known Issues**:
- Internet Explorer: Not supported
- Older browsers: May have rendering issues

### Performance Tips

#### For Large Proteins

- Upload once, analyze multiple mutations
- Break analysis into smaller batches
- Consider using backend API directly for batch jobs

#### For Many Mutations

- Use < 50 mutations per request
- Monitor backend logs for progress
- Consider parallelizing using API directly

---

## 🔬 Technical Details

### Architecture

```
User Browser (Port 8050)
    ↓ HTTP/HTTPS
Dash Frontend (Python)
    ↓ REST API (Port 5000)
Flask Backend
    ↓ Subprocess
FoldX Executable
    ↓ File I/O
PDB Files & Results
```

### Data Flow

1. **Upload**: PDB file → Base64 encoded → Decoded in callback
2. **Parse**: Biopython PDBParser → Extract residues → Populate dropdown
3. **Visualize**: Molecule3dViewer → WebGL rendering → Interactive 3D
4. **Request**: Mutation list + PDB → POST to Flask API → FoldX calculation
5. **Response**: JSON with ΔΔG → Parse and format → Display results
6. **Highlight**: Extract residue IDs → Update viewer → Red highlighting

### File Formats

#### Input: PDB Files

Standard Protein Data Bank format:
```
ATOM      1  N   MET A   1      20.154  29.699   5.276  1.00 49.05           N
ATOM      2  CA  MET A   1      21.509  29.939   4.783  1.00 49.05           C
...
```

#### Mutation Format

FoldX format: `[Original AA][Chain ID][Residue Number][Mutant AA]`

Examples:
- `EA42G`: Glutamic acid (E) on chain A at position 42 → Glycine (G)
- `YC100A`: Tyrosine (Y) on chain C at position 100 → Alanine (A)
- `RB55K`: Arginine (R) on chain B at position 55 → Lysine (K)

### API Endpoints Used

#### Backend Health Check
```
GET http://127.0.0.1:5000/health
→ {"status": "healthy", "service": "FoldX Mutation Prediction API"}
```

#### Prediction Request
```
POST http://127.0.0.1:5000/predict_ddg
Content-Type: multipart/form-data

pdb_file: [binary PDB data]
mutations: ["EA42G", "YC100A"]

→ {"status": "success", "predictions": [...]}
```

---

## 📚 Best Practices

### For Experimental Biologists

1. **Start Small**: Test 1-2 mutations first to verify workflow
2. **Document**: Keep notes on which mutations you're testing and why
3. **Compare**: Run wild-type structure through workflow to verify
4. **Validate**: Correlate predictions with experimental data when available
5. **Iterate**: Use predictions to design next round of experiments

### For Structural Analysis

1. **Context Matters**: Consider residue environment (buried vs. surface)
2. **Check Neighbors**: Analyze residues in contact with mutation site
3. **Multiple Models**: If NMR structure, test multiple models
4. **Resolution**: Higher resolution structures give more reliable predictions
5. **Validation**: Cross-reference with other prediction tools

### For Lab Workflow Integration

1. **Batch Mode**: Use API directly for large-scale analysis
2. **Documentation**: Save results for lab notebook
3. **Reproducibility**: Record PDB file, mutations, and FoldX version
4. **Collaboration**: Share dashboard URL with lab members
5. **Version Control**: Keep track of structure versions used

---

## 🎓 Educational Resources

### Learning More About ΔΔG

- **Thermodynamics Review**: Free energy changes in protein folding
- **FoldX Documentation**: https://foldxsuite.crg.eu/
- **Protein Stability**: Textbook chapters on protein thermodynamics

### Relevant Publications

- Schymkowitz et al., *Nucleic Acids Research*, 2005 (FoldX paper)
- Your lab's publications on McrBC and LlaGI

### Online Tools

- **PyMOL**: Advanced molecular visualization
- **UCSF Chimera**: Structure analysis and display
- **Swiss-PdbViewer**: PDB file editing and analysis

---

## 📞 Support

### For Technical Issues

1. Check this user guide
2. Review logs: `logs/foldx_api.log`
3. Check backend status indicator
4. Try restarting both backend and dashboard

### For Research Questions

- **Lab**: Prof. Saikrishnan Kayarat
- **Institution**: IISER Pune
- **Email**: saikrishnan.kayarat@iiserpune.ac.in

### For Software Development

- Review `README.md` for API usage
- See `SECURITY_REVIEW.md` for technical details
- Check `DEPLOYMENT.md` for advanced configuration

---

## 📝 Changelog

### Version 1.0.0 (October 2025)

**Initial Release**
- Interactive PDB upload with validation
- Biopython-based residue parsing
- Dropdown selection for intuitive mutation specification
- Real-time 3D structure visualization
- Integration with Flask backend API
- Formatted results with stability classification
- Automatic highlighting of mutated residues
- Comprehensive error handling
- Bootstrap-based responsive design

---

## ✅ Quick Reference

### Keyboard Shortcuts

| Action | Shortcut |
|--------|----------|
| Upload PDB | Click upload button |
| Remove mutation | Click trash icon |
| Submit analysis | Click Predict ΔΔG |

### Color Legend

| Color | Meaning |
|-------|---------|
| 🔴 Red | Destabilizing mutation or error |
| 🟠 Orange | Moderately destabilizing |
| 🟡 Yellow | Neutral effect or warning |
| 🟢 Green | Stabilizing mutation or success |
| 🔵 Blue | Information or active element |

### Mutation Nomenclature

| Example | Interpretation |
|---------|----------------|
| EA42G | E→G at chain A position 42 |
| LC100A | L→A at chain C position 100 |
| RB55K | R→K at chain B position 55 |

---

**Dashboard Version**: 1.0.0  
**Last Updated**: October 8, 2025  
**Designed for**: Experimental biologists studying DNA-protein interactions
