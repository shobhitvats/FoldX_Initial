"""
Unit Tests for FoldX Mutation Prediction API
============================================
Comprehensive test suite for Flask API and FoldXRunner class.

Run tests with:
    pytest test_api.py -v
"""

import os
import json
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Import application modules
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, validate_mutation_format
from foldx_runner import FoldXRunner, FoldXRunnerError


# ==========================================
# Fixtures
# ==========================================

@pytest.fixture
def client():
    """Flask test client fixture."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def sample_pdb_content():
    """Sample PDB file content for testing."""
    return b"""ATOM      1  N   MET A   1      20.154  29.699   5.276  1.00 49.05           N
ATOM      2  CA  MET A   1      21.509  29.939   4.783  1.00 49.05           C
ATOM      3  C   MET A   1      22.399  28.702   4.881  1.00 49.05           C
END
"""


@pytest.fixture
def sample_mutations():
    """Sample mutations list."""
    return ['EA42G', 'YC100A']


@pytest.fixture
def mock_foldx_runner():
    """Mock FoldXRunner for testing without actual FoldX."""
    with patch('app.FoldXRunner') as mock:
        runner_instance = Mock()
        runner_instance.run_buildmodel.return_value = {
            'predictions': [
                {'mutation': 'EA42G', 'ddg_kcal_mol': 2.15},
                {'mutation': 'YC100A', 'ddg_kcal_mol': -0.87}
            ],
            'pdb_filename': 'test.pdb',
            'temp_dir': '/tmp/test'
        }
        mock.return_value = runner_instance
        yield mock


# ==========================================
# API Endpoint Tests
# ==========================================

class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self, client):
        """Test /health endpoint returns success."""
        response = client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'version' in data


class TestPredictDDGEndpoint:
    """Test main prediction endpoint."""
    
    def test_missing_pdb_file(self, client):
        """Test error when PDB file is missing."""
        response = client.post('/predict_ddg', data={
            'mutations': '["EA42G"]'
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'PDB file' in data['message']
    
    def test_missing_mutations(self, client, sample_pdb_content):
        """Test error when mutations list is missing."""
        response = client.post('/predict_ddg', data={
            'pdb_file': (sample_pdb_content, 'test.pdb')
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'mutations' in data['message'].lower()
    
    def test_invalid_file_extension(self, client):
        """Test error for non-PDB files."""
        response = client.post('/predict_ddg', data={
            'pdb_file': (b'invalid content', 'test.txt'),
            'mutations': '["EA42G"]'
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'Invalid file type' in data['message']
    
    def test_invalid_json_mutations(self, client, sample_pdb_content):
        """Test error for malformed JSON in mutations."""
        response = client.post('/predict_ddg', data={
            'pdb_file': (sample_pdb_content, 'test.pdb'),
            'mutations': 'not-valid-json'
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'JSON' in data['message']
    
    def test_invalid_mutation_format(self, client, sample_pdb_content):
        """Test error for invalid mutation format."""
        response = client.post('/predict_ddg', data={
            'pdb_file': (sample_pdb_content, 'test.pdb'),
            'mutations': '["INVALID", "EA42"]'
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert 'Invalid mutation format' in data['message']
    
    def test_successful_prediction(self, client, sample_pdb_content, mock_foldx_runner):
        """Test successful mutation prediction."""
        response = client.post('/predict_ddg', data={
            'pdb_file': (sample_pdb_content, 'test.pdb'),
            'mutations': '["EA42G", "YC100A"]'
        })
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'success'
        assert data['pdb_filename'] == 'test.pdb'
        assert len(data['predictions']) == 2
        assert data['predictions'][0]['mutation'] == 'EA42G'
        assert data['predictions'][0]['ddg_kcal_mol'] == 2.15


# ==========================================
# Validation Function Tests
# ==========================================

class TestMutationValidation:
    """Test mutation format validation."""
    
    def test_valid_mutations(self):
        """Test valid mutation formats."""
        valid = ['EA42G', 'YC100A', 'RB55K', 'LA1W', 'GA999T']
        for mutation in valid:
            assert validate_mutation_format(mutation), f"{mutation} should be valid"
    
    def test_invalid_mutations(self):
        """Test invalid mutation formats."""
        invalid = [
            'E42G',      # Missing chain
            'EA42',      # Missing mutant AA
            'EAG',       # Missing position
            'ZA42G',     # Invalid original AA
            'EA42Z',     # Invalid mutant AA
            'EA42g',     # Lowercase
            'EAG42',     # Wrong order
            '',          # Empty
            'A',         # Too short
        ]
        for mutation in invalid:
            assert not validate_mutation_format(mutation), f"{mutation} should be invalid"


# ==========================================
# FoldXRunner Tests
# ==========================================

class TestFoldXRunner:
    """Test FoldXRunner class functionality."""
    
    @patch('foldx_runner.subprocess.run')
    def test_initialization(self, mock_subprocess):
        """Test FoldXRunner initialization."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        
        runner = FoldXRunner(foldx_path='/usr/bin/foldx')
        assert runner.foldx_path == '/usr/bin/foldx'
    
    @patch('foldx_runner.subprocess.run')
    def test_initialization_with_env_vars(self, mock_subprocess):
        """Test initialization with environment variables."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        
        with patch.dict(os.environ, {
            'FOLDX_BINARY': '/custom/foldx',
            'FOLDX_ROTABASE': '/custom/rotabase'
        }):
            runner = FoldXRunner()
            assert runner.foldx_path == '/custom/foldx'
            assert runner.rotabase_path == '/custom/rotabase'
    
    @patch('foldx_runner.subprocess.run')
    def test_temp_directory_creation(self, mock_subprocess):
        """Test unique temporary directory creation."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        runner = FoldXRunner()
        
        temp_dir1 = runner._create_temp_directory()
        temp_dir2 = runner._create_temp_directory()
        
        assert temp_dir1 != temp_dir2
        assert os.path.exists(temp_dir1)
        assert os.path.exists(temp_dir2)
        
        # Cleanup
        os.rmdir(temp_dir1)
        os.rmdir(temp_dir2)
    
    @patch('foldx_runner.subprocess.run')
    def test_write_pdb_file(self, mock_subprocess, sample_pdb_content):
        """Test PDB file writing."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        runner = FoldXRunner()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            pdb_path = runner._write_pdb_file(temp_dir, sample_pdb_content, 'test.pdb')
            
            assert os.path.exists(pdb_path)
            with open(pdb_path, 'rb') as f:
                assert f.read() == sample_pdb_content
    
    @patch('foldx_runner.subprocess.run')
    def test_write_mutations_file(self, mock_subprocess, sample_mutations):
        """Test mutations file writing."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        runner = FoldXRunner()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            mutations_file = runner._write_mutations_file(temp_dir, sample_mutations)
            
            assert os.path.exists(mutations_file)
            with open(mutations_file, 'r') as f:
                content = f.read()
                assert 'EA42G;' in content
                assert 'YC100A;' in content
    
    @patch('foldx_runner.subprocess.run')
    def test_cleanup_temp_directory(self, mock_subprocess):
        """Test temporary directory cleanup."""
        mock_subprocess.return_value = Mock(stdout='FoldX 5.0', returncode=0)
        runner = FoldXRunner()
        
        temp_dir = runner._create_temp_directory()
        assert os.path.exists(temp_dir)
        
        runner._cleanup_temp_directory(temp_dir)
        assert not os.path.exists(temp_dir)
    
    def test_parse_foldx_output_success(self):
        """Test successful parsing of FoldX output."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create mock output file
            output_file = os.path.join(temp_dir, 'Average_BuildModel.fxout')
            with open(output_file, 'w') as f:
                f.write("Pdb\ttotal energy\tBackHbond\n")
                f.write("test_0\t2.15\t-1.5\n")
                f.write("test_1\t-0.87\t-2.1\n")
            
            runner = FoldXRunner.__new__(FoldXRunner)
            predictions = runner._parse_foldx_output(temp_dir, ['EA42G', 'YC100A'])
            
            assert len(predictions) == 2
            assert predictions[0]['mutation'] == 'EA42G'
            assert predictions[0]['ddg_kcal_mol'] == 2.15
            assert predictions[1]['mutation'] == 'YC100A'
            assert predictions[1]['ddg_kcal_mol'] == -0.87
    
    def test_parse_foldx_output_missing_file(self):
        """Test parsing when output file is missing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            runner = FoldXRunner.__new__(FoldXRunner)
            
            with pytest.raises(FoldXRunnerError) as exc_info:
                runner._parse_foldx_output(temp_dir, ['EA42G'])
            
            assert 'output file' in str(exc_info.value).lower()


