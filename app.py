"""
Flask Backend API for Interactive Mutation Explorer
=====================================================
A production-ready API for calculating ΔΔG values using FoldX.

This module serves as the backend engine for Professor Saikrishnan Kayarat's lab
at IISER Pune, supporting research on DNA-protein complexes (McrBC, Type ISP 
restriction enzymes like LlaGI) by automating stability predictions for point mutations.

Author: Bioinformatics Toolkit
Date: October 2025
"""

import os
import json
import logging
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
from foldx_runner import FoldXRunner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('foldx_api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask application
app = Flask(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'pdb'}


def allowed_file(filename):
    """
    Check if the uploaded file has a valid extension.
    
    Args:
        filename (str): Name of the uploaded file
        
    Returns:
        bool: True if extension is allowed, False otherwise
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_mutation_format(mutation):
    """
    Validate mutation string format: [Original AA][Chain ID][Residue Number][Mutant AA]
    Example: EA42G (Glutamic acid on chain A at position 42 mutated to Glycine)
    
    Args:
        mutation (str): Mutation string to validate
        
    Returns:
        bool: True if format is valid, False otherwise
    """
    if len(mutation) < 4:
        return False
    
    # Check format: starts with letter, has chain ID, residue number, ends with letter
    amino_acids = 'ACDEFGHIKLMNPQRSTVWY'
    if mutation[0] not in amino_acids or mutation[-1] not in amino_acids:
        return False
    
    # Extract middle part (chain + residue number)
    middle = mutation[1:-1]
    if len(middle) < 2:
        return False
    
    # Chain ID should be a single character, rest should be digits
    if not middle[1:].isdigit():
        return False
    
    return True


@app.route('/predict_ddg', methods=['POST'])
def predict_ddg():
    """
    Main API endpoint for ΔΔG prediction.
    
    Accepts:
        - pdb_file: PDB structure file (multipart/form-data)
        - mutations: JSON string array of mutations (e.g., '["EA42G", "YC100A"]')
    
    Returns:
        JSON response with predictions or error message
    """
    logger.info("Received POST request to /predict_ddg")
    
    try:
        # Validate request contains required files and data
        if 'pdb_file' not in request.files:
            logger.warning("No PDB file in request")
            return jsonify({
                'status': 'error',
                'message': 'No PDB file provided in the request'
            }), 400
        
        if 'mutations' not in request.form:
            logger.warning("No mutations list in request")
            return jsonify({
                'status': 'error',
                'message': 'No mutations list provided in the request'
            }), 400
        
        # Extract and validate PDB file
        pdb_file = request.files['pdb_file']
        if pdb_file.filename == '':
            logger.warning("Empty filename for PDB file")
            return jsonify({
                'status': 'error',
                'message': 'No file selected'
            }), 400
        
        if not allowed_file(pdb_file.filename):
            logger.warning(f"Invalid file extension: {pdb_file.filename}")
            return jsonify({
                'status': 'error',
                'message': 'Invalid file type. Only .pdb files are allowed'
            }), 400
        
        # Secure the filename
        original_filename = secure_filename(pdb_file.filename)
        logger.info(f"Processing PDB file: {original_filename}")
        
        # Parse mutations list
        try:
            mutations_str = request.form['mutations']
            mutations_list = json.loads(mutations_str)
            
            if not isinstance(mutations_list, list):
                raise ValueError("Mutations must be a list")
            
            if len(mutations_list) == 0:
                raise ValueError("Mutations list cannot be empty")
            
            # Validate each mutation format
            invalid_mutations = []
            for mutation in mutations_list:
                if not isinstance(mutation, str) or not validate_mutation_format(mutation):
                    invalid_mutations.append(mutation)
            
            if invalid_mutations:
                logger.warning(f"Invalid mutation format: {invalid_mutations}")
                return jsonify({
                    'status': 'error',
                    'message': f'Invalid mutation format for: {", ".join(map(str, invalid_mutations))}. '
                               f'Expected format: [Original AA][Chain][Position][Mutant AA] (e.g., EA42G)'
                }), 400
            
            logger.info(f"Validated {len(mutations_list)} mutations: {mutations_list}")
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            return jsonify({
                'status': 'error',
                'message': f'Invalid JSON format for mutations: {str(e)}'
            }), 400
        except ValueError as e:
            logger.error(f"Validation error: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 400
        
        # Initialize FoldX runner
        try:
            foldx_runner = FoldXRunner()
        except Exception as e:
            logger.error(f"Failed to initialize FoldXRunner: {e}")
            return jsonify({
                'status': 'error',
                'message': f'FoldX initialization failed: {str(e)}'
            }), 500
        
        # Save PDB file temporarily and run FoldX
        try:
            # Read PDB file content
            pdb_content = pdb_file.read()
            
            # Run FoldX BuildModel
            logger.info("Starting FoldX BuildModel execution")
            results = foldx_runner.run_buildmodel(pdb_content, mutations_list, original_filename)
            logger.info("FoldX BuildModel completed successfully")
            
            # Prepare success response
            response = {
                'status': 'success',
                'pdb_filename': original_filename,
                'predictions': results['predictions']
            }
            
            logger.info(f"Returning {len(results['predictions'])} predictions")
            return jsonify(response), 200
            
        except Exception as e:
            logger.error(f"FoldX execution error: {e}", exc_info=True)
            return jsonify({
                'status': 'error',
                'message': f'FoldX execution failed: {str(e)}'
            }), 500
    
    except Exception as e:
        logger.error(f"Unexpected error in /predict_ddg: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'An unexpected error occurred: {str(e)}'
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify API is running.
    
    Returns:
        JSON response with service status
    """
    return jsonify({
        'status': 'healthy',
        'service': 'FoldX Mutation Prediction API',
        'version': '1.0.0'
    }), 200


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file size limit exceeded error."""
    logger.warning("Request entity too large")
    return jsonify({
        'status': 'error',
        'message': 'File size exceeds maximum allowed size (16MB)'
    }), 413


@app.errorhandler(500)
def internal_server_error(error):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {error}")
    return jsonify({
        'status': 'error',
        'message': 'An internal server error occurred'
    }), 500


if __name__ == '__main__':
    # Run Flask development server
    # For production, use a WSGI server like Gunicorn or uWSGI
    logger.info("Starting Flask development server")
    app.run(host='0.0.0.0', port=5000, debug=False)
