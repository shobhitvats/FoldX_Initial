# 🚀 Quick Start Instructions

## ✅ Setup Complete!

Your virtual environment is ready with all dependencies installed. Now you need to configure FoldX and start the application.

---

## 📋 Step 1: Locate or Download FoldX

### Option A: If you already have FoldX installed
```bash
# Find FoldX on your system
which foldx
# OR
find ~ -name "foldx*" -type f -executable
```

### Option B: If you need to download FoldX
1. Go to: https://foldxsuite.crg.eu/
2. Register/Login (academic license is free)
3. Download FoldX for Linux
4. Extract the archive
5. Note the path to the `foldx` executable

---

## 📋 Step 2: Configure Environment Variables

Edit the `.env` file in this directory:

```bash
# Open the .env file
nano .env
# OR
code .env
```

Update these lines with your actual paths:
```bash
FOLDX_BINARY=/full/path/to/your/foldx
FOLDX_ROTABASE=/full/path/to/your/rotabase.txt
```

**Example:**
```bash
FOLDX_BINARY=/home/vats/software/foldx/foldx_20241231
FOLDX_ROTABASE=/home/vats/software/foldx/rotabase.txt
```

**Note:** `rotabase.txt` is usually in the same directory as the FoldX executable.

---

## 📋 Step 3: Start the Full Stack Application

### Make scripts executable (first time only)
```bash
chmod +x start_full_stack.sh stop_servers.sh
```

### Start both backend and frontend
```bash
./start_full_stack.sh
```

**What happens:**
- ✅ Validates FoldX configuration
- ✅ Creates log directories
- ✅ Starts Flask backend on port 5000
- ✅ Starts Dash frontend on port 8050
- ✅ Opens browser automatically to http://localhost:8050

---

## 📋 Step 4: Use the Dashboard

1. **Upload PDB File**
   - Drag and drop or click to browse
   - File will be validated and visualized in 3D

2. **Select Mutations**
   - Dropdown will auto-populate with all residues
   - Format: "Chain-Position (AA/Name)"
   - Select original residue and mutant amino acid
   - Click "Add Mutation"

3. **Run Prediction**
   - Review your mutation list
   - Click "Predict ΔΔG"
   - Wait for results (30-60 seconds)

4. **View Results**
   - ΔΔG values with stability classification
   - 3D structure with mutated residues highlighted in RED
   - Interactive rotation/zoom

---

## 🛑 Stop the Application

```bash
./stop_servers.sh
```

This gracefully shuts down both backend and frontend servers.

---

## 📊 Check Status

### View logs
```bash
# Backend logs
tail -f logs/backend.log

# Frontend logs
tail -f logs/frontend.log
```

### Test backend health
```bash
curl http://localhost:5000/health
```

### Test frontend
```bash
curl http://localhost:8050
```

---

## 🐛 Troubleshooting

### Issue: "FoldX binary not found"
**Solution:** Edit `.env` and set correct `FOLDX_BINARY` path

### Issue: "Port already in use"
**Solution:** 
```bash
# Kill processes on ports 5000 or 8050
lsof -ti:5000 | xargs kill -9
lsof -ti:8050 | xargs kill -9
```

### Issue: "Module not found"
**Solution:**
```bash
# Activate venv and reinstall
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: Dashboard not loading
**Solution:**
1. Check backend is running: `curl http://localhost:5000/health`
2. Check frontend logs: `tail -f logs/frontend.log`
3. Restart: `./stop_servers.sh && ./start_full_stack.sh`

---

## 📁 Test with Sample Data

If you have a PDB file ready (e.g., `1abc.pdb`), you can test the API directly:

```bash
source venv/bin/activate

# Test API with curl
curl -X POST http://localhost:5000/predict_ddg \
  -F "pdb_file=@/path/to/your/file.pdb" \
  -F "mutations=EA42G,DA43K"
```

---

## 🎓 Next Steps

1. ✅ **Read the User Guide**: `DASHBOARD_GUIDE.md`
2. ✅ **Review Examples**: `example_usage.py`
3. ✅ **Check API Docs**: `README.md`
4. ✅ **Understand Architecture**: `PROJECT_SUMMARY.md`

---

## 📞 Quick Reference

| Action | Command |
|--------|---------|
| Activate venv | `source venv/bin/activate` |
| Start system | `./start_full_stack.sh` |
| Stop system | `./stop_servers.sh` |
| View logs | `tail -f logs/*.log` |
| Test API | `curl http://localhost:5000/health` |
| Access Dashboard | http://localhost:8050 |

---

## ⚠️ Important Notes

1. **FoldX License**: Ensure you have proper academic/commercial license
2. **PDB Format**: Only accepts standard PDB format files
3. **File Size**: Maximum 16MB per upload
4. **Mutations**: Format is `[Chain][Pos][AA]` (e.g., EA42G)
5. **Processing Time**: Expect 30-60 seconds for small proteins

---

**Your system is ready! Just configure FoldX paths in `.env` and run `./start_full_stack.sh`** 🎉
