#!/bin/bash

# ==========================================
# Stop All Servers Script
# ==========================================
# Stops both Flask backend and Dash frontend

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

echo -e "${BLUE}Stopping DNA-Protein Explorer Services...${NC}"
echo ""

# Stop processes on backend port (5000)
BACKEND_PID=$(lsof -t -i:5000 2>/dev/null)
if [ ! -z "$BACKEND_PID" ]; then
    print_info "Stopping backend (PID: $BACKEND_PID)"
    kill -15 $BACKEND_PID 2>/dev/null
    sleep 2
    
    # Force kill if still running
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill -9 $BACKEND_PID 2>/dev/null
    fi
    
    print_success "Backend stopped"
else
    print_warning "Backend not running"
fi

# Stop processes on frontend port (8050)
FRONTEND_PID=$(lsof -t -i:8050 2>/dev/null)
if [ ! -z "$FRONTEND_PID" ]; then
    print_info "Stopping frontend (PID: $FRONTEND_PID)"
    kill -15 $FRONTEND_PID 2>/dev/null
    sleep 2
    
    # Force kill if still running
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        kill -9 $FRONTEND_PID 2>/dev/null
    fi
    
    print_success "Frontend stopped"
else
    print_warning "Frontend not running"
fi

# Kill any remaining Python processes related to the project
print_info "Cleaning up any remaining processes..."
pkill -f "app.py" 2>/dev/null || true
pkill -f "dashboard.py" 2>/dev/null || true

echo ""
print_success "All services stopped"
