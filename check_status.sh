#!/bin/bash

# System Status and Quick Start Script
# Run this to see what's configured and get started quickly

set -e

echo "=========================================="
echo "  🧬 FoldX Mutation Analysis System"
echo "  Status Check & Quick Start"
echo "=========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check if venv exists
echo "1️⃣  Checking Virtual Environment..."
if [ -d "venv" ]; then
    echo -e "   ${GREEN}✅ Virtual environment exists${NC}"
    
    # Check if activated
    if [[ "$VIRTUAL_ENV" != "" ]]; then
        echo -e "   ${GREEN}✅ Virtual environment is activated${NC}"
    else
        echo -e "   ${YELLOW}⚠️  Virtual environment not activated${NC}"
        echo -e "   ${BLUE}   Run: source venv/bin/activate${NC}"
    fi
else
    echo -e "   ${RED}❌ Virtual environment not found${NC}"
    echo -e "   ${BLUE}   Run: python3 -m venv venv${NC}"
    exit 1
fi
echo ""

# Check packages
echo "2️⃣  Checking Required Packages..."
source venv/bin/activate 2>/dev/null || true

REQUIRED_PACKAGES=("flask" "dash" "dash_bio" "Bio" "plotly" "pandas")
DISPLAY_NAMES=("flask" "dash" "dash-bio" "biopython" "plotly" "pandas")
ALL_INSTALLED=true

for i in "${!REQUIRED_PACKAGES[@]}"; do
    pkg="${REQUIRED_PACKAGES[$i]}"
    display="${DISPLAY_NAMES[$i]}"
    if python -c "import $pkg" 2>/dev/null; then
        echo -e "   ${GREEN}✅ $display${NC}"
    else
        echo -e "   ${RED}❌ $display not found${NC}"
        ALL_INSTALLED=false
    fi
done

if [ "$ALL_INSTALLED" = false ]; then
    echo -e "   ${BLUE}   Run: pip install -r requirements.txt${NC}"
    exit 1
fi
echo ""

# Check .env configuration
echo "3️⃣  Checking FoldX Configuration..."
if [ -f ".env" ]; then
    echo -e "   ${GREEN}✅ .env file exists${NC}"
    
    # Load .env (only non-comment, valid variable lines)
    set -a
    source <(grep -v '^#' .env | grep '=' | grep -v ' ')
    set +a
    
    # Check FOLDX_BINARY
    if [ -n "$FOLDX_BINARY" ] && [ "$FOLDX_BINARY" != "/path/to/foldx" ]; then
        if [ -f "$FOLDX_BINARY" ] && [ -x "$FOLDX_BINARY" ]; then
            echo -e "   ${GREEN}✅ FoldX executable configured: $FOLDX_BINARY${NC}"
            
            # Test version
            VERSION=$($FOLDX_BINARY --version 2>/dev/null | head -1 || echo "Unknown")
            if [ "$VERSION" != "Unknown" ]; then
                echo -e "   ${GREEN}   Version: $VERSION${NC}"
            fi
        else
            echo -e "   ${RED}❌ FoldX binary not found at: $FOLDX_BINARY${NC}"
            echo -e "   ${BLUE}   Run: ./setup_foldx.sh${NC}"
            exit 1
        fi
    else
        echo -e "   ${YELLOW}⚠️  FoldX not configured in .env${NC}"
        echo -e "   ${BLUE}   Run: ./setup_foldx.sh${NC}"
        exit 1
    fi
    
    # Check FOLDX_ROTABASE
    if [ -n "$FOLDX_ROTABASE" ] && [ "$FOLDX_ROTABASE" != "/path/to/rotabase.txt" ]; then
        if [ -f "$FOLDX_ROTABASE" ]; then
            echo -e "   ${GREEN}✅ Rotabase configured: $FOLDX_ROTABASE${NC}"
        else
            echo -e "   ${YELLOW}⚠️  Rotabase not found (FoldX may auto-detect)${NC}"
        fi
    fi
