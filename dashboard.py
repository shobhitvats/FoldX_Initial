"""
DNA-Protein Interaction Explorer - Dash Frontend
================================================
Interactive web dashboard for protein mutation stability prediction.

This application provides an intuitive interface for Prof. Saikrishnan Kayarat's
research group at IISER Pune to analyze protein stability changes (ΔΔG) for
DNA-binding proteins like McrBC and LlaGI.

Features:
- PDB file upload with interactive molecular viewer
- Dropdown-based residue selection (auto-populated from structure)
- Real-time ΔΔG predictions from Flask backend API
- Visual highlighting of mutated residues
- Comprehensive error handling and validation

Author: Bioinformatics Toolkit
Date: October 2025
Version: 1.0.0
"""

import base64
import io
import re
import json
import logging
from typing import Dict, List, Optional, Tuple, Any

import dash
from dash import dcc, html, Input, Output, State, callback_context
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
import requests
from Bio import PDB
from Bio.PDB import PDBIO, Select
import py3Dmol

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==========================================
# Configuration
# ==========================================

# Backend API configuration
BACKEND_API_URL = "http://127.0.0.1:5000/predict_ddg"
BACKEND_HEALTH_URL = "http://127.0.0.1:5000/health"

# Amino acid single-letter to three-letter code mapping
AA_CODES = {
    'A': 'ALA', 'C': 'CYS', 'D': 'ASP', 'E': 'GLU', 'F': 'PHE',
    'G': 'GLY', 'H': 'HIS', 'I': 'ILE', 'K': 'LYS', 'L': 'LEU',
    'M': 'MET', 'N': 'ASN', 'P': 'PRO', 'Q': 'GLN', 'R': 'ARG',
    'S': 'SER', 'T': 'THR', 'V': 'VAL', 'W': 'TRP', 'Y': 'TYR'
}

# Reverse mapping
AA_CODES_REV = {v: k for k, v in AA_CODES.items()}

# ==========================================
# Utility Functions
# ==========================================

def parse_pdb_residues(pdb_content: str) -> List[Dict[str, Any]]:
    """
    Parse PDB file to extract all residue information.
    
    Args:
        pdb_content: PDB file content as string
    
    Returns:
        List of dictionaries with residue information:
        [{'chain': 'A', 'resid': 42, 'resname': 'GLU', 'label': 'A-42-GLU'}, ...]
    """
    try:
        # Parse PDB structure
        parser = PDB.PDBParser(QUIET=True)
        structure = parser.get_structure('protein', io.StringIO(pdb_content))
        
        residues = []
        seen = set()  # Avoid duplicates
        
        for model in structure:
            for chain in model:
                chain_id = chain.get_id()
                for residue in chain:
                    # Skip heteroatoms (water, ligands, etc.)
                    if residue.get_id()[0] != ' ':
                        continue
                    
                    res_id = residue.get_id()[1]
                    res_name = residue.get_resname()
                    
                    # Create unique identifier
                    unique_id = f"{chain_id}-{res_id}-{res_name}"
                    
                    if unique_id not in seen:
                        seen.add(unique_id)
                        
                        # Get single-letter code
                        single_letter = AA_CODES_REV.get(res_name, 'X')
                        
                        residues.append({
                            'chain': chain_id,
                            'resid': res_id,
                            'resname': res_name,
                            'single_letter': single_letter,
                            'label': f"{chain_id}-{res_id} ({single_letter}/{res_name})",
                            'value': f"{chain_id}{res_id}"
                        })
        
        # Sort by chain and residue ID
        residues.sort(key=lambda x: (x['chain'], x['resid']))
        
        logger.info(f"Parsed {len(residues)} residues from PDB")
        return residues
    
    except Exception as e:
        logger.error(f"Error parsing PDB: {e}")
        raise ValueError(f"Failed to parse PDB file: {str(e)}")


def validate_mutation_format(mutation: str) -> bool:
    """
    Validate mutation format: [Original AA][Chain ID][Residue Number][Mutant AA]
    Example: EA42G
    
    Args:
        mutation: Mutation string to validate
    
    Returns:
        True if valid, False otherwise
    """
    if len(mutation) < 4:
        return False
    
    # Check format: starts with letter, has chain ID, residue number, ends with letter
    if mutation[0] not in AA_CODES or mutation[-1] not in AA_CODES:
        return False
    
    # Extract middle part (chain + residue number)
    middle = mutation[1:-1]
    if len(middle) < 2:
        return False
    
    # Chain ID should be a single character, rest should be digits
    if not middle[1:].isdigit():
        return False
    
    return True


def create_mutation_string(residue_info: Dict, mutant_aa: str) -> str:
    """
    Create mutation string in FoldX format from residue info and mutant AA.
    
    Args:
        residue_info: Dictionary with chain, resid, single_letter
        mutant_aa: Single letter code for mutant amino acid
    
    Returns:
        Mutation string (e.g., "EA42G")
    """
    original = residue_info['single_letter']
    chain = residue_info['chain']
    resid = residue_info['resid']
    
    return f"{original}{chain}{resid}{mutant_aa}"


def decode_pdb_content(content: str) -> str:
    """
    Decode base64-encoded PDB file content from dcc.Upload.
    
    Args:
        content: Base64-encoded string from dcc.Upload
    
    Returns:
        Decoded PDB content as string
    """
    try:
        # Remove data URL prefix if present
        if ',' in content:
            content = content.split(',')[1]
        
        # Decode base64
        decoded = base64.b64decode(content)
        
        # Convert to string
        pdb_string = decoded.decode('utf-8')
        
        return pdb_string
    
    except Exception as e:
        logger.error(f"Error decoding PDB content: {e}")
        raise ValueError(f"Failed to decode PDB file: {str(e)}")


