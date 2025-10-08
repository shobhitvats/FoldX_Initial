#!/bin/bash

# FoldX Setup Helper Script
# This script helps you locate and configure FoldX

set -e

echo "=========================================="
echo "  FoldX Configuration Helper"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if path is valid
check_path() {
    local path=$1
    if [ -f "$path" ] && [ -x "$path" ]; then
        return 0
    else
        return 1
    fi
}

# Search for FoldX in common locations
echo "🔍 Searching for FoldX on your system..."
echo ""

FOLDX_PATHS=(
    "/usr/local/bin/foldx"
    "/usr/bin/foldx"
    "$HOME/foldx/foldx"
    "$HOME/software/foldx/foldx"
    "$HOME/Downloads/foldx"
    "$HOME/Desktop/foldx"
)

FOUND_PATHS=()

# Search common locations
for path in "${FOLDX_PATHS[@]}"; do
    if check_path "$path"; then
        FOUND_PATHS+=("$path")
    fi
done

# Search with find command (limited to prevent long searches)
echo "  Searching common directories..."
FIND_PATHS=$(find ~ -maxdepth 4 -name "foldx*" -type f -executable 2>/dev/null || true)

if [ -n "$FIND_PATHS" ]; then
    while IFS= read -r path; do
        if check_path "$path"; then
            # Check if not already in array
            if [[ ! " ${FOUND_PATHS[@]} " =~ " ${path} " ]]; then
                FOUND_PATHS+=("$path")
            fi
        fi
    done <<< "$FIND_PATHS"
fi

echo ""

# Display found paths
if [ ${#FOUND_PATHS[@]} -eq 0 ]; then
    echo -e "${YELLOW}⚠️  No FoldX executable found on your system.${NC}"
    echo ""
    echo "📥 To download FoldX:"
    echo "   1. Visit: https://foldxsuite.crg.eu/"
    echo "   2. Register/Login (academic license is free)"
    echo "   3. Download FoldX for Linux"
    echo "   4. Extract and note the path"
    echo "   5. Run this script again"
    echo ""
    exit 1
else
    echo -e "${GREEN}✅ Found ${#FOUND_PATHS[@]} FoldX executable(s):${NC}"
    echo ""
    
    for i in "${!FOUND_PATHS[@]}"; do
        echo "  [$((i+1))] ${FOUND_PATHS[$i]}"
        
        # Try to get version
        VERSION=$("${FOUND_PATHS[$i]}" --version 2>/dev/null | head -1 || echo "Version unknown")
        echo "      Version: $VERSION"
        echo ""
    done
fi

# Ask user to select
if [ ${#FOUND_PATHS[@]} -eq 1 ]; then
    SELECTED_PATH="${FOUND_PATHS[0]}"
    echo -e "${GREEN}Using: $SELECTED_PATH${NC}"
    echo ""
else
    echo "Please select which FoldX executable to use:"
    read -p "Enter number [1-${#FOUND_PATHS[@]}] or 'q' to quit: " selection
    
    if [ "$selection" = "q" ] || [ "$selection" = "Q" ]; then
        echo "Configuration cancelled."
        exit 0
    fi
    
    if ! [[ "$selection" =~ ^[0-9]+$ ]] || [ "$selection" -lt 1 ] || [ "$selection" -gt ${#FOUND_PATHS[@]} ]; then
        echo -e "${RED}Invalid selection.${NC}"
        exit 1
    fi
    
    SELECTED_PATH="${FOUND_PATHS[$((selection-1))]}"
    echo ""
    echo -e "${GREEN}✅ Selected: $SELECTED_PATH${NC}"
    echo ""
fi

# Check for rotabase.txt
FOLDX_DIR=$(dirname "$SELECTED_PATH")
ROTABASE_PATH=""

echo "🔍 Searching for rotabase.txt..."

if [ -f "$FOLDX_DIR/rotabase.txt" ]; then
    ROTABASE_PATH="$FOLDX_DIR/rotabase.txt"
    echo -e "${GREEN}✅ Found: $ROTABASE_PATH${NC}"
else
    # Search nearby
    ROTABASE_FOUND=$(find "$FOLDX_DIR/.." -maxdepth 2 -name "rotabase.txt" 2>/dev/null | head -1 || true)
    
    if [ -n "$ROTABASE_FOUND" ]; then
        ROTABASE_PATH="$ROTABASE_FOUND"
        echo -e "${GREEN}✅ Found: $ROTABASE_PATH${NC}"
    else
        echo -e "${YELLOW}⚠️  rotabase.txt not found. FoldX may auto-detect it.${NC}"
        ROTABASE_PATH="/path/to/rotabase.txt"
    fi
fi

echo ""

# Update .env file
ENV_FILE=".env"

if [ -f "$ENV_FILE" ]; then
    echo "📝 Updating .env file..."
    
    # Create backup
    cp "$ENV_FILE" "$ENV_FILE.backup"
    
    # Update FOLDX_BINARY
    sed -i "s|FOLDX_BINARY=.*|FOLDX_BINARY=$SELECTED_PATH|" "$ENV_FILE"
    
    # Update FOLDX_ROTABASE if found
    if [ "$ROTABASE_PATH" != "/path/to/rotabase.txt" ]; then
        sed -i "s|FOLDX_ROTABASE=.*|FOLDX_ROTABASE=$ROTABASE_PATH|" "$ENV_FILE"
    fi
    
    echo -e "${GREEN}✅ Configuration saved to .env${NC}"
    echo "   Backup saved to .env.backup"
    echo ""
else
    echo -e "${RED}❌ Error: .env file not found!${NC}"
    exit 1
fi

# Display configuration
echo "=========================================="
echo "  📋 Current Configuration"
echo "=========================================="
echo ""
echo "FOLDX_BINARY=$SELECTED_PATH"
if [ "$ROTABASE_PATH" != "/path/to/rotabase.txt" ]; then
    echo "FOLDX_ROTABASE=$ROTABASE_PATH"
fi
echo ""

# Test FoldX
echo "🧪 Testing FoldX executable..."
if "$SELECTED_PATH" --version &>/dev/null || "$SELECTED_PATH" -h &>/dev/null; then
    echo -e "${GREEN}✅ FoldX is working!${NC}"
else
    echo -e "${YELLOW}⚠️  FoldX test returned an error, but this might be normal.${NC}"
    echo "   Try running the full stack to verify."
fi

echo ""
echo "=========================================="
echo "  🎉 Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Start the application:"
echo "     ./start_full_stack.sh"
echo ""
echo "  2. Access the dashboard:"
echo "     http://localhost:8050"
echo ""
echo "  3. Upload a PDB file and test mutations!"
echo ""
echo "For detailed instructions, see: RUN_INSTRUCTIONS.md"
echo ""