else
    echo -e "   ${RED}❌ .env file not found${NC}"
    echo -e "   ${BLUE}   Run: ./setup_foldx.sh${NC}"
    exit 1
fi
echo ""

# Check if servers are running
echo "4️⃣  Checking Running Services..."

BACKEND_RUNNING=false
FRONTEND_RUNNING=false

if lsof -Pi :5000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo -e "   ${GREEN}✅ Backend API running on port 5000${NC}"
    BACKEND_RUNNING=true
else
    echo -e "   ${YELLOW}⚠️  Backend API not running${NC}"
fi

if lsof -Pi :8050 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo -e "   ${GREEN}✅ Frontend Dashboard running on port 8050${NC}"
    FRONTEND_RUNNING=true
else
    echo -e "   ${YELLOW}⚠️  Frontend Dashboard not running${NC}"
fi
echo ""

# Check logs
echo "5️⃣  Checking Log Files..."
if [ -d "logs" ]; then
    echo -e "   ${GREEN}✅ Logs directory exists${NC}"
    
    if [ -f "logs/backend.log" ]; then
        SIZE=$(du -h logs/backend.log | cut -f1)
        echo -e "   ${GREEN}   backend.log: $SIZE${NC}"
    fi
    
    if [ -f "logs/frontend.log" ]; then
        SIZE=$(du -h logs/frontend.log | cut -f1)
        echo -e "   ${GREEN}   frontend.log: $SIZE${NC}"
    fi
else
    echo -e "   ${YELLOW}⚠️  Logs directory will be created on first run${NC}"
fi
echo ""

# Summary and recommendations
echo "=========================================="
echo "  📊 System Status Summary"
echo "=========================================="
echo ""

if [ "$BACKEND_RUNNING" = true ] && [ "$FRONTEND_RUNNING" = true ]; then
    echo -e "${GREEN}🎉 System is RUNNING!${NC}"
    echo ""
    echo "Access Points:"
    echo "  • Dashboard: http://localhost:8050"
    echo "  • Backend API: http://localhost:5000"
    echo ""
    echo "Quick Actions:"
    echo "  • View backend logs: tail -f logs/backend.log"
    echo "  • View frontend logs: tail -f logs/frontend.log"
    echo "  • Stop servers: ./stop_servers.sh"
    echo ""
    
    # Test backend health
    if curl -s http://localhost:5000/health >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend health check passed${NC}"
    else
        echo -e "${YELLOW}⚠️  Backend health check failed${NC}"
    fi
    
elif [ "$BACKEND_RUNNING" = false ] && [ "$FRONTEND_RUNNING" = false ]; then
    echo -e "${BLUE}🚀 System is READY to start!${NC}"
    echo ""
    echo "To start the system:"
    echo -e "  ${GREEN}./start_full_stack.sh${NC}"
    echo ""
    echo "This will:"
    echo "  • Start Flask backend on port 5000"
    echo "  • Start Dash frontend on port 8050"
    echo "  • Open browser to http://localhost:8050"
    echo ""
else
    echo -e "${YELLOW}⚠️  System is PARTIALLY running${NC}"
    echo ""
    echo "Restart both services:"
    echo "  ./stop_servers.sh"
    echo "  ./start_full_stack.sh"
    echo ""
fi

echo "=========================================="
echo "  📚 Documentation"
echo "=========================================="
echo ""
echo "  • Quick Start: RUN_INSTRUCTIONS.md"
echo "  • User Guide: DASHBOARD_GUIDE.md"
echo "  • API Docs: README.md"
echo "  • Complete Overview: COMPLETE_DELIVERY.md"
echo ""

# Offer to start if not running
if [ "$BACKEND_RUNNING" = false ] && [ "$FRONTEND_RUNNING" = false ]; then
    echo "=========================================="
    read -p "Would you like to start the system now? (y/n): " -n 1 -r
    echo ""
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "Starting system..."
        ./start_full_stack.sh
    else
        echo ""
        echo "You can start the system later with: ./start_full_stack.sh"
    fi
fi