def create_3d_viewer_html(pdb_content: str, selected_residue: Optional[str] = None, 
                         mutations: Optional[List[str]] = None, title: str = "Protein Structure",
                         show_labels: bool = True) -> str:
    """
    Create 3D molecular viewer HTML using py3Dmol.
    
    Args:
        pdb_content: PDB file content as string
        selected_residue: Currently selected residue (e.g., 'A42')
        mutations: List of mutation strings (e.g., ['EA42G', 'KA100R'])
        title: Title for the viewer
        show_labels: Whether to show hover labels on residues
    
    Returns:
        HTML string with embedded 3D viewer
    """
    try:
        logger.info(f"Creating 3D viewer - Selected: {selected_residue}, Mutations: {mutations}, Labels: {show_labels}")
        
        # Create py3Dmol view
        view = py3Dmol.view(width=800, height=450)
        
        # Add PDB structure
        view.addModel(pdb_content, 'pdb')
        
        # Set default style - cartoon for protein backbone
        view.setStyle({'cartoon': {'color': 'spectrum'}})
        
        # Add hover labels for all residues (only if enabled)
        if show_labels:
            # This will show residue name, chain, and position on hover
            view.addResLabels({'elem': 'C', 'atom': 'CA'}, {
                'font': 'Arial',
                'fontSize': 12,
                'fontColor': 'black',
                'backgroundColor': 'white',
                'backgroundOpacity': 0.8,
                'showBackground': True
            })
            logger.info("Hover labels enabled")
        
        # Highlight selected residue in yellow
        if selected_residue and len(selected_residue) >= 2:
            chain = selected_residue[0]
            resid = int(selected_residue[1:])
            logger.info(f"Highlighting selected residue: chain {chain}, residue {resid}")
            
            view.addStyle(
                {'chain': chain, 'resi': resid},
                {'stick': {'color': 'yellow', 'radius': 0.3}, 
                 'sphere': {'color': 'yellow', 'radius': 0.5}}
            )
            
            # Add a prominent label for selected residue
            view.addLabel(f"Selected: {chain}{resid}", {
                'position': {'chain': chain, 'resi': resid, 'atom': 'CA'},
                'backgroundColor': 'yellow',
                'fontColor': 'black',
                'fontSize': 14,
                'backgroundOpacity': 0.8
            })
        
        # Highlight mutated residues in green
        if mutations:
            for mut in mutations:
                if len(mut) >= 4:
                    chain = mut[1]  # Second character is chain
                    resid_str = mut[2:-1]  # Middle part is residue number
                    if resid_str.isdigit():
                        resid = int(resid_str)
                        orig_aa = mut[0]
                        new_aa = mut[-1]
                        logger.info(f"Highlighting mutated residue: chain {chain}, residue {resid}")
                        
                        view.addStyle(
                            {'chain': chain, 'resi': resid},
                            {'stick': {'color': 'green', 'radius': 0.3},
                             'sphere': {'color': 'green', 'radius': 0.5}}
                        )
                        
                        # Add a label for mutated residue
                        view.addLabel(f"Mutated: {chain}{resid} ({orig_aa}→{new_aa})", {
                            'position': {'chain': chain, 'resi': resid, 'atom': 'CA'},
                            'backgroundColor': 'green',
                            'fontColor': 'white',
                            'fontSize': 14,
                            'backgroundOpacity': 0.8
                        })
        
        # Enable hover labels for all residues
        # This creates interactive tooltips showing residue info on mouseover
        view.setHoverable({}, True, 
            '''function(atom,viewer,event,container) {
                if(!atom.label) {
                    atom.label = viewer.addLabel(atom.resn + " " + atom.chain + ":" + atom.resi, 
                        {position: atom, backgroundColor: 'mintcream', fontColor:'black', fontSize: 12});
                }
            }''',
            '''function(atom,viewer) { 
                if(atom.label) {
                    viewer.removeLabel(atom.label);
                    delete atom.label;
                }
            }'''
        )
        
        # Set zoom and center
        view.zoomTo()
        view.zoom(0.8)
        
        # Generate HTML
        html_content = view._make_html()
        
        logger.info("✓ 3D viewer HTML generated successfully")
        return html_content
    
    except Exception as e:
        logger.error(f"Error creating 3D viewer: {e}", exc_info=True)
        return f"<div style='padding: 20px; text-align: center;'>Error creating 3D viewer: {str(e)}</div>"


