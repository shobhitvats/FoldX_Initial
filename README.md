# FoldX Mutation Prediction API

A production-ready Flask backend for calculating protein stability changes (ΔΔG) using FoldX. This API is designed for the Interactive Mutation Explorer dashboard at Professor Saikrishnan Kayarat's lab (IISER Pune).

## Features

- **RESTful API**: Single endpoint `/predict_ddg` for mutation analysis
- **FoldX Integration**: Automated RepairPDB and BuildModel workflow
- **Concurrent Jobs**: Thread-safe with unique temporary directories per request
- **Robust Error Handling**: Comprehensive validation and error reporting
- **Production Ready**: Docker support, logging, security best practices
- **Reusable Module**: `FoldXRunner` class for pipeline integration

## Installation

### Prerequisites

1. **Python 3.9+**
2. **FoldX**: Obtain from [FoldX Suite](https://foldxsuite.crg.eu/) (requires registration)
3. **Docker** (optional, for containerized deployment)

### Local Setup

```bash
# Clone or navigate to the project directory
cd /path/to/FoldX_Initial

# Install Python dependencies
pip install -r requirements.txt

# Set FoldX path (if not in system PATH)
export FOLDX_BINARY=/path/to/foldx
export FOLDX_ROTABASE=/path/to/rotabase

# Run the development server
python app.py
```

### Docker Setup

```bash
# 1. Place FoldX files in foldx_binary/ directory:
#    - foldx_binary/foldx (executable)
#    - foldx_binary/rotabase.txt

# 2. Uncomment FoldX COPY commands in Dockerfile

# 3. Build the Docker image
docker build -t foldx-api:latest .

# 4. Run with Docker Compose
docker-compose up -d

# Or run directly
docker run -p 5000:5000 foldx-api:latest
```

## API Usage

### Endpoint: `/predict_ddg`

**Method**: POST  
**Content-Type**: multipart/form-data

**Parameters**:
- `pdb_file`: PDB structure file (.pdb)
- `mutations`: JSON string array of mutations (e.g., `'["EA42G", "YC100A"]'`)

**Mutation Format**: `[Original AA][Chain ID][Residue Number][Mutant AA]`
- Example: `EA42G` = Glutamic acid (E) on chain A at position 42 mutated to Glycine (G)

### Example Request (cURL)

```bash
curl -X POST http://localhost:5000/predict_ddg \
  -F "pdb_file=@protein.pdb" \
  -F 'mutations=["EA42G", "YC100A", "RB55K"]'
```

### Example Request (Python)

```python
import requests

url = 'http://localhost:5000/predict_ddg'

files = {'pdb_file': open('protein.pdb', 'rb')}
data = {'mutations': '["EA42G", "YC100A"]'}

response = requests.post(url, files=files, data=data)
print(response.json())
```

### Success Response

```json
{
  "status": "success",
  "pdb_filename": "protein.pdb",
  "predictions": [
    {
      "mutation": "EA42G",
      "ddg_kcal_mol": 2.15
    },
    {
      "mutation": "YC100A",
      "ddg_kcal_mol": -0.87
    }
  ]
}
```

### Error Response

```json
{
  "status": "error",
  "message": "FoldX execution failed: Invalid PDB format"
}
```

## Using FoldXRunner Class

The core logic is encapsulated in the `FoldXRunner` class for easy integration into other pipelines:

```python
from foldx_runner import FoldXRunner

# Initialize runner
runner = FoldXRunner(foldx_path='/usr/local/bin/foldx')

# Read PDB file
with open('protein.pdb', 'rb') as f:
    pdb_content = f.read()

# Run analysis
results = runner.run_buildmodel(
    pdb_content=pdb_content,
    mutations_list=['EA42G', 'YC100A'],
    pdb_filename='protein.pdb'
)

# Access predictions
for pred in results['predictions']:
    print(f"{pred['mutation']}: {pred['ddg_kcal_mol']} kcal/mol")
```

### Convenience Function

```python
from foldx_runner import calculate_ddg

predictions = calculate_ddg('protein.pdb', ['EA42G', 'YC100A'])
```

## Configuration

Configure via environment variables:

```bash
# FoldX paths
export FOLDX_BINARY=/path/to/foldx
export FOLDX_ROTABASE=/path/to/rotabase

# Flask settings
export FLASK_ENV=production
export SECRET_KEY=your-secret-key

# Timeouts (seconds)
export REPAIR_TIMEOUT=300
export BUILD_TIMEOUT=600

# Logging
export LOG_LEVEL=INFO
export LOG_FILE=foldx_api.log
```

Or create a `.env` file:

```env
FOLDX_BINARY=/opt/foldx/foldx
FOLDX_ROTABASE=/opt/foldx/rotabase
FLASK_ENV=production
SECRET_KEY=change-me-in-production
```

## Security Considerations

### Command Injection Prevention

The code uses `subprocess.run()` with **list arguments** (not shell strings) to prevent command injection:

```python
# SECURE: List format prevents injection
cmd = [self.foldx_path, '--command=RepairPDB', f'--pdb={filename}']
subprocess.run(cmd, shell=False)

# INSECURE: String format with shell=True (NOT used in this code)
# cmd = f"{foldx_path} --command=RepairPDB --pdb={filename}"
# subprocess.run(cmd, shell=True)  # DANGEROUS!
```

### File Upload Security

- **Secure filenames**: Uses `werkzeug.secure_filename()` to sanitize filenames
- **File size limits**: Max 16MB upload size
- **Extension validation**: Only `.pdb` files accepted
- **Isolated directories**: Each request uses unique temporary directory

### Production Deployment

For production, use:
1. **Gunicorn/uWSGI**: Don't use Flask development server
2. **Reverse proxy**: Put behind Nginx/Apache
3. **HTTPS**: Use SSL/TLS certificates
4. **Rate limiting**: Implement request throttling
5. **Authentication**: Add API key or JWT authentication

## Troubleshooting

### FoldX Not Found

```
Error: FoldX executable not found at 'foldx'
```

**Solution**: Set `FOLDX_BINARY` environment variable:
```bash
export FOLDX_BINARY=/full/path/to/foldx
```

### Rotabase Error

```
Error: Could not find rotabase.txt
```

**Solution**: Set `FOLDX_ROTABASE` to rotabase directory:
```bash
export FOLDX_ROTABASE=/path/to/rotabase/directory
```

### Timeout Errors

If processing large structures:
```bash
export REPAIR_TIMEOUT=600
export BUILD_TIMEOUT=1200
```

### Permission Denied

Make FoldX executable:
```bash
chmod +x /path/to/foldx
```

## Integration Examples

### Nextflow Pipeline

```groovy
process calculate_ddg {
    container 'foldx-api:latest'
    
    input:
    path pdb_file
    val mutations
    
    output:
    path 'results.json'
    
    script:
    """
    python -c "
    from foldx_runner import calculate_ddg
    import json
    results = calculate_ddg('${pdb_file}', ${mutations})
    with open('results.json', 'w') as f:
        json.dump(results, f)
    "
    """
}
```

### CWL Workflow

```yaml
cwlVersion: v1.2
class: CommandLineTool

baseCommand: python
arguments:
  - -c
  - |
    from foldx_runner import calculate_ddg
    import sys, json
    results = calculate_ddg(sys.argv[1], json.loads(sys.argv[2]))
    print(json.dumps(results))

inputs:
  pdb_file:
    type: File
    inputBinding:
      position: 1
  mutations:
    type: string
    inputBinding:
      position: 2

outputs:
  predictions:
    type: stdout
```

## Contributing

This project is part of the bioinformatics toolkit for Professor Saikrishnan Kayarat's lab at IISER Pune.

## License

This API wrapper is provided for research purposes. FoldX itself requires a separate license from the FoldX Suite team.

## Citation

If using this tool in research, please cite:
- FoldX: Schymkowitz et al., Nucleic Acids Research, 2005
- Your lab's relevant publications on McrBC/LlaGI research

## Contact

For issues or questions regarding this API:
- Lab: Professor Saikrishnan Kayarat, IISER Pune
- Repository: [Add your repository URL]

---

**Version**: 1.0.0  
**Last Updated**: October 2025
