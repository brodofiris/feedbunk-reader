# RealSense Camera ROS2 Setup

Simple setup for streaming depth data from Intel RealSense camera using ROS2.

## Prerequisites
- Ubuntu 22.04
- ROS2 Humble
- RealSense camera connected via USB

## Installation

```bash
# Install librealsense2 SDK
sudo apt-key adv --keyserver keyserver.ubuntu.com --recv-key F6E65AC044F831AC80A06380C8B3A55A6F3EFCDE
sudo add-apt-repository "deb https://librealsense.intel.com/Debian/apt-repo $(lsb_release -cs) main" -u
sudo apt install -y librealsense2-dkms librealsense2-utils librealsense2-dev

# Install ROS2 wrapper
sudo apt install -y ros-humble-realsense2-*
```

**Note:** If you have Secure Boot enabled, you'll need to set a MOK password during installation and enroll the key after reboot.

## ⚠️ IMPORTANT: Secure Boot Configuration

Your system has Secure Boot enabled. The RealSense camera **will not work** until you complete the MOK (Machine-Owner-Key) enrollment:

1. **Reboot your system:**
   ```bash
   sudo reboot
   ```

2. **During boot:** A blue screen will appear (MOK Management)
   - Select "Enroll MOK"
   - Select "Continue"
   - Enter the password you set during installation (e.g., `robt1234`)
   - Select "Reboot"

3. **After reboot, verify the module is loaded:**
   ```bash
   lsmod | grep uvcvideo
   dkms status
   ```

**Alternative:** If you don't want to deal with Secure Boot, you can:
- Disable Secure Boot in your BIOS/UEFI settings
- Reboot and reload the modules: `sudo modprobe -r uvcvideo && sudo modprobe uvcvideo`

## Quick Start

### Camera Status

Your RealSense D435 is connected (detected via `lsusb`), but the kernel modules cannot load due to Secure Boot. Complete the MOK enrollment above first.

1. **Verify camera connection:**

   ```bash
   rs-enumerate-devices
   ```
   You should see your camera listed with details.

2. **Launch depth streaming with visualization:**
   ```bash
   source /opt/ros/humble/setup.bash
   ros2 launch launch/depth_stream.launch.py
   ```

3. **View depth data:**
   - RViz2 will open automatically
   - The depth image will be displayed in the "Depth Image" panel
   - Darker pixels = closer objects, brighter = farther objects

## Usage

### Launch with default settings (depth only)
```bash
ros2 launch launch/depth_stream.launch.py
```

### Enable RGB camera
```bash
ros2 launch launch/depth_stream.launch.py enable_color:=true
```

### Check available topics
```bash
# List all RealSense topics
ros2 topic list | grep camera

# View depth image info
ros2 topic info /camera/depth/image_rect_raw

# Echo depth data (once)
ros2 topic echo /camera/depth/image_rect_raw --once
```

## Topics

Main depth topics published:
- `/camera/camera/depth/image_rect_raw` - Rectified depth image
- `/camera/camera/depth/camera_info` - Camera calibration info
- `/camera/camera/color/image_raw` - RGB image (if enabled)

## Data Capture for Machine Learning

A Python script is provided to capture and save data for machine learning applications.

### Quick Start - Data Capture

**RECOMMENDED - Direct capture (best visualization):**
```bash
./run_capture_direct.sh
```

This uses `pyrealsense2` directly with:
- Native RealSense colorization (like RealSense Viewer)
- Better depth visualization
- No ROS2 needed
- Press **C** to change color schemes
- Press **SPACE** to capture
- Press **Q** to quit

**Alternative - ROS2 version:**
```bash
./run_capture.sh
```

This will:
1. Start the camera with depth + RGB enabled via ROS2
2. Open display windows showing live feeds
3. Press **SPACE** to capture current frame
4. Press **Q** to quit

**Manual ROS2 method:**
```bash
# Terminal 1 - Start camera with RGB enabled
source /opt/ros/humble/setup.bash
ros2 run realsense2_camera realsense2_camera_node \
    --ros-args \
    -p enable_depth:=true \
    -p enable_color:=true \
    -p rgb_camera.profile:=640x480x30

# Terminal 2 - Run capture script
python3 scripts/capture_data.py
```

