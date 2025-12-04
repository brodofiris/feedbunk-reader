#!/bin/bash

# Direct RealSense Capture (No ROS2 needed)
# Uses pyrealsense2 directly for native colorization

echo "========================================="
echo "RealSense Direct Capture"
echo "========================================="
echo ""
echo "This version uses pyrealsense2 directly"
echo "Better depth visualization (like RealSense Viewer)"
echo ""
echo "Controls:"
echo "  SPACE - Capture frame"
echo "  C     - Change color scheme"
echo "  Q/ESC - Quit"
echo ""
echo "Data saved to: ~/realsense_data/"
echo ""

# Check for existing camera processes
EXISTING=$(ps aux | grep "realsense2_camera_node" | grep -v grep | wc -l)
if [ $EXISTING -gt 0 ]; then
    echo "⚠ Warning: RealSense camera is already in use by ROS2!"
    echo "Run ./kill_camera.sh to stop it first"
    exit 1
fi

python3 scripts/capture_direct.py

echo ""
echo "Done!"
