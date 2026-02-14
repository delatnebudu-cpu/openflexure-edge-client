#!/bin/bash
#
# OpenFlexure Edge Client - Installation Script
# For Raspberry Pi (OpenFlexure LiteOS or Raspberry Pi OS Lite)
#

set -e

echo "========================================================================="
echo "  🔬 OpenFlexure Edge Client - Installation"
echo "========================================================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Check if running on Raspberry Pi
if ! grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
    echo -e "${YELLOW}⚠️  Warning: Not running on Raspberry Pi${NC}"
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 1. System Update
echo -e "${GREEN}📦 Updating system packages...${NC}"
sudo apt update && sudo apt upgrade -y

# 2. Install Python dependencies
echo -e "${GREEN}🐍 Installing Python dependencies...${NC}"
sudo apt install -y python3-pip python3-venv python3-picamera2 python3-opencv

# 3. Install pip packages
echo -e "${GREEN}📥 Installing Python packages...${NC}"
pip3 install -r requirements.txt --break-system-packages

# 4. Install TFLite Runtime
echo -e "${GREEN}🧠 Installing TensorFlow Lite Runtime...${NC}"
pip3 install tflite-runtime --break-system-packages

# 5. Create directories
echo -e "${GREEN}📁 Creating directories...${NC}"
mkdir -p ~/models
mkdir -p ~/logs

# 6. Download model (if URL provided)
if [ ! -z "$MODEL_URL" ]; then
    echo -e "${GREEN}📥 Downloading AI model...${NC}"
    wget -O ~/models/yolov8_blood_cells.tflite "$MODEL_URL"
else
    echo -e "${YELLOW}⚠️  No MODEL_URL set - skipping model download${NC}"
    echo "   Download your model manually to: ~/models/yolov8_blood_cells.tflite"
fi

# 7. Create config from example
if [ ! -f config.json ]; then
    echo -e "${GREEN}⚙️  Creating config.json...${NC}"
    cp config.json.example config.json
    echo -e "${YELLOW}⚠️  Please edit config.json with your settings!${NC}"
fi

# 8. Install systemd service
echo -e "${GREEN}🔧 Installing systemd service...${NC}"
sudo cp install/microscope.service /etc/systemd/system/
sudo sed -i "s|/home/pi/openflexure-edge-client|$(pwd)|g" /etc/systemd/system/microscope.service
sudo systemctl daemon-reload

echo ""
echo -e "${GREEN}========================================================================="
echo "  ✅ Installation Complete!"
echo "=========================================================================${NC}"
echo ""
echo "Next steps:"
echo "  1. Edit config.json with your settings:"
echo "     nano config.json"
echo ""
echo "  2. Test the client:"
echo "     python3 microscope_client.py --once"
echo ""
echo "  3. Enable auto-start:"
echo "     sudo systemctl enable microscope"
echo "     sudo systemctl start microscope"
echo ""
echo "  4. View logs:"
echo "     sudo journalctl -u microscope -f"
echo ""
