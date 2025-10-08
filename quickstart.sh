#!/bin/bash

# ==========================================
# FoldX API Quick Start Script
# ==========================================
# This script helps set up and run the FoldX API quickly

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}"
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

# Check if Python 3.9+ is installed
check_python() {
    print_info "Checking Python version..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
        REQUIRED_VERSION="3.9"
        
        if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
            print_success "Python $PYTHON_VERSION found"
            return 0
        else
            print_error "Python 3.9+ required, found $PYTHON_VERSION"
            return 1
        fi
    else
        print_error "Python 3 not found"
        return 1
    fi
}

# Check if FoldX is configured
check_foldx() {
    print_info "Checking FoldX configuration..."
    
    if [ -z "$FOLDX_BINARY" ]; then
        print_warning "FOLDX_BINARY not set"
        echo "Please set FOLDX_BINARY environment variable:"
        echo "  export FOLDX_BINARY=/path/to/foldx"
        return 1
    fi
    
    if [ ! -f "$FOLDX_BINARY" ]; then
        print_error "FoldX executable not found at: $FOLDX_BINARY"
        return 1
    fi
    
    if [ ! -x "$FOLDX_BINARY" ]; then
        print_error "FoldX is not executable"
        echo "Run: chmod +x $FOLDX_BINARY"
        return 1
    fi
    
    print_success "FoldX configured at: $FOLDX_BINARY"
    return 0
}

# Setup virtual environment
setup_venv() {
    print_info "Setting up virtual environment..."
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Virtual environment created"
    else
        print_success "Virtual environment already exists"
    fi
    
    source venv/bin/activate
    print_success "Virtual environment activated"
}

# Install dependencies
install_deps() {
    print_info "Installing dependencies..."
    
    if [ -f "requirements.txt" ]; then
        pip install -q --upgrade pip
        pip install -q -r requirements.txt
        print_success "Dependencies installed"
    else
        print_error "requirements.txt not found"
        return 1
    fi
}

# Create .env file if not exists
setup_env() {
    print_info "Setting up environment configuration..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.template" ]; then
            cp .env.template .env
            print_warning ".env file created from template"
            echo "Please edit .env file and configure:"
            echo "  - FOLDX_BINARY"
            echo "  - FOLDX_ROTABASE (optional)"
            echo "  - SECRET_KEY (for production)"
        else
            print_warning "Creating basic .env file"
            cat > .env << EOF
FOLDX_BINARY=${FOLDX_BINARY:-/usr/local/bin/foldx}
FOLDX_ROTABASE=${FOLDX_ROTABASE:-}
FLASK_ENV=development
SECRET_KEY=dev-secret-key-change-in-production
LOG_LEVEL=INFO
EOF
            print_success ".env file created"
        fi
    else
        print_success ".env file already exists"
    fi
    
    # Load .env
    if [ -f ".env" ]; then
        export $(cat .env | grep -v '^#' | xargs)
    fi
}

# Run tests
run_tests() {
    print_info "Running tests..."
    
    if [ -f "test_api.py" ]; then
        # Skip integration tests by default
        export SKIP_INTEGRATION_TESTS=1
        python -m pytest test_api.py -v --tb=short
        print_success "Tests completed"
    else
        print_warning "test_api.py not found, skipping tests"
    fi
}

# Start development server
start_dev_server() {
    print_info "Starting development server..."
    print_warning "This is for DEVELOPMENT only. For production, use Gunicorn or Docker."
    echo ""
    print_info "API will be available at: http://localhost:5000"
    print_info "Health check: http://localhost:5000/health"
    print_info "Press Ctrl+C to stop"
    echo ""
    
    python app.py
}

# Main script
main() {
    print_header "FoldX Mutation Prediction API - Quick Start"
    echo ""
    
    # Check Python
    if ! check_python; then
        print_error "Python 3.9+ is required"
        exit 1
    fi
    echo ""
    
    # Setup virtual environment
    setup_venv
    echo ""
    
    # Install dependencies
    install_deps
    echo ""
    
    # Setup environment
    setup_env
    echo ""
    
    # Check FoldX
    if ! check_foldx; then
        print_warning "FoldX not configured properly"
        echo ""
        echo "To configure FoldX:"
        echo "  1. Download FoldX from: https://foldxsuite.crg.eu/"
        echo "  2. Set environment variable:"
        echo "     export FOLDX_BINARY=/path/to/foldx"
        echo "  3. Run this script again"
        echo ""
        
        read -p "Continue without FoldX? (API will fail on mutations) [y/N] " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    echo ""
    
    # Run tests (optional)
    read -p "Run tests before starting? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        run_tests
        echo ""
    fi
    
    # Start server
    print_header "Starting Server"
    echo ""
    start_dev_server
}

# Handle Ctrl+C gracefully
trap 'echo ""; print_info "Shutting down..."; exit 0' INT

# Run main function
main
