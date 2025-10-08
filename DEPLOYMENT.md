# Deployment Guide - FoldX Mutation Prediction API

This guide covers deploying the FoldX API in various environments for Professor Saikrishnan Kayarat's lab at IISER Pune.

---

## Table of Contents

1. [Local Development Setup](#1-local-development-setup)
2. [Docker Deployment](#2-docker-deployment)
3. [Production Deployment with Nginx](#3-production-deployment-with-nginx)
4. [Cloud Deployment (AWS/GCP)](#4-cloud-deployment)
5. [Nextflow Integration](#5-nextflow-integration)
6. [Troubleshooting](#6-troubleshooting)

---

## 1. Local Development Setup

### Prerequisites
- Python 3.9 or higher
- FoldX executable (obtain from https://foldxsuite.crg.eu/)
- Git

### Step-by-Step Installation

```bash
# 1. Clone/navigate to project directory
cd /path/to/FoldX_Initial

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure FoldX paths
export FOLDX_BINARY=/path/to/foldx
export FOLDX_ROTABASE=/path/to/rotabase

# 5. Test FoldX installation
$FOLDX_BINARY --version

# 6. Run development server
python app.py
```

### Verify Installation

```bash
# Test health endpoint
curl http://localhost:5000/health

# Expected output:
# {"status":"healthy","service":"FoldX Mutation Prediction API","version":"1.0.0"}
```

---

## 2. Docker Deployment

### Preparation

```bash
# 1. Obtain FoldX license and download executable
# Visit: https://foldxsuite.crg.eu/

# 2. Create foldx_binary directory
mkdir -p foldx_binary

# 3. Place FoldX files
cp /path/to/foldx foldx_binary/
cp /path/to/rotabase.txt foldx_binary/
chmod +x foldx_binary/foldx

# 4. Update Dockerfile (uncomment COPY commands)
# Edit Dockerfile lines:
#   COPY ./foldx_binary/foldx /opt/foldx/foldx
#   COPY ./foldx_binary/rotabase.txt /opt/foldx/rotabase/
```

### Build and Run

```bash
# Build Docker image
docker build -t foldx-api:1.0.0 .

# Run container
docker run -d \
  --name foldx-api \
  -p 5000:5000 \
  -e FOLDX_BINARY=/opt/foldx/foldx \
  -e FOLDX_ROTABASE=/opt/foldx/rotabase \
  -v $(pwd)/logs:/app/logs \
  foldx-api:1.0.0

# Check logs
docker logs -f foldx-api

# Test API
curl http://localhost:5000/health
```

### Docker Compose (Recommended)

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up -d --build
```

---

## 3. Production Deployment with Nginx

### Architecture
```
Internet → Nginx (80/443) → Gunicorn (5000) → Flask App → FoldX
```

### Step 1: Install System Dependencies

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3.9 python3-pip nginx supervisor

# CentOS/RHEL
sudo yum install -y python39 python3-pip nginx supervisor
```

### Step 2: Setup Application

```bash
# Create application directory
sudo mkdir -p /opt/foldx-api
sudo chown $USER:$USER /opt/foldx-api

# Clone/copy application
cp -r /path/to/FoldX_Initial/* /opt/foldx-api/
cd /opt/foldx-api

# Create virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup FoldX
sudo mkdir -p /opt/foldx
sudo cp foldx_binary/foldx /opt/foldx/
sudo cp foldx_binary/rotabase.txt /opt/foldx/rotabase/
sudo chmod +x /opt/foldx/foldx

# Create environment file
cat > /opt/foldx-api/.env << EOF
FOLDX_BINARY=/opt/foldx/foldx
FOLDX_ROTABASE=/opt/foldx/rotabase
FLASK_ENV=production
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
LOG_LEVEL=INFO
EOF
```

### Step 3: Configure Supervisor

```bash
# Create supervisor config
sudo nano /etc/supervisor/conf.d/foldx-api.conf
```

```ini
[program:foldx-api]
command=/opt/foldx-api/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --timeout 300 app:app
directory=/opt/foldx-api
user=www-data
autostart=true
autorestart=true
stderr_logfile=/var/log/foldx-api/error.log
stdout_logfile=/var/log/foldx-api/access.log
environment=PATH="/opt/foldx-api/venv/bin"
```

```bash
# Create log directory
sudo mkdir -p /var/log/foldx-api
sudo chown www-data:www-data /var/log/foldx-api

# Start service
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start foldx-api
```

### Step 4: Configure Nginx

```bash
# Create Nginx config
sudo nano /etc/nginx/sites-available/foldx-api
```

```nginx
server {
    listen 80;
    server_name foldx-api.iiserpune.ac.in;  # Change to your domain

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Increase timeouts for long-running FoldX jobs
        proxy_connect_timeout 600;
        proxy_send_timeout 600;
        proxy_read_timeout 600;
    }

    # Health check endpoint (no proxy timeout)
    location /health {
        proxy_pass http://127.0.0.1:5000/health;
        proxy_set_header Host $host;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/foldx-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 5: Setup SSL (Recommended)

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d foldx-api.iiserpune.ac.in

# Auto-renewal (should be automatic)
sudo certbot renew --dry-run
```

---

## 4. Cloud Deployment

### AWS EC2 Deployment

#### Launch Instance

```bash
# 1. Launch EC2 instance (Ubuntu 22.04, t2.medium or larger)
# 2. Configure Security Group:
#    - Port 22 (SSH)
#    - Port 80 (HTTP)
#    - Port 443 (HTTPS)

# 3. SSH into instance
ssh -i your-key.pem ubuntu@ec2-xx-xx-xx-xx.compute.amazonaws.com

# 4. Follow "Production Deployment with Nginx" steps above
```

#### Using Docker on EC2

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Deploy
git clone <your-repo>
cd FoldX_Initial
docker-compose up -d
```

### Google Cloud Platform (GCP)

#### Cloud Run Deployment

```bash
# 1. Build and push to Container Registry
gcloud builds submit --tag gcr.io/your-project/foldx-api

# 2. Deploy to Cloud Run
gcloud run deploy foldx-api \
  --image gcr.io/your-project/foldx-api \
  --platform managed \
  --region asia-south1 \
  --memory 4Gi \
  --timeout 900s \
  --max-instances 10 \
  --set-env-vars FOLDX_BINARY=/opt/foldx/foldx,FOLDX_ROTABASE=/opt/foldx/rotabase

# 3. Get service URL
gcloud run services describe foldx-api --region asia-south1 --format 'value(status.url)'
```

---

## 5. Nextflow Integration

### Nextflow Configuration

Create `nextflow.config`:

```groovy
process {
    container = 'foldx-api:1.0.0'
    
    withName: calculateDDG {
        memory = '4 GB'
        cpus = 2
        time = '1h'
    }
}

docker {
    enabled = true
    runOptions = '-v /opt/foldx:/opt/foldx:ro'
}
```

### Pipeline Example

Create `foldx_pipeline.nf`:

```groovy
#!/usr/bin/env nextflow

nextflow.enable.dsl=2

// Parameters
params.pdb_files = 'data/*.pdb'
params.mutations = 'data/mutations.json'
params.outdir = 'results'

// Process: Calculate ΔΔG
process calculateDDG {
    publishDir params.outdir, mode: 'copy'
    
    input:
    path pdb_file
    val mutations
    
    output:
    path "${pdb_file.baseName}_results.json"
    
    script:
    """
    python3 << EOF
from foldx_runner import calculate_ddg
import json

with open('${pdb_file}', 'rb') as f:
    pdb_content = f.read()

mutations = json.loads('${mutations}')
results = calculate_ddg('${pdb_file}', mutations)

with open('${pdb_file.baseName}_results.json', 'w') as f:
    json.dump(results, f, indent=2)
EOF
    """
}

// Workflow
workflow {
    pdb_ch = Channel.fromPath(params.pdb_files)
    mutations_ch = Channel.value(params.mutations)
    
    calculateDDG(pdb_ch, mutations_ch)
}
```

### Run Pipeline

```bash
# Run locally
nextflow run foldx_pipeline.nf --pdb_files 'proteins/*.pdb' --mutations '["EA42G", "LC100A"]'

# Run on cluster (SLURM)
nextflow run foldx_pipeline.nf -profile slurm
```

---

## 6. Troubleshooting

### Common Issues

#### Issue 1: FoldX Not Found

```bash
Error: FoldX executable not found at 'foldx'
```

**Solution**:
```bash
# Set environment variable
export FOLDX_BINARY=/full/path/to/foldx

# Make executable
chmod +x /path/to/foldx

# Test
$FOLDX_BINARY --version
```

#### Issue 2: Permission Denied

```bash
Error: Permission denied: '/tmp/foldx_job_xxx'
```

**Solution**:
```bash
# Check temp directory permissions
ls -ld /tmp
chmod 1777 /tmp  # Should be world-writable with sticky bit

# Or set custom temp directory
export TEMP_DIR=/path/to/writable/directory
```

#### Issue 3: Timeout Errors

```bash
Error: BuildModel execution timed out after 10 minutes
```

**Solution**:
```bash
# Increase timeouts
export BUILD_TIMEOUT=1200  # 20 minutes
export REPAIR_TIMEOUT=600  # 10 minutes

# Or in config.py
BUILD_TIMEOUT = 1200
```

#### Issue 4: Docker Build Fails

```bash
Error: COPY failed: file not found in build context
```

**Solution**:
```bash
# Ensure FoldX files are in foldx_binary/
ls -la foldx_binary/

# Uncomment COPY commands in Dockerfile
nano Dockerfile  # Edit COPY lines

# Rebuild
docker build --no-cache -t foldx-api:1.0.0 .
```

### Performance Optimization

#### For Large-Scale Processing

```bash
# Increase worker count
gunicorn --workers 8 --threads 2 app:app

# Use process pool for CPU-bound tasks
# (Already implemented with unique temp directories)

# Monitor resource usage
htop
docker stats
```

#### Database for Result Caching (Optional)

```python
# Add Redis for caching results
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'redis'})

@app.route('/predict_ddg', methods=['POST'])
@cache.memoize(timeout=86400)  # Cache for 24 hours
def predict_ddg():
    # ... existing code
```

---

## Monitoring & Maintenance

### Log Monitoring

```bash
# Application logs
tail -f /var/log/foldx-api/access.log
tail -f /var/log/foldx-api/error.log

# Docker logs
docker logs -f foldx-api

# Supervisor logs
sudo supervisorctl tail -f foldx-api
```

### Health Checks

```bash
# Create monitoring script
cat > /usr/local/bin/check-foldx-api << 'EOF'
#!/bin/bash
STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/health)
if [ $STATUS -ne 200 ]; then
    echo "API is down! Status: $STATUS"
    sudo supervisorctl restart foldx-api
fi
EOF

chmod +x /usr/local/bin/check-foldx-api

# Add to crontab (check every 5 minutes)
crontab -e
# Add: */5 * * * * /usr/local/bin/check-foldx-api
```

### Backup Strategy

```bash
# Backup script
cat > /usr/local/bin/backup-foldx-api << 'EOF'
#!/bin/bash
BACKUP_DIR=/backup/foldx-api
DATE=$(date +%Y%m%d)

mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/foldx-api-$DATE.tar.gz \
    /opt/foldx-api \
    /var/log/foldx-api \
    --exclude='*.pyc' \
    --exclude='__pycache__'
    
# Keep only last 7 days
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete
EOF

chmod +x /usr/local/bin/backup-foldx-api

# Schedule daily backup
crontab -e
# Add: 0 2 * * * /usr/local/bin/backup-foldx-api
```

---

## Support

For issues or questions:
- **Lab**: Professor Saikrishnan Kayarat, IISER Pune
- **Documentation**: See README.md and SECURITY_REVIEW.md
- **Logs**: Check application logs for detailed error messages

---

**Last Updated**: October 8, 2025  
**Version**: 1.0.0