def create_highlight_styles(pdb_content: str, selected_residue: Optional[str] = None, 
                           mutations: Optional[List[str]] = None) -> Dict:
    """
    Create styling configuration for Molecule3dViewer to highlight selected/mutated residues.
    
    Args:
        pdb_content: PDB file content as string
        selected_residue: Currently selected residue (e.g., 'A42')
        mutations: List of mutation strings (e.g., ['EA42G', 'KA100R'])
    
    Returns:
        Dictionary with atom styling configuration for Molecule3dViewer
        Colors: selected residue = yellow (#FFD700), mutated residues = green (#00FF00)
    """
    try:
        styles = {}
        
        # Parse structure to get atom serial numbers for residues
        parser = PDB.PDBParser(QUIET=True)
        structure = parser.get_structure('protein', io.StringIO(pdb_content))
        
        # Extract chain and residue number from selected and mutations
        highlight_info = {}
        
        # Add selected residue (yellow)
        if selected_residue:
            # Format: 'A42' -> chain='A', resid=42
            if len(selected_residue) >= 2:
                chain = selected_residue[0]
                resid = int(selected_residue[1:])
                highlight_info[(chain, resid)] = {'color': '#FFD700', 'type': 'selected'}
                logger.info(f"Will highlight selected residue: {chain}-{resid} in yellow")
        
        # Add mutated residues (green)
        if mutations:
            for mut in mutations:
                # Parse mutation string: EA42G -> chain='A', resid=42
                if len(mut) >= 4:
                    chain = mut[1]  # Second character is chain ID
                    resid_str = mut[2:-1]  # Middle part is residue number
                    if resid_str.isdigit():
                        resid = int(resid_str)
                        # Only override if not already selected (selected takes precedence for visibility)
                        if (chain, resid) not in highlight_info:
                            highlight_info[(chain, resid)] = {'color': '#00FF00', 'type': 'mutated'}
                            logger.info(f"Will highlight mutated residue: {chain}-{resid} in green")
        
        # Build atom-level styles
        atom_styles = {}
        
        for model in structure:
            for chain in model:
                chain_id = chain.get_id()
                for residue in chain:
                    if residue.get_id()[0] != ' ':  # Skip heteroatoms
                        continue
                    
                    res_id = residue.get_id()[1]
                    
                    # Check if this residue should be highlighted
                    if (chain_id, res_id) in highlight_info:
                        color_info = highlight_info[(chain_id, res_id)]
                        
                        # Add all atoms in this residue to styling
                        for atom in residue:
                            atom_serial = atom.get_serial_number()
                            atom_styles[atom_serial] = {
                                'color': color_info['color'],
                                'visualization_type': 'sphere'  # Make highlighted atoms more visible
                            }
        
        logger.info(f"Created styles for {len(atom_styles)} atoms in {len(highlight_info)} residues")
        
        return {
            'atoms': atom_styles
        }
    
    except Exception as e:
        logger.error(f"Error creating highlight styles: {e}")
        return {}


def format_prediction_results(predictions: List[Dict], pdb_filename: str) -> str:
    """
    Format ΔΔG predictions as Markdown for display.
    
    Args:
        predictions: List of prediction dictionaries
        pdb_filename: Name of the PDB file
    
    Returns:
        Formatted markdown string
    """
    md = f"### 🧬 Prediction Results: {pdb_filename}\n\n"
    
    if not predictions:
        md += "*No predictions available.*\n"
        return md
    
    # Create table
    md += "| Mutation | ΔΔG (kcal/mol) | Stability Effect | Interpretation |\n"
    md += "|----------|----------------|------------------|----------------|\n"
    
    for pred in predictions:
        mutation = pred['mutation']
        ddg = pred.get('ddg_kcal_mol')
        
        if ddg is None:
            md += f"| {mutation} | *N/A* | *Failed* | {pred.get('error', 'Unknown error')} |\n"
            continue
        
        # Classify stability effect
        if ddg > 2:
            effect = "🔴 Destabilizing"
            interpretation = "Likely reduces stability"
        elif ddg > 1:
            effect = "🟠 Moderately Destabilizing"
            interpretation = "May reduce stability"
        elif ddg < -2:
            effect = "🟢 Highly Stabilizing"
            interpretation = "Increases stability significantly"
        elif ddg < -1:
            effect = "🟢 Stabilizing"
            interpretation = "Increases stability"
        else:
            effect = "🟡 Neutral"
            interpretation = "Minimal effect on stability"
        
        md += f"| {mutation} | {ddg:+.2f} | {effect} | {interpretation} |\n"
    
    md += "\n"
    md += "#### 📊 Interpretation Guide:\n"
    md += "- **Positive ΔΔG**: Mutation *increases* free energy → *Less stable*\n"
    md += "- **Negative ΔΔG**: Mutation *decreases* free energy → *More stable*\n"
    md += "- **|ΔΔG| < 1**: Small effect, likely tolerated\n"
    md += "- **|ΔΔG| > 3**: Large effect, may impact function\n"
    
    return md


# ==========================================
# Initialize Dash App
# ==========================================

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.BOOTSTRAP],
    title="Mutation Stability Predictor",
    suppress_callback_exceptions=True
)

# ==========================================
# App Layout
# ==========================================