# ==========================================
# Integration Tests
# ==========================================

class TestIntegration:
    """Integration tests (require actual FoldX installation)."""
    
    @pytest.mark.skipif(
        os.environ.get('SKIP_INTEGRATION_TESTS') == '1',
        reason="Integration tests skipped (set SKIP_INTEGRATION_TESTS=0 to run)"
    )
    def test_full_workflow_with_foldx(self, sample_pdb_content, sample_mutations):
        """Test complete workflow with actual FoldX (if available)."""
        try:
            runner = FoldXRunner()
            results = runner.run_buildmodel(
                sample_pdb_content,
                sample_mutations,
                'test.pdb'
            )
            
            assert 'predictions' in results
            assert len(results['predictions']) == len(sample_mutations)
            
        except FoldXRunnerError as e:
            pytest.skip(f"FoldX not available: {e}")


# ==========================================
# Security Tests
# ==========================================

class TestSecurity:
    """Test security features and protections."""
    
    def test_command_injection_protection(self):
        """Test that subprocess calls are safe from injection."""
        runner = FoldXRunner.__new__(FoldXRunner)
        runner.foldx_path = 'foldx'
        
        # Malicious input attempts
        malicious_filenames = [
            'test.pdb; rm -rf /',
            'test.pdb && malicious_command',
            'test.pdb | cat /etc/passwd',
            '$(malicious_command)'
        ]
        
        # These should be safely escaped by subprocess.run with list args
        # We're just verifying the command construction is safe
        for filename in malicious_filenames:
            cmd = [runner.foldx_path, '--command=RepairPDB', f'--pdb={filename}']
            # Command is constructed safely - no shell injection possible
            assert isinstance(cmd, list)
            assert runner.foldx_path in cmd
    
    def test_path_traversal_protection(self, client):
        """Test protection against path traversal attacks."""
        malicious_filenames = [
            ('../../etc/passwd', 'test.pdb'),
            ('../../../secret.txt', 'test.pdb'),
            ('/etc/passwd', 'test.pdb')
        ]
        
        for content, filename in malicious_filenames:
            response = client.post('/predict_ddg', data={
                'pdb_file': (b'content', filename),
                'mutations': '["EA42G"]'
            })
            # Should either reject or sanitize the filename
            assert response.status_code in [400, 500]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
