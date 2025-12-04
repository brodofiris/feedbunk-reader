#!/bin/bash

# Data Capture Runner Script
# Starts RealSense camera and data capture node

# Cleanup function
cleanup() {
    echo ""
    echo "Cleaning up..."
    if [ ! -z "$CAMERA_PID" ]; then
        kill $CAMERA_PID 2>/dev/null
        wait $CAMERA_PID 2>/dev/null
    fi
    echo "Done!"
}

# Set trap to cleanup on exit
trap cleanup EXIT INT TERM

echo "========================================="
echo "RealSense Data Capture"
echo "========================================="
echo ""
echo "This will:"
echo "  1. Start RealSense camera (depth + RGB)"
echo "  2. Open display windows"
echo "  3. Press SPACE to capture data"
echo "  4. Press Q to quit"
echo ""
echo "Data saved to: ~/realsense_data/"
echo ""

# Check for existing camera processes
EXISTING=$(ps aux | grep "realsense2_camera_node" | grep -v grep | wc -l)
if [ $EXISTING -gt 0 ]; then
    echo "⚠ Warning: RealSense camera is already running!"
    echo "Run ./kill_camera.sh to stop it first"
    exit 1
fi

# Source ROS2
source /opt/ros/humble/setup.bash

# Start camera node in background
echo "Starting camera node..."
ros2 run realsense2_camera realsense2_camera_node \
    --ros-args \
    -p enable_depth:=true \
    -p enable_color:=true \
    -p rgb_camera.profile:=640x480x30 \
    -p depth_module.profile:=640x480x30 &

CAMERA_PID=$!

# Wait for camera to initialize
echo "Waiting for camera to initialize..."
sleep 3

# Start capture script
echo "Starting data capture script..."
python3 scripts/capture_data.py

# Cleanup handled by trap
