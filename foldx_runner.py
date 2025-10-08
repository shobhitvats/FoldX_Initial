"""
FoldXRunner: Reusable FoldX Execution Module
=============================================
A self-contained class for executing FoldX calculations in automated pipelines.

This module encapsulates all FoldX workflow logic (directory management, file I/O,
subprocess execution, output parsing) into a reusable component that can be 
integrated into various bioinformatics workflows (Flask APIs, Nextflow, CWL, etc.).

Key Features:
- Thread-safe temporary directory management
- Secure subprocess execution with proper escaping
- Robust output parsing with error handling
- Automatic cleanup on success or failure

Usage Example:
    from foldx_runner import FoldXRunner
    
    runner = FoldXRunner(foldx_path='/usr/local/bin/foldx')
    results = runner.run_buildmodel(pdb_content, ['EA42G', 'YC100A'], 'protein.pdb')
    print(results['predictions'])

Author: Bioinformatics Toolkit
Date: October 2025
"""

import os
import sys
import uuid
import shutil
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class FoldXRunnerError(Exception):
    """Custom exception for FoldX execution errors."""
    pass


class FoldXRunner:
    """
    A reusable class for executing FoldX BuildModel calculations.
    
    This class handles the complete FoldX workflow:
    1. Creates unique temporary working directories
    2. Writes PDB files and mutation lists
    3. Executes RepairPDB and BuildModel commands
    4. Parses output files for ΔΔG values
    5. Cleans up temporary files
    
    Attributes:
        foldx_path (str): Path to FoldX executable
        rotabase_path (str): Path to FoldX rotabase directory
    """
    
    def __init__(self, foldx_path: Optional[str] = None, rotabase_path: Optional[str] = None):
        """
        Initialize FoldXRunner with configurable paths.
        
        Args:
            foldx_path: Path to FoldX executable (defaults to FOLDX_BINARY env var or 'foldx')
            rotabase_path: Path to rotabase directory (defaults to FOLDX_ROTABASE env var)
            
        Raises:
            FoldXRunnerError: If FoldX executable is not found or not executable
        """
        # Configure FoldX executable path
        self.foldx_path = foldx_path or os.environ.get('FOLDX_BINARY', 'foldx')
        logger.info(f"FoldX executable path: {self.foldx_path}")
        
        # Configure rotabase path (optional, FoldX may use default location)
        self.rotabase_path = rotabase_path or os.environ.get('FOLDX_ROTABASE')
        if self.rotabase_path:
            logger.info(f"FoldX rotabase path: {self.rotabase_path}")
        
        # Validate FoldX executable exists and is executable
        self._validate_foldx_installation()
    
    def _validate_foldx_installation(self):
        """
        Verify that FoldX is properly installed and accessible.
        
        Raises:
            FoldXRunnerError: If FoldX is not found or not executable
        """
        try:
            # Try to get FoldX version
            result = subprocess.run(
                [self.foldx_path, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            logger.info(f"FoldX validation: {result.stdout.strip() if result.stdout else 'OK'}")
        except FileNotFoundError:
            raise FoldXRunnerError(
                f"FoldX executable not found at '{self.foldx_path}'. "
                f"Please set FOLDX_BINARY environment variable or provide foldx_path parameter."
            )
        except subprocess.TimeoutExpired:
            logger.warning("FoldX version check timed out, but executable exists")
        except Exception as e:
            raise FoldXRunnerError(f"FoldX validation failed: {str(e)}")
    
    def run_buildmodel(
        self, 
        pdb_content: bytes, 
        mutations_list: List[str], 
        pdb_filename: str
    ) -> Dict[str, Any]:
        """
        Execute complete FoldX workflow: RepairPDB + BuildModel.
        
        This is the main public method for running FoldX calculations. It handles
        all aspects of the workflow in a thread-safe manner with proper cleanup.
        
        Args:
            pdb_content: Raw bytes of the PDB file
            mutations_list: List of mutations in FoldX format (e.g., ['EA42G', 'YC100A'])
            pdb_filename: Original filename (used for logging and identification)
        
        Returns:
            Dictionary containing:
                - predictions: List of dicts with 'mutation' and 'ddg_kcal_mol'
                - pdb_filename: Original PDB filename
                - temp_dir: Path to temporary directory (for debugging)
        
        Raises:
            FoldXRunnerError: If any step of the workflow fails
        """
        temp_dir = None
        
        try:
            # Step 1: Create unique temporary directory
            temp_dir = self._create_temp_directory()
            logger.info(f"Created temporary directory: {temp_dir}")
            
            # Step 2: Write PDB file
            pdb_path = self._write_pdb_file(temp_dir, pdb_content, pdb_filename)
            logger.info(f"Wrote PDB file: {pdb_path}")
            
            # Step 3: Write individual_list.txt for mutations
            mutations_file = self._write_mutations_file(temp_dir, mutations_list)
            logger.info(f"Wrote mutations file with {len(mutations_list)} mutations")
            
            # Step 4: Run RepairPDB
            repaired_pdb = self._run_repair_pdb(temp_dir, pdb_path)
            logger.info(f"Repaired PDB created: {repaired_pdb}")
            
            # Step 5: Run BuildModel
            self._run_build_model(temp_dir, repaired_pdb, mutations_file)
            logger.info("BuildModel execution completed")
            
            # Step 6: Parse output and extract ΔΔG values
            repaired_pdb_base = os.path.splitext(os.path.basename(repaired_pdb))[0]
            predictions = self._parse_foldx_output(temp_dir, mutations_list, repaired_pdb_base)
            logger.info(f"Parsed {len(predictions)} predictions")
            
            # Step 7: Return results
            return {
                'predictions': predictions,
                'pdb_filename': pdb_filename,
                'temp_dir': temp_dir
            }
        
        except Exception as e:
            logger.error(f"FoldX workflow failed: {e}", exc_info=True)
            raise FoldXRunnerError(f"FoldX workflow error: {str(e)}")
        
        finally:
            # Step 8: Cleanup temporary directory
            if temp_dir:
                self._cleanup_temp_directory(temp_dir)
    
    def _create_temp_directory(self) -> str:
        """
        Create a unique temporary directory for this FoldX job.
        
        Returns:
            Absolute path to the temporary directory
        """
        # Use UUID to ensure uniqueness for concurrent requests
        unique_id = uuid.uuid4().hex
        temp_base = tempfile.gettempdir()
        temp_dir = os.path.join(temp_base, f'foldx_job_{unique_id}')
        os.makedirs(temp_dir, exist_ok=True)
        return temp_dir
    
    def _write_pdb_file(self, temp_dir: str, pdb_content: bytes, filename: str) -> str:
        """
        Write PDB content to a file in the temporary directory.
        
        Args:
            temp_dir: Temporary directory path
            pdb_content: Raw PDB file content
            filename: Desired filename
        
        Returns:
            Absolute path to the written PDB file
        """
        pdb_path = os.path.join(temp_dir, filename)
        
        try:
            with open(pdb_path, 'wb') as f:
                f.write(pdb_content)
            return pdb_path
        except IOError as e:
            raise FoldXRunnerError(f"Failed to write PDB file: {str(e)}")
    
    def _write_mutations_file(self, temp_dir: str, mutations_list: List[str]) -> str:
        """
        Generate the individual_list.txt file required by FoldX BuildModel.
        
        FoldX expects mutations in format: OriginalAA ChainID ResidueNumber MutantAA;
        Example: EA42G becomes "EA42G;" in individual_list.txt
        
        Args:
            temp_dir: Temporary directory path
            mutations_list: List of mutations (e.g., ['EA42G', 'YC100A'])
        
        Returns:
            Absolute path to the mutations file
        """
        mutations_file = os.path.join(temp_dir, 'individual_list.txt')
        
        try:
            with open(mutations_file, 'w') as f:
                for mutation in mutations_list:
                    # FoldX format: each mutation ends with semicolon, each on new line
                    f.write(f"{mutation};\n")
            return mutations_file
        except IOError as e:
            raise FoldXRunnerError(f"Failed to write mutations file: {str(e)}")
    
    def _run_repair_pdb(self, temp_dir: str, pdb_path: str) -> str:
        """
        Execute FoldX RepairPDB command to fix and optimize the input structure.
        
        RepairPDB is essential before BuildModel as it:
        - Fixes common PDB format issues
        - Optimizes side-chain conformations
        - Ensures consistent structure quality
        
        Args:
            temp_dir: Working directory for FoldX
            pdb_path: Path to input PDB file
        
        Returns:
            Path to the repaired PDB file
        
        Raises:
            FoldXRunnerError: If RepairPDB fails
        """
        pdb_basename = os.path.basename(pdb_path)
        pdb_name_without_ext = os.path.splitext(pdb_basename)[0]
        
        # Construct FoldX RepairPDB command
        # Using list format for subprocess.run to prevent injection attacks
        cmd = [
            self.foldx_path,
            '--command=RepairPDB',
            f'--pdb={pdb_basename}'
        ]
        
        # Add rotabase path if configured
        if self.rotabase_path:
            cmd.append(f'--rotabaseLocation={self.rotabase_path}')
        
        logger.info(f"Executing RepairPDB: {' '.join(cmd)}")
        
        try:
            # Execute RepairPDB
            result = subprocess.run(
                cmd,
                cwd=temp_dir,
                capture_output=True,
                text=True,
                timeout=1200,  # 20 minute timeout for large proteins
                check=True
            )
            
            # Log FoldX output
            if result.stdout:
                logger.debug(f"RepairPDB stdout: {result.stdout}")
            if result.stderr:
                logger.debug(f"RepairPDB stderr: {result.stderr}")
            
            # FoldX creates <pdbname>_Repair.pdb file (e.g., 1TUP_Repair.pdb)
            repaired_pdb = os.path.join(temp_dir, f'{pdb_name_without_ext}_Repair.pdb')
            
            if not os.path.exists(repaired_pdb):
                raise FoldXRunnerError(
                    f"RepairPDB did not produce expected output file: {repaired_pdb}"
                )
            
            return repaired_pdb
            
        except subprocess.CalledProcessError as e:
            logger.error(f"RepairPDB failed with return code {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            raise FoldXRunnerError(f"RepairPDB execution failed: {e.stderr}")
        except subprocess.TimeoutExpired:
            raise FoldXRunnerError("RepairPDB execution timed out after 20 minutes")
        except Exception as e:
            raise FoldXRunnerError(f"RepairPDB execution error: {str(e)}")
    
    def _run_build_model(self, temp_dir: str, repaired_pdb: str, mutations_file: str):
        """
        Execute FoldX BuildModel command to introduce mutations and calculate ΔΔG.
        
        BuildModel:
        - Introduces specified mutations
        - Optimizes mutant structure
        - Calculates energy differences
        - Produces Average_BuildModel.fxout with results
        
        Args:
            temp_dir: Working directory for FoldX
            repaired_pdb: Path to repaired PDB file
            mutations_file: Path to individual_list.txt
        
        Raises:
            FoldXRunnerError: If BuildModel fails
        """
        repaired_basename = os.path.basename(repaired_pdb)
        
        # Construct FoldX BuildModel command
        cmd = [
            self.foldx_path,
            '--command=BuildModel',
            f'--pdb={repaired_basename}',
            '--mutant-file=individual_list.txt'
        ]
        
        # Add rotabase path if configured
        if self.rotabase_path:
            cmd.append(f'--rotabaseLocation={self.rotabase_path}')
        
        logger.info(f"Executing BuildModel: {' '.join(cmd)}")
        
        try:
            # Execute BuildModel
            result = subprocess.run(
                cmd,
                cwd=temp_dir,
                capture_output=True,
                text=True,
                timeout=1800,  # 30 minute timeout for large proteins
                check=True
            )
            
            # Log FoldX output
            if result.stdout:
                logger.debug(f"BuildModel stdout: {result.stdout}")
            if result.stderr:
                logger.debug(f"BuildModel stderr: {result.stderr}")
            
            # Verify output file was created
            output_file = os.path.join(temp_dir, 'Average_1TUP_Repair.fxout')
            if not os.path.exists(output_file):
                # Try alternative output locations
                possible_outputs = [
                    os.path.join(temp_dir, 'Dif_1TUP_Repair.fxout'),
                    os.path.join(temp_dir, 'Raw_1TUP_Repair.fxout'),
                    os.path.join(temp_dir, 'Average_BuildModel.fxout'),
                    os.path.join(temp_dir, 'Dif_BuildModel.fxout'),
                    os.path.join(temp_dir, 'Raw_BuildModel.fxout')
                ]
                
                for alt_output in possible_outputs:
                    if os.path.exists(alt_output):
                        logger.warning(f"Using alternative output file: {alt_output}")
                        output_file = alt_output
                        break
                else:
                    # List all files in temp directory for debugging
                    all_files = os.listdir(temp_dir)
                    logger.error(f"Files in temp directory: {all_files}")
                    logger.error(f"FoldX stdout: {result.stdout[:500]}")
                    raise FoldXRunnerError(
                        f"BuildModel did not produce expected output file. Files present: {all_files}"
                    )
            
        except subprocess.CalledProcessError as e:
            logger.error(f"BuildModel failed with return code {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            raise FoldXRunnerError(f"BuildModel execution failed: {e.stderr}")
        except subprocess.TimeoutExpired:
            raise FoldXRunnerError("BuildModel execution timed out after 30 minutes")
        except Exception as e:
            raise FoldXRunnerError(f"BuildModel execution error: {str(e)}")
    
    def _parse_foldx_output(self, temp_dir: str, mutations_list: List[str], pdb_basename: str = None) -> List[Dict[str, Any]]:
        """
        Parse FoldX output file to extract ΔΔG values for each mutation.
        
        FoldX output format (Average_<pdbname>.fxout):
        - Tab-delimited file
        - First line is header
        - Columns include: Pdb, total energy, etc.
        - ΔΔG is typically in a column labeled 'total energy' or 'Stability'
        
        This method implements robust parsing that:
        - Handles missing output files gracefully
        - Supports multiple output file formats
        - Validates data types
        - Returns None for failed mutations
        
        Args:
            temp_dir: Directory containing FoldX output
            mutations_list: Original list of mutations (for ordering)
            pdb_basename: Base name of the repaired PDB file (without extension)
        
        Returns:
            List of dicts: [{'mutation': 'EA42G', 'ddg_kcal_mol': 2.15}, ...]
        """
        # Try to find the output file with PDB-specific name first
        output_file = None
        if pdb_basename:
            output_file = os.path.join(temp_dir, f'Average_{pdb_basename}.fxout')
        
        # Try alternative output files if primary not found
        if not output_file or not os.path.exists(output_file):
            alternatives = [
                f'Dif_{pdb_basename}.fxout' if pdb_basename else None,
                f'Raw_{pdb_basename}.fxout' if pdb_basename else None,
                'Average_BuildModel.fxout',
                'Dif_BuildModel.fxout',
                'Raw_BuildModel.fxout'
            ]
            for alt in alternatives:
                if alt:
                    alt_path = os.path.join(temp_dir, alt)
                    if os.path.exists(alt_path):
                        output_file = alt_path
                        logger.info(f"Using alternative output file: {alt}")
                        break
            else:
                # List all files for debugging
                all_files = os.listdir(temp_dir)
                logger.error(f"Available files in temp directory: {all_files}")
                raise FoldXRunnerError(f"No FoldX output file found. Files present: {all_files}")
        
        try:
            with open(output_file, 'r') as f:
                lines = f.readlines()
            
            logger.info(f"Reading FoldX output file: {output_file}")
            logger.info(f"Total lines in output: {len(lines)}")
            
            if len(lines) < 2:
                logger.error(f"Output file content: {''.join(lines[:10])}")
                raise FoldXRunnerError("FoldX output file is empty or incomplete")
            
            # Log first few lines for debugging
            logger.debug(f"First 10 lines of output:\n{''.join(lines[:10])}")
            
            # Parse header to find energy column
            # FoldX 5 has a multi-line header with banner, then the actual column header
            # The column header line starts with "Pdb\t" and contains column names
            header_line_idx = None
            for idx, line in enumerate(lines):
                if line.strip().startswith('Pdb\t') or '\ttotal energy\t' in line:
                    header_line_idx = idx
                    logger.info(f"Found header line at index {idx}")
                    break
            
            if header_line_idx is None:
                logger.error("Could not find header line starting with 'Pdb\\t'")
                logger.error(f"First 10 lines: {''.join(lines[:10])}")
                raise FoldXRunnerError("Could not find data header in FoldX output file")
            
            header = lines[header_line_idx].strip().split('\t')
            logger.info(f"FoldX output header (line {header_line_idx}): {header[:5]}... ({len(header)} columns total)")
            logger.info(f"Number of columns: {len(header)}")
            
            # Find the column index for total energy (ΔΔG)
            # FoldX uses different column names in different versions
            energy_col_names = ['total energy', 'Stability', 'DG']
            energy_col_idx = None
            
            for col_name in energy_col_names:
                try:
                    energy_col_idx = header.index(col_name)
                    logger.info(f"Found energy column: '{col_name}' at index {energy_col_idx}")
                    break
                except ValueError:
                    continue
            
            if energy_col_idx is None:
                # Fallback: try to find any column with 'energy' or 'stability' in name
                for idx, col in enumerate(header):
                    if 'energy' in col.lower() or 'stability' in col.lower():
                        energy_col_idx = idx
                        logger.warning(f"Using fallback energy column: '{col}' at index {idx}")
                        break
                
                if energy_col_idx is None:
                    # Log full file content for debugging
                    logger.error(f"Full file content (first 20 lines):")
                    for idx, line in enumerate(lines[:20]):
                        logger.error(f"Line {idx}: {repr(line)}")
                    raise FoldXRunnerError(
                        f"Could not find energy column in FoldX output. Available columns: {header}. "
                        f"Searched for: {energy_col_names}. Check logs for full file content."
                    )
            
            # Parse data lines
            predictions = []
            for i, mutation in enumerate(mutations_list):
                # FoldX output lines start after the header line
                # Each mutation gets one line
                line_idx = header_line_idx + 1 + i
                
                logger.debug(f"Processing mutation {mutation} from line {line_idx}")
                
                if line_idx >= len(lines):
                    logger.warning(f"No output line for mutation {mutation} (line {line_idx} >= {len(lines)})")
                    predictions.append({
                        'mutation': mutation,
                        'ddg_kcal_mol': None,
                        'error': 'No output produced by FoldX'
                    })
                    continue
                
                try:
                    data = lines[line_idx].strip().split('\t')
                    logger.debug(f"Data line {line_idx}: {data}")
                    
                    if len(data) <= energy_col_idx:
                        logger.warning(f"Incomplete data for mutation {mutation}: expected {energy_col_idx+1} columns, got {len(data)}")
                        predictions.append({
                            'mutation': mutation,
                            'ddg_kcal_mol': None,
                            'error': 'Incomplete output data'
                        })
                        continue
                    
                    # Extract ΔΔG value
                    ddg_str = data[energy_col_idx].strip()
                    logger.debug(f"Extracted ΔΔG string for {mutation}: '{ddg_str}'")
                    
                    try:
                        ddg_value = float(ddg_str)
                        predictions.append({
                            'mutation': mutation,
                            'ddg_kcal_mol': round(ddg_value, 3)
                        })
                    except ValueError:
                        logger.warning(f"Invalid ΔΔG value for mutation {mutation}: '{ddg_str}'")
                        predictions.append({
                            'mutation': mutation,
                            'ddg_kcal_mol': None,
                            'error': f'Invalid ΔΔG value: {ddg_str}'
                        })
                
                except Exception as e:
                    logger.error(f"Error parsing output for mutation {mutation}: {e}")
                    predictions.append({
                        'mutation': mutation,
                        'ddg_kcal_mol': None,
                        'error': str(e)
                    })
            
            return predictions
        
        except IOError as e:
            raise FoldXRunnerError(f"Failed to read FoldX output file: {str(e)}")
        except Exception as e:
            raise FoldXRunnerError(f"Error parsing FoldX output: {str(e)}")
    
    def _cleanup_temp_directory(self, temp_dir: str):
        """
        Remove temporary directory and all its contents.
        
        This method is called in the finally block to ensure cleanup
        happens even if errors occur during processing.
        
        Args:
            temp_dir: Path to temporary directory to remove
        """
        try:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
                logger.info(f"Cleaned up temporary directory: {temp_dir}")
        except Exception as e:
            logger.error(f"Failed to cleanup temporary directory {temp_dir}: {e}")
            # Don't raise exception from cleanup to avoid masking original errors


# Convenience function for simple use cases
def calculate_ddg(pdb_path: str, mutations: List[str]) -> List[Dict[str, Any]]:
    """
    Convenience function for calculating ΔΔG values from a PDB file.
    
    Args:
        pdb_path: Path to PDB file
        mutations: List of mutations (e.g., ['EA42G', 'YC100A'])
    
    Returns:
        List of prediction dictionaries
    
    Example:
        results = calculate_ddg('protein.pdb', ['EA42G', 'YC100A'])
        for pred in results:
            print(f"{pred['mutation']}: {pred['ddg_kcal_mol']} kcal/mol")
    """
    runner = FoldXRunner()
    
    with open(pdb_path, 'rb') as f:
        pdb_content = f.read()
    
    pdb_filename = os.path.basename(pdb_path)
    results = runner.run_buildmodel(pdb_content, mutations, pdb_filename)
    
    return results['predictions']
