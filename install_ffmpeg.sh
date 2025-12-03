#!/bin/bash

# Install FFmpeg on Linux
echo "Installing FFmpeg..."

# Detect OS and install accordingly
if [ -f /etc/debian_version ]; then
    # Debian/Ubuntu
    sudo apt update
    sudo apt install -y ffmpeg
elif [ -f /etc/redhat-release ]; then
    # CentOS/RHEL
    sudo yum install -y ffmpeg
elif [ -f /etc/arch-release ]; then
    # Arch Linux
    sudo pacman -S --noconfirm ffmpeg
else
    echo "Unsupported OS. Please install FFmpeg manually."
    exit 1
fi

# Verify installation
if command -v ffmpeg &> /dev/null && command -v ffprobe &> /dev/null; then
    echo "✅ FFmpeg installed successfully!"
    ffmpeg -version | head -n 1
else
    echo "❌ FFmpeg installation failed"
    exit 1
fi