app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col([
            html.H1([
                html.I(className="bi bi-virus me-3"),
                "Mutation Stability Predictor for DNA-Binding Proteins"
            ], className="text-primary mb-2")
        ])
    ]),
    
    html.Hr(),
    
    # Main Content
    dbc.Row([
        # Left Column - Control Panel
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.I(className="bi bi-sliders me-2"),
                    html.Strong("Control Panel")
                ]),
                dbc.CardBody([
                    # PDB File Upload
                    html.Label("1. Upload PDB File", className="fw-bold mb-2"),
                    dcc.Upload(
                        id='upload-pdb',
                        children=dbc.Button([
                            html.I(className="bi bi-cloud-upload me-2"),
                            "Upload PDB File"
                        ], color="primary", outline=True, className="w-100"),
                        multiple=False,
                        accept='.pdb'
                    ),
                    html.Div(id='upload-status', className="mt-2"),
                    
                    html.Hr(className="my-4"),
                    
                    # Residue Selection
                    html.Label("2. Select Residue to Mutate", className="fw-bold mb-2"),
                    dcc.Dropdown(
                        id='residue-dropdown',
                        placeholder="Upload PDB file first...",
                        disabled=True,
                        className="mb-3"
                    ),
                    
                    # Mutant Amino Acid Selection
                    html.Label("3. Select Mutant Amino Acid", className="fw-bold mb-2"),
                    dcc.Dropdown(
                        id='mutant-aa-dropdown',
                        options=[
                            {'label': f'{code} ({name})', 'value': code}
                            for code, name in sorted(AA_CODES.items())
                        ],
                        placeholder="Choose amino acid...",
                        disabled=True,
                        className="mb-3"
                    ),
                    
                    # Add to mutation list button
                    dbc.Button([
                        html.I(className="bi bi-plus-circle me-2"),
                        "Add Mutation"
                    ], id='add-mutation-btn', color="secondary", className="w-100 mb-3", disabled=True),
                    
                    # Mutation list display
                    html.Label("4. Mutations to Analyze", className="fw-bold mb-2"),
                    dbc.ListGroup(id='mutation-list', className="mb-3"),
                    
                    html.Hr(className="my-4"),
                    
                    # Submit Button
                    dbc.Button([
                        html.I(className="bi bi-play-circle me-2"),
                        "Predict ΔΔG"
                    ], id='submit-btn', color="success", size="lg", className="w-100", disabled=True),
                    
                    # Backend status
                    html.Div(id='backend-status', className="mt-3")
                ])
            ], className="shadow-sm")
        ], width=4),
        
        # Right Column - Display Panel
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.I(className="bi bi-eye me-2"),
                    html.Strong("Visualization & Results")
                ]),
                dbc.CardBody([
                    # Loading wrapper
                    dcc.Loading(
                        id="loading",
                        type="circle",
                        children=[
                            # Molecular Viewer
                            html.Div([
                                dbc.Row([
                                    dbc.Col([
                                        html.H5("3D Protein Structure", className="mb-0")
                                    ], width=8),
                                    dbc.Col([
                                        dbc.Checklist(
                                            id='show-labels-checkbox',
                                            options=[
                                                {'label': ' Show Labels', 'value': 'show'}
                                            ],
                                            value=['show'],  # Default: labels ON
                                            inline=True,
                                            switch=True,
                                            className="float-end"
                                        )
                                    ], width=4)
                                ], className="mb-3"),
                                html.Div(
                                    id='molecule-viewer-container',
                                    style={'height': '500px', 'border': '1px solid #dee2e6', 'borderRadius': '5px'},
                                    children=[
                                        html.Div([
                                            html.I(className="bi bi-box-seam display-1 text-muted mb-3"),
                                            html.P("Upload a PDB file to view structure", className="text-muted")
                                        ], className="d-flex flex-column align-items-center justify-content-center h-100")
                                    ]
                                )
                            ], className="mb-4"),
                            
                            # Results Display
                            html.Div([
                                html.H5("Prediction Results", className="mb-3"),
                                dcc.Markdown(
                                    id='results-display',
                                    children="*Upload a PDB file and specify mutations to see predictions.*",
                                    className="border p-3 rounded bg-light"
                                )
                            ])
                        ]
                    )
                ])
            ], className="shadow-sm")
        ], width=8)
    ]),
    
    # Footer
    html.Hr(className="mt-5"),
    dbc.Row([
        dbc.Col([
            html.P([
                html.Small([
                    html.A("View Backend API", href="http://127.0.0.1:5000/health", target="_blank"),
                    " | Version 1.0.0"
                ], className="text-muted")
            ], className="text-center")
        ])
    ]),
    
    # Hidden div to store PDB content and residue data
    dcc.Store(id='pdb-content-store'),
    dcc.Store(id='residue-data-store'),
    dcc.Store(id='mutation-list-store', data=[])
    
], fluid=True, className="py-4")


# ==========================================
# Callbacks
# ==========================================

