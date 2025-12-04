#!/bin/bash

# Kill all RealSense camera processes
# Use this if camera is stuck or "Device or resource busy" error

echo "Killing all RealSense processes..."

# Kill ROS2 camera nodes
killall -9 realsense2_camera_node 2>/dev/null

# Kill any python scripts using the camera
pkill -9 -f "capture_data.py" 2>/dev/null
pkill -9 -f "capture_direct.py" 2>/dev/null

# Wait a moment
sleep 1

# Check if any are still running
REMAINING=$(ps aux | grep -E "realsense2_camera_node|capture.*\.py" | grep -v grep | wc -l)

if [ $REMAINING -eq 0 ]; then
    echo "✓ All RealSense processes killed"
    echo "Camera is now available"
else
    echo "⚠ Some processes may still be running:"
    ps aux | grep -E "realsense2_camera_node|capture.*\.py" | grep -v grep
fi
