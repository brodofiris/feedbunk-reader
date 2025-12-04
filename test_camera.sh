#!/bin/bash

# Test if RealSense camera is working and publishing data

echo "====================================="
echo "RealSense Camera Test"
echo "====================================="
echo ""

# Source ROS2
source /opt/ros/humble/setup.bash

# Start camera in background
echo "Starting camera node..."
ros2 run realsense2_camera realsense2_camera_node \
    --ros-args \
    -p enable_depth:=true \
    -p enable_color:=true &

CAMERA_PID=$!

# Wait for camera to start
echo "Waiting for camera to initialize..."
sleep 5

# Check topics
echo ""
echo "Checking published topics:"
ros2 topic list | grep camera

# Check if depth is publishing
echo ""
echo "Testing depth topic (5 seconds):"
timeout 5 ros2 topic hz /camera/camera/depth/image_rect_raw || echo "⚠ No depth data"

# Check if RGB is publishing
echo ""
echo "Testing RGB topic (5 seconds):"
timeout 5 ros2 topic hz /camera/camera/color/image_raw || echo "⚠ No RGB data"

# Cleanup
echo ""
echo "Stopping camera..."
kill $CAMERA_PID 2>/dev/null
wait $CAMERA_PID 2>/dev/null

echo ""
echo "Test complete!"