@app.callback(
    [
        Output('upload-status', 'children'),
        Output('pdb-content-store', 'data'),
        Output('residue-data-store', 'data'),
        Output('residue-dropdown', 'options'),
        Output('residue-dropdown', 'disabled'),
        Output('mutant-aa-dropdown', 'disabled'),
        Output('molecule-viewer-container', 'children')
    ],
    Input('upload-pdb', 'contents'),
    State('upload-pdb', 'filename')
)
def handle_pdb_upload(contents, filename):
    """
    Handle PDB file upload and parse residues.
    
    This callback:
    1. Decodes the uploaded PDB file
    2. Validates the file format
    3. Parses residues using Biopython
    4. Populates the residue dropdown
    5. Displays the initial 3D structure
    """
    if contents is None:
        raise PreventUpdate
    
    try:
        # Decode PDB content
        pdb_content = decode_pdb_content(contents)
        
        # Validate PDB format (basic check)
        if not any(line.startswith(('ATOM', 'HETATM')) for line in pdb_content.split('\n')):
            raise ValueError("Invalid PDB format: No ATOM records found")
        
        # Parse residues
        residues = parse_pdb_residues(pdb_content)
        
        if not residues:
            raise ValueError("No valid residues found in PDB file")
        
        # Create dropdown options
        dropdown_options = [
            {'label': res['label'], 'value': res['value']}
            for res in residues
        ]
        
        # Create 3D molecular viewer
        try:
            logger.info("Creating 3D molecular viewer with py3Dmol...")
            
            # Generate 3D viewer HTML
            viewer_html = create_3d_viewer_html(pdb_content, selected_residue=None, mutations=None, title=filename)
            
            # Create viewer with legend
            viewer = html.Div([
                # Info banner
                dbc.Alert([
                    html.I(className="bi bi-check-circle me-2"),
                    html.Strong(f"Loaded {filename} "),
                    f"({len(residues)} residues)"
                ], color="success", className="mb-2"),
                
                # 3D Viewer iframe
                html.Iframe(
                    id='molecule-viewer-iframe',
                    srcDoc=viewer_html,
                    style={
                        'width': '100%',
                        'height': '450px',
                        'border': '1px solid #dee2e6',
                        'borderRadius': '5px'
                    }
                ),
                
                # Legend
                html.Div([
                    html.Small([
                        html.Span("🟡 ", style={'fontSize': '16px'}),
                        "Selected Residue  ",
                        html.Span("🟢 ", style={'fontSize': '16px'}),
                        "Mutated Residues  ",
                        html.Span("🔵 ", style={'fontSize': '16px'}),
                        "Protein Backbone"
                    ], className="text-muted")
                ], className="text-center mt-2 p-2 bg-light rounded")
            ], style={'height': '500px'})
            
            logger.info("✓ 3D viewer created successfully")
            
        except Exception as e:
            logger.error(f"✗ Error creating 3D viewer: {e}", exc_info=True)
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            
            # Fallback to error display
            viewer = html.Div([
                dbc.Alert([
                    html.I(className="bi bi-exclamation-triangle me-2"),
                    html.Strong("3D Viewer Error: "),
                    str(e)
                ], color="warning", className="mb-3"),
                html.P("The PDB file was loaded but 3D visualization failed.", className="text-muted")
            ], className="d-flex flex-column align-items-center justify-content-center", style={'height': '500px'})
        
        # Success status
        status = dbc.Alert([
            html.I(className="bi bi-check-circle me-2"),
            html.Strong(f"Success! "),
            f"Loaded {filename} with {len(residues)} residues."
        ], color="success", className="mb-0")
        
        logger.info(f"Successfully uploaded and parsed {filename}")
        
        return (
            status,
            pdb_content,
            residues,
            dropdown_options,
            False,  # Enable residue dropdown
            False,  # Enable mutant AA dropdown
            viewer
        )
    
    except Exception as e:
        logger.error(f"Error handling PDB upload: {e}")
        
        error_status = dbc.Alert([
            html.I(className="bi bi-exclamation-triangle me-2"),
            html.Strong("Error! "),
            str(e)
        ], color="danger", className="mb-0")
        
        return (
            error_status,
            None,
            None,
            [],
            True,  # Keep dropdown disabled
            True,  # Keep mutant AA dropdown disabled
            html.Div([
                html.I(className="bi bi-box-seam display-1 text-muted mb-3"),
                html.P("Upload a valid PDB file to view structure", className="text-muted")
            ], className="d-flex flex-column align-items-center justify-content-center h-100")
        )


# Callback to toggle labels in 3D viewer based on checkbox
@app.callback(
    Output('molecule-viewer-container', 'children', allow_duplicate=True),
    Input('show-labels-checkbox', 'value'),
    [
        State('pdb-content-store', 'data'),
        State('residue-dropdown', 'value'),
        State('mutation-list-store', 'data')
    ],
    prevent_initial_call=True
)
def toggle_viewer_labels(show_labels_value, pdb_content, selected_residue, mutations):
    """Update 3D viewer when label checkbox is toggled."""
    try:
        if not pdb_content:
            return html.Div([
                html.I(className="bi bi-box-seam display-1 text-muted mb-3"),
                html.P("Upload a valid PDB file to view structure", className="text-muted")
            ], className="d-flex flex-column align-items-center justify-content-center h-100")
        
        # Convert checkbox value to boolean
        show_labels = 'show' in (show_labels_value or [])
        logger.info(f"Toggle labels: show_labels={show_labels}, selected={selected_residue}, mutations={mutations}")
        
        # Generate 3D viewer with updated label setting
        viewer_html = create_3d_viewer_html(
            pdb_content, 
            selected_residue=selected_residue,
            mutations=mutations or [],
            title="Protein Structure",
            show_labels=show_labels
        )
        
        return html.Div([
            html.Iframe(
                srcDoc=viewer_html,
                style={
                    'width': '100%',
                    'height': '450px',
                    'border': '1px solid #dee2e6',
                    'borderRadius': '5px'
                }
            ),
            
            # Legend
            html.Div([
                html.Small([
                    html.Span("🟡 ", style={'fontSize': '16px'}),
                    "Selected Residue  ",
                    html.Span("🟢 ", style={'fontSize': '16px'}),
                    "Mutated Residues  ",
                    html.Span("🔵 ", style={'fontSize': '16px'}),
                    "Protein Backbone"
                ], className="text-muted")
            ], className="text-center mt-2 p-2 bg-light rounded")
        ], style={'height': '500px'})
        
    except Exception as e:
        logger.error(f"Error toggling labels: {e}", exc_info=True)
        return html.Div([
            dbc.Alert([
                html.I(className="bi bi-exclamation-triangle me-2"),
                f"Error updating viewer: {str(e)}"
            ], color="warning")
        ], style={'height': '500px'})


# Callback to enable/disable Add Mutation button based on dropdown selections
@app.callback(
    Output('add-mutation-btn', 'disabled', allow_duplicate=True),
    [
        Input('residue-dropdown', 'value'),
        Input('mutant-aa-dropdown', 'value')
    ],
    prevent_initial_call=True
)
def toggle_add_button(residue_value, mutant_aa):
    """Enable Add Mutation button only when both dropdowns have selections."""
    return not (residue_value and mutant_aa)