### Captured Data Format

Each capture saves 4 files with synchronized timestamps:

**Directory structure:**
```
~/realsense_data/
├── depth_colorized/    # Colorized depth images (PNG with JET colormap)
│   └── capture_0001_20251127_184530_123456.png
├── depth_csv/          # Depth data in CSV format (row, col, depth_mm)
│   └── capture_0001_20251127_184530_123456.csv
├── depth_raw/          # Raw 16-bit depth images (PNG, depth in mm)
│   └── capture_0001_20251127_184530_123456.png
└── rgb/                # RGB color images
    └── capture_0001_20251127_184530_123456.png
```

**Colorized Depth:**
- PNG format with JET colormap (blue=close, red=far)
- Great for visualization and quick inspection
- Invalid depths shown as black

**Depth CSV:**
- Format: `row, column, depth_mm`
- Only includes valid depth measurements (sparse format)
- Depth values in millimeters
- Perfect for ML feature extraction

**Depth Raw:**
- 16-bit PNG preserving exact depth values
- Can be loaded in OpenCV/NumPy for processing
- Values are depth in millimeters (0-65535mm range)

**RGB Image:**
- Standard RGB color photo
- Synchronized with depth frame
- 640x480 resolution (configurable)

### Loading Data in Python

Example code to load captured data:

```python
import cv2
import numpy as np
import pandas as pd

# Load RGB
rgb = cv2.imread('rgb/capture_0001_*.png')

# Load raw depth (16-bit)
depth_raw = cv2.imread('depth_raw/capture_0001_*.png', cv2.IMREAD_UNCHANGED)

# Load depth CSV
df = pd.read_csv('depth_csv/capture_0001_*.csv', 
                 comment='#', 
                 names=['row', 'col', 'depth_mm'])

# Convert sparse CSV to full depth matrix
height, width = 480, 640
depth_matrix = np.zeros((height, width), dtype=np.uint16)
for _, row in df.iterrows():
    depth_matrix[int(row['row']), int(row['col'])] = row['depth_mm']
```

### Tips for Machine Learning

1. **Aligned frames:** Depth and RGB are captured from synchronized frames
2. **Depth values:** In millimeters, typical range 300-3000mm for D435
3. **Invalid depths:** Marked as 0 (too close, too far, or no return)
4. **Dataset collection:** Use SPACE to capture interesting scenes
5. **Batch processing:** All files have matching timestamps for pairing

## Troubleshooting

**Camera not detected:**
```bash
# Check if camera is connected
lsusb | grep Intel

# Verify permissions
ls -l /dev/video*

# Restart udev rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

**Module loading errors:**
If you see "Key was rejected by service" errors, you need to:
1. Reboot your system
2. During boot, enter MOK Management
3. Enroll the new key using the password set during installation

**No image in RViz:**
- Check that the topic name matches: `/camera/depth/image_rect_raw`
- Verify data is publishing: `ros2 topic hz /camera/depth/image_rect_raw`
- Try changing the Fixed Frame in RViz to `camera_depth_optical_frame`

**Data capture windows not appearing:**
If the display windows don't show up:
1. **Wait longer** - It takes 3-5 seconds for camera to start streaming
2. **Check camera is streaming:**
   ```bash
   ./test_camera.sh
   ```
3. **Check DISPLAY variable:**
   ```bash
   echo $DISPLAY  # Should show :0 or similar
   ```
4. **Test OpenCV display:**
   ```bash
   python3 -c "import cv2; import numpy as np; img = np.zeros((100,100,3)); cv2.imshow('test', img); cv2.waitKey(1000)"
   ```
5. **Look for log messages** like "✓ Depth data received!" - windows appear after first data arrives

**Camera works but windows still don't show:**
- Try running the script directly: `python3 scripts/capture_data.py` (start camera first)
- Check for error messages in terminal
- Verify you're not running in a headless/SSH session without X11 forwarding
