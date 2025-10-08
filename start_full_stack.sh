#!/bin/bash

# ==========================================
# Full Stack Startup Script
# ==========================================
# Starts both Flask backend and Dash frontend
# for the DNA-Protein Interaction Explorer

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PORT=5000
FRONTEND_PORT=8050
LOG_DIR="logs"

# Functions
print_header() {
    echo -e "${CYAN}================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

# Check if port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        return 0  # Port is in use
    else
        return 1  # Port is free
    fi
}

# Kill process on port
kill_port() {
    local port=$1
    local pid=$(lsof -t -i:$port 2>/dev/null)
    
    if [ ! -z "$pid" ]; then
        print_warning "Killing existing process on port $port (PID: $pid)"
        kill -9 $pid 2>/dev/null || true
        sleep 1
    fi
}

# Check Python and dependencies
check_environment() {
    print_info "Checking environment..."
    
    # Load .env file if it exists
    if [ -f ".env" ]; then
        print_info "Loading configuration from .env..."
        set -a
        source <(grep -v '^#' .env | grep '=' | grep -v ' ')
        set +a
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found"
        return 1
    fi
    
    # Check virtual environment
    if [ ! -d "venv" ]; then
        print_warning "Virtual environment not found, creating..."
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Check required packages
    print_info "Checking dependencies..."
    
    local missing=0
    
    # Check Flask
    if ! python -c "import flask" 2>/dev/null; then
        print_warning "Flask not installed"
        missing=1
    fi
    
    # Check Dash
    if ! python -c "import dash" 2>/dev/null; then
        print_warning "Dash not installed"
        missing=1
    fi
    
    if [ $missing -eq 1 ]; then
        print_info "Installing missing dependencies..."
        pip install -q -r requirements.txt
        print_success "Dependencies installed"
    else
        print_success "All dependencies installed"
    fi
    
    return 0
}

# Check FoldX
check_foldx() {
    print_info "Checking FoldX configuration..."
    
    if [ -z "$FOLDX_BINARY" ]; then
        print_warning "FOLDX_BINARY not set"
        print_info "Set it with: export FOLDX_BINARY=/path/to/foldx"
        
        # Try to find foldx in common locations
        for loc in "/usr/local/bin/foldx" "/opt/foldx/foldx" "./foldx_binary/foldx"; do
            if [ -f "$loc" ] && [ -x "$loc" ]; then
                print_info "Found FoldX at: $loc"
                export FOLDX_BINARY=$loc
                break
            fi
        done
    fi
    
    if [ ! -z "$FOLDX_BINARY" ] && [ -f "$FOLDX_BINARY" ]; then
        print_success "FoldX configured: $FOLDX_BINARY"
        return 0
    else
        print_warning "FoldX not found - mutations will fail"
        return 1
    fi
}

# Create log directory
setup_logs() {
    mkdir -p "$LOG_DIR"
    print_success "Log directory ready: $LOG_DIR"
}

# Start Flask backend
start_backend() {
    print_header "Starting Flask Backend API"
    
    # Check if already running
    if check_port $BACKEND_PORT; then
        print_warning "Port $BACKEND_PORT already in use"
        read -p "Kill existing process and restart? [y/N] " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            kill_port $BACKEND_PORT
        else
            print_info "Using existing backend on port $BACKEND_PORT"
            return 0
        fi
    fi
    
    # Start backend in background
    print_info "Starting backend on port $BACKEND_PORT..."
    
    python app.py > "$LOG_DIR/backend.log" 2>&1 &
    BACKEND_PID=$!
    
    # Wait for backend to start
    print_info "Waiting for backend to start..."
    sleep 3
    
    # Check if backend is responding
    local retries=5
    local count=0
    
    while [ $count -lt $retries ]; do
        if curl -s http://127.0.0.1:$BACKEND_PORT/health > /dev/null 2>&1; then
            print_success "Backend API started successfully (PID: $BACKEND_PID)"
            print_success "Health check: http://127.0.0.1:$BACKEND_PORT/health"
            return 0
        fi
        count=$((count+1))
        sleep 2
    done
    
    print_error "Backend failed to start"
    print_info "Check logs: tail -f $LOG_DIR/backend.log"
    return 1
}