@app.callback(
    [
        Output('mutation-list-store', 'data'),
        Output('mutation-list', 'children'),
        Output('add-mutation-btn', 'disabled', allow_duplicate=True),
        Output('submit-btn', 'disabled')
    ],
    [
        Input('add-mutation-btn', 'n_clicks'),
        Input({'type': 'remove-mutation-btn', 'index': dash.dependencies.ALL}, 'n_clicks')
    ],
    [
        State('residue-dropdown', 'value'),
        State('mutant-aa-dropdown', 'value'),
        State('residue-data-store', 'data'),
        State('mutation-list-store', 'data')
    ],
    prevent_initial_call=True
)
def manage_mutation_list(add_clicks, remove_clicks, residue_value, mutant_aa, residue_data, current_mutations):
    """
    Manage the list of mutations to be analyzed.
    
    This callback:
    1. Adds mutations to the list when "Add Mutation" is clicked
    2. Removes mutations when individual remove buttons are clicked
    3. Validates inputs before adding
    4. Updates the visual list display
    """
    ctx = callback_context
    
    if not ctx.triggered:
        raise PreventUpdate
    
    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    # Initialize mutation list if None
    if current_mutations is None:
        current_mutations = []
    
    # Handle add mutation
    if triggered_id == 'add-mutation-btn':
        if add_clicks is None or add_clicks == 0:
            raise PreventUpdate
        
        # Validate inputs
        if not residue_value or not mutant_aa:
            return current_mutations, create_mutation_list_display(current_mutations), True, len(current_mutations) == 0
        
        # Find residue info
        residue_info = None
        for res in residue_data:
            if res['value'] == residue_value:
                residue_info = res
                break
        
        if not residue_info:
            return current_mutations, create_mutation_list_display(current_mutations), True, len(current_mutations) == 0
        
        # Create mutation string
        mutation_str = create_mutation_string(residue_info, mutant_aa)
        
        # Check if mutation already exists
        if mutation_str in current_mutations:
            logger.info(f"Mutation {mutation_str} already in list")
            return current_mutations, create_mutation_list_display(current_mutations), False, len(current_mutations) == 0
        
        # Add mutation
        current_mutations.append(mutation_str)
        logger.info(f"Added mutation: {mutation_str}")
    
    # Handle remove mutation
    elif 'remove-mutation-btn' in triggered_id:
        try:
            button_info = json.loads(triggered_id)
            index = button_info['index']
            if 0 <= index < len(current_mutations):
                removed = current_mutations.pop(index)
                logger.info(f"Removed mutation: {removed}")
        except Exception as e:
            logger.error(f"Error removing mutation: {e}")
    
    # Create list display
    list_display = create_mutation_list_display(current_mutations)
    
    # Enable/disable buttons
    add_disabled = not residue_value or not mutant_aa
    submit_disabled = len(current_mutations) == 0
    
    return current_mutations, list_display, add_disabled, submit_disabled


def create_mutation_list_display(mutations: List[str]) -> List:
    """
    Create visual display of mutation list with remove buttons.
    
    Args:
        mutations: List of mutation strings
    
    Returns:
        List of dbc.ListGroupItem components
    """
    if not mutations:
        return [
            dbc.ListGroupItem([
                html.I(className="bi bi-info-circle me-2"),
                html.Em("No mutations added yet")
            ], color="light")
        ]
    
    items = []
    for idx, mutation in enumerate(mutations):
        items.append(
            dbc.ListGroupItem([
                dbc.Row([
                    dbc.Col([
                        html.Strong(mutation),
                        html.Small(f" (Mutation {idx + 1})", className="text-muted ms-2")
                    ], width=8),
                    dbc.Col([
                        dbc.Button([
                            html.I(className="bi bi-trash")
                        ], 
                        id={'type': 'remove-mutation-btn', 'index': idx},
                        color="danger", 
                        size="sm", 
                        outline=True,
                        className="float-end")
                    ], width=4)
                ], align="center")
            ])
        )
    
    return items


@app.callback(
    Output('molecule-viewer-container', 'children', allow_duplicate=True),
    [
        Input('residue-dropdown', 'value'),
        Input('mutation-list-store', 'data')
    ],
    [
        State('pdb-content-store', 'data'),
        State('residue-data-store', 'data')
    ],
    prevent_initial_call=True
)
def update_molecule_viewer_highlighting(selected_residue, mutations, pdb_content, residue_data):
    """
    Update 3D molecular viewer with highlighting for selected and mutated residues.
    
    This callback:
    1. Shows 3D structure with cartoon representation
    2. Displays badges showing selected residue (yellow badge)
    3. Shows mutated residues (green badges)
    4. Updates whenever residue selection or mutation list changes
    """
    if not pdb_content:
        raise PreventUpdate
    
    try:
        logger.info(f"=== UPDATE VIEWER CALLBACK ===")
        logger.info(f"Selected: {selected_residue}, Mutations: {mutations}")
        logger.info(f"PDB content available: {pdb_content is not None}")
        logger.info(f"Residue data available: {residue_data is not None}")
        
        # Build info badges for selected and mutated residues
        info_badges = []
        
        # Find selected residue info
        if selected_residue and residue_data:
            for res in residue_data:
                if res['value'] == selected_residue:
                    info_badges.append(
                        dbc.Badge([
                            html.I(className="bi bi-cursor-fill me-1"),
                            f"Selected: {res['label']}"
                        ], color="warning", className="me-2", pill=True)
                    )
                    logger.info(f"Added selected residue badge: {res['label']}")
                    break
        
        # Add mutation badges
        if mutations and residue_data:
            mutation_labels = []
            for mut in mutations:
                # Parse mutation: EA42G -> find residue A42
                if len(mut) >= 4:
                    chain = mut[1]
                    resid_str = mut[2:-1]
                    target_value = f"{chain}{resid_str}"
                    
                    for res in residue_data:
                        if res['value'] == target_value:
                            orig_aa = mut[0]
                            new_aa = mut[-1]
                            mutation_labels.append(
                                f"{res['chain']}-{res['resid']} ({orig_aa}→{new_aa})"
                            )
                            break
            
            if mutation_labels:
                info_badges.append(
                    dbc.Badge([
                        html.I(className="bi bi-arrow-left-right me-1"),
                        f"Mutations: {', '.join(mutation_labels)}"
                    ], color="success", pill=True)
                )
                logger.info(f"Added mutation badges: {mutation_labels}")
        
        # Generate updated 3D viewer with highlighting
        logger.info("Generating updated 3D viewer with highlighting...")
        try:
            viewer_html = create_3d_viewer_html(
                pdb_content, 
                selected_residue=selected_residue,
                mutations=mutations if mutations else []
            )
            
            # Create viewer with info badges
            viewer = html.Div([
                # Info badges at top
                html.Div(
                    info_badges if info_badges else [
                        dbc.Badge([
                            html.I(className="bi bi-info-circle me-1"),
                            "No residues selected yet"
                        ], color="light", className="text-dark", pill=True)
                    ],
                    className="mb-2 text-center"
                ),
                
                # 3D Viewer iframe
                html.Iframe(
                    id='molecule-viewer-iframe',
                    srcDoc=viewer_html,
                    style={
                        'width': '100%',
                        'height': '450px',
                        'border': '1px solid #dee2e6',
                        'borderRadius': '5px'
                    }
                ),
                
                # Legend
                html.Div([
                    html.Small([
                        html.Span("🟡 ", style={'fontSize': '16px'}),
                        "Selected Residue  ",
                        html.Span("🟢 ", style={'fontSize': '16px'}),
                        "Mutated Residues  ",
                        html.Span("🔵 ", style={'fontSize': '16px'}),
                        "Protein Backbone"
                    ], className="text-muted")
                ], className="text-center mt-2 p-2 bg-light rounded")
            ], style={'height': '500px'})
            
            logger.info("✓ 3D viewer updated with highlighting")
            return viewer
            
        except Exception as e:
            logger.error(f"Error updating 3D viewer: {e}", exc_info=True)
            return html.Div([
                dbc.Alert([
                    html.I(className="bi bi-exclamation-triangle me-2"),
                    f"Error updating viewer: {str(e)}"
                ], color="warning")
            ], style={'height': '500px'})
        
    except Exception as e:
        logger.error(f"Error updating 3D viewer: {e}")
        return html.Div([
            html.I(className="bi bi-exclamation-triangle text-warning display-1 mb-3"),
            html.P(f"Could not update 3D structure", className="text-muted")
        ], className="d-flex flex-column align-items-center justify-content-center", style={'height': '500px'})