# Start Dash frontend
start_frontend() {
    print_header "Starting Dash Frontend Dashboard"
    
    # Check if already running
    if check_port $FRONTEND_PORT; then
        print_warning "Port $FRONTEND_PORT already in use"
        read -p "Kill existing process and restart? [y/N] " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            kill_port $FRONTEND_PORT
        else
            print_info "Using existing frontend on port $FRONTEND_PORT"
            return 0
        fi
    fi
    
    # Start frontend in background
    print_info "Starting dashboard on port $FRONTEND_PORT..."
    
    python dashboard.py > "$LOG_DIR/frontend.log" 2>&1 &
    FRONTEND_PID=$!
    
    # Wait for frontend to start
    print_info "Waiting for dashboard to start..."
    sleep 4
    
    # Check if frontend is responding
    local retries=5
    local count=0
    
    while [ $count -lt $retries ]; do
        if curl -s http://127.0.0.1:$FRONTEND_PORT > /dev/null 2>&1; then
            print_success "Dashboard started successfully (PID: $FRONTEND_PID)"
            return 0
        fi
        count=$((count+1))
        sleep 2
    done
    
    print_error "Dashboard failed to start"
    print_info "Check logs: tail -f $LOG_DIR/frontend.log"
    return 1
}

# Display access information
show_info() {
    echo ""
    print_header "DNA-Protein Interaction Explorer"
    echo ""
    
    print_success "System Status:"
    echo ""
    echo -e "  ${GREEN}●${NC} Backend API:   http://127.0.0.1:$BACKEND_PORT"
    echo -e "  ${GREEN}●${NC} Dashboard:     http://127.0.0.1:$FRONTEND_PORT"
    echo -e "  ${BLUE}ℹ${NC} Backend PID:   $BACKEND_PID"
    echo -e "  ${BLUE}ℹ${NC} Frontend PID:  $FRONTEND_PID"
    echo ""
    
    print_info "Logs:"
    echo "  - Backend:  $LOG_DIR/backend.log"
    echo "  - Frontend: $LOG_DIR/frontend.log"
    echo ""
    
    print_info "Quick Commands:"
    echo "  - View backend logs:  tail -f $LOG_DIR/backend.log"
    echo "  - View frontend logs: tail -f $LOG_DIR/frontend.log"
    echo "  - Stop all:           ./stop_servers.sh"
    echo "  - Health check:       curl http://127.0.0.1:$BACKEND_PORT/health"
    echo ""
    
    print_header "Access Dashboard in Browser"
    echo ""
    echo -e "  ${PURPLE}→ Open: ${CYAN}http://127.0.0.1:$FRONTEND_PORT${NC}"
    echo ""
    
    # Try to open browser automatically
    if command -v xdg-open &> /dev/null; then
        read -p "Open dashboard in browser now? [Y/n] " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Nn]$ ]]; then
            xdg-open "http://127.0.0.1:$FRONTEND_PORT" 2>/dev/null &
            print_success "Opening browser..."
        fi
    fi
    
    echo ""
    print_warning "Press Ctrl+C to stop all services"
    echo ""
}

# Cleanup on exit
cleanup() {
    echo ""
    print_info "Shutting down services..."
    
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
        print_success "Backend stopped"
    fi
    
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
        print_success "Frontend stopped"
    fi
    
    print_success "All services stopped"
    exit 0
}

# Main script
main() {
    print_header "Full Stack Startup - DNA-Protein Explorer"
    echo ""
    
    # Check environment
    if ! check_environment; then
        print_error "Environment check failed"
        exit 1
    fi
    echo ""
    
    # Setup logs
    setup_logs
    echo ""
    
    # Check FoldX
    check_foldx
    echo ""
    
    # Start backend
    if ! start_backend; then
        print_error "Failed to start backend"
        exit 1
    fi
    echo ""
    
    # Start frontend
    if ! start_frontend; then
        print_error "Failed to start frontend"
        print_warning "Backend is still running on port $BACKEND_PORT"
        exit 1
    fi
    echo ""
    
    # Show information
    show_info
    
    # Wait for user interrupt
    trap cleanup INT TERM
    
    # Keep script running
    while true; do
        # Check if processes are still alive
        if ! kill -0 $BACKEND_PID 2>/dev/null; then
            print_error "Backend process died"
            cleanup
        fi
        
        if ! kill -0 $FRONTEND_PID 2>/dev/null; then
            print_error "Frontend process died"
            cleanup
        fi
        
        sleep 5
    done
}

# Run main function
main