@app.callback(
    [
        Output('results-display', 'children'),
        Output('molecule-viewer-container', 'children', allow_duplicate=True),
        Output('backend-status', 'children')
    ],
    Input('submit-btn', 'n_clicks'),
    [
        State('pdb-content-store', 'data'),
        State('mutation-list-store', 'data'),
        State('upload-pdb', 'filename')
    ],
    prevent_initial_call=True
)
def predict_stability(n_clicks, pdb_content, mutations, filename):
    """
    Send prediction request to backend API and display results.
    
    This callback:
    1. Validates that all required data is present
    2. Sends POST request to Flask backend
    3. Handles API response (success or error)
    4. Updates 3D viewer with highlighted mutated residues
    5. Displays formatted prediction results
    """
    if n_clicks is None or n_clicks == 0:
        raise PreventUpdate
    
    # Validate inputs
    if not pdb_content or not mutations or not filename:
        error_msg = "❌ **Error**: Missing required data. Please upload PDB file and add mutations."
        return error_msg, dash.no_update, create_backend_status(False, "Invalid request")
    
    try:
        logger.info(f"Sending prediction request for {len(mutations)} mutations")
        
        # Prepare request
        files = {
            'pdb_file': (filename, pdb_content.encode('utf-8'), 'chemical/x-pdb')
        }
        data = {
            'mutations': json.dumps(mutations)
        }
        
        # Send request to backend
        response = requests.post(
            BACKEND_API_URL,
            files=files,
            data=data,
            timeout=600  # 10 minute timeout
        )
        
        # Check response
        if response.status_code == 200:
            result = response.json()
            
            if result['status'] == 'success':
                predictions = result['predictions']
                
                # Format results
                results_md = format_prediction_results(predictions, filename)
                
                # Extract residue IDs for highlighting
                highlight_residues = []
                for mutation in mutations:
                    # Extract chain and residue ID from mutation string
                    # Format: EA42G -> Chain A, Residue 42
                    if len(mutation) >= 4:
                        chain = mutation[1]
                        resid_str = mutation[2:-1]
                        highlight_residues.append(f"{chain}{resid_str}")
                
                # Update viewer with 3D structure showing mutated residues
                logger.info("=== POST-PREDICTION VIEWER UPDATE ===")
                logger.info(f"Generating 3D viewer for {len(mutations)} mutations")
                
                try:
                    # Generate 3D viewer with mutated residues highlighted in green
                    viewer_html = create_3d_viewer_html(
                        pdb_content,
                        selected_residue=None,  # No selection highlighting after prediction
                        mutations=mutations,
                        title=f"Post-Mutation Structure: {filename}"
                    )
                    
                    viewer = html.Div([
                        # Success banner
                        dbc.Alert([
                            html.I(className="bi bi-check-circle-fill me-2"),
                            html.Strong("Predictions Complete! "),
                            f"Analyzed {len(mutations)} mutation(s)"
                        ], color="success", className="mb-2"),
                        
                        # Mutation badges
                        html.Div([
                            dbc.Badge(mut, color="success", className="me-2 mb-2", pill=True)
                            for mut in mutations
                        ], className="mb-2 text-center"),
                        
                        # 3D Viewer iframe showing mutated structure
                        html.Iframe(
                            id='molecule-viewer-iframe',
                            srcDoc=viewer_html,
                            style={
                                'width': '100%',
                                'height': '400px',
                                'border': '1px solid #dee2e6',
                                'borderRadius': '5px'
                            }
                        ),
                        
                        # Info and legend
                        html.Div([
                            html.Small([
                                html.Span("🟢 ", style={'fontSize': '16px'}),
                                "Mutated Residues  ",
                                html.Span("🔵 ", style={'fontSize': '16px'}),
                                "Protein Backbone"
                            ], className="text-muted d-block mb-1"),
                            html.Small([
                                html.I(className="bi bi-lightbulb me-1"),
                                "Detailed ΔΔG results are displayed in the table below"
                            ], className="text-info")
                        ], className="text-center mt-2 p-2 bg-light rounded")
                    ], style={'height': '500px'})
                    
                    logger.info("✓ Successfully created post-prediction 3D viewer")
                    
                except Exception as e:
                    logger.error(f"Error creating post-prediction viewer: {e}", exc_info=True)
                    # Fallback to simple success card if 3D viewer fails
                    viewer = html.Div([
                        dbc.Alert([
                            html.I(className="bi bi-check-circle-fill me-2"),
                            f"Predictions Complete! Analyzed {len(mutations)} mutation(s)"
                        ], color="success"),
                        html.Div([
                            dbc.Badge(mut, color="success", className="me-2 mb-2", pill=True)
                            for mut in mutations
                        ], className="text-center")
                    ], style={'height': '500px'})
                
                logger.info("Successfully received and processed predictions")
                return results_md, viewer, create_backend_status(True, "Prediction successful")
            
            else:
                error_msg = f"❌ **Backend Error**: {result.get('message', 'Unknown error')}"
                return error_msg, dash.no_update, create_backend_status(False, result.get('message'))
        
        else:
            error_data = response.json() if response.headers.get('content-type') == 'application/json' else {}
            error_msg = f"❌ **API Error ({response.status_code})**: {error_data.get('message', 'Unknown error')}"
            return error_msg, dash.no_update, create_backend_status(False, f"HTTP {response.status_code}")
    
    except requests.exceptions.Timeout:
        error_msg = "❌ **Timeout Error**: The prediction request took too long. Try fewer mutations or a smaller protein."
        return error_msg, dash.no_update, create_backend_status(False, "Timeout")
    
    except requests.exceptions.ConnectionError:
        error_msg = "❌ **Connection Error**: Cannot connect to backend API. Is the Flask server running at http://127.0.0.1:5000?"
        return error_msg, dash.no_update, create_backend_status(False, "Not reachable")
    
    except Exception as e:
        logger.error(f"Error during prediction: {e}", exc_info=True)
        error_msg = f"❌ **Unexpected Error**: {str(e)}"
        return error_msg, dash.no_update, create_backend_status(False, str(e))


def create_backend_status(is_healthy: bool, message: str) -> dbc.Alert:
    """
    Create status indicator for backend API.
    
    Args:
        is_healthy: Whether backend is responding correctly
        message: Status message
    
    Returns:
        dbc.Alert component
    """
    if is_healthy:
        return dbc.Alert([
            html.I(className="bi bi-wifi me-2"),
            html.Small(["Backend: ", html.Strong("Connected")])
        ], color="success", className="mb-0 py-1")
    else:
        return dbc.Alert([
            html.I(className="bi bi-wifi-off me-2"),
            html.Small(["Backend: ", html.Strong(message)])
        ], color="warning", className="mb-0 py-1")


# Check backend health on startup
@app.callback(
    Output('backend-status', 'children', allow_duplicate=True),
    Input('upload-pdb', 'id'),
    prevent_initial_call='initial_duplicate'
)
def check_backend_health(_):
    """
    Check if backend API is reachable on app startup.
    """
    try:
        response = requests.get(BACKEND_HEALTH_URL, timeout=5)
        if response.status_code == 200:
            return create_backend_status(True, "Ready")
    except:
        pass
    
    return create_backend_status(False, "Not reachable - Start Flask server")


# ==========================================
# Main Execution
# ==========================================

if __name__ == '__main__':
    logger.info("Starting Dash application...")
    logger.info(f"Backend API URL: {BACKEND_API_URL}")
    logger.info("Access dashboard at: http://127.0.0.1:8050")
    
    app.run_server(
        debug=True,
        host='0.0.0.0',
        port=8050
    )
