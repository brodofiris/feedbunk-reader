# Data Capture Script Documentation

## Quick Summary

Created a comprehensive data capture system for RealSense camera that saves:
1. **Colorized depth images** - Visual depth with color gradients
2. **Depth CSV files** - Raw depth values for ML processing
3. **RGB photos** - Color images synchronized with depth
4. **Raw depth PNG** - 16-bit depth preservation

## Files Created

### Scripts
- [`scripts/capture_data.py`](file:///home/robt123/worskpace/realsense/scripts/capture_data.py) - Main capture node
- [`scripts/analyze_data.py`](file:///home/robt123/worskpace/realsense/scripts/analyze_data.py) - Example data analysis
- [`run_capture.sh`](file:///home/robt123/worskpace/realsense/run_capture.sh) - Easy runner script

### Launch Files  
- [`launch/capture_data.launch.py`](file:///home/robt123/worskpace/realsense/launch/capture_data.launch.py) - ROS2 launch file

### Documentation
- Updated [README.md](file:///home/robt123/worskpace/realsense/README.md) with complete usage instructions
- [`requirements.txt`](file:///home/robt123/worskpace/realsense/requirements.txt) - Python dependencies

## Usage

### Method 1: Quick Start (Recommended)
```bash
./run_capture.sh
```

Then:
- Press **SPACE** to capture current frame
- Press **Q** to quit

### Method 2: Manual Launch
```bash
# Terminal 1
source /opt/ros/humble/setup.bash
ros2 run realsense2_camera realsense2_camera_node \
    --ros-args -p enable_depth:=true -p enable_color:=true

# Terminal 2
python3 scripts/capture_data.py
```

## Output Directory Structure

```
~/realsense_data/
├── depth_colorized/    # JET colormap visualization (blue=near, red=far)
├── depth_csv/          # Sparse CSV: row, col, depth_mm
├── depth_raw/          # 16-bit PNG with exact depth values
└── rgb/                # Color images
```

All files share timestamp: `capture_XXXX_YYYYMMDD_HHMMSS_microsec.png`

## Data Loading Example

```python
# Using the analysis script
python3 scripts/analyze_data.py

# Or in your own code:
import cv2
import pandas as pd

# Load RGB
rgb = cv2.imread('~/realsense_data/rgb/capture_0001_*.png')

# Load depth CSV
df = pd.read_csv('~/realsense_data/depth_csv/capture_0001_*.csv', 
                 comment='#', names=['row', 'col', 'depth_mm'])

# Load raw 16-bit depth
depth = cv2.imread('~/realsense_data/depth_raw/capture_0001_*.png', 
                   cv2.IMREAD_UNCHANGED)
```

## Features

### Depth Colorization
- Uses OpenCV JET colormap for intuitive visualization
- Blue = close objects
- Red = far objects  
- Black = invalid/no depth
- Automatic normalization based on scene depth range

### CSV Format
- Sparse format (only valid depths) to save space
- Format: `row, column, depth_mm`
- Header includes image dimensions
- Easy to load with pandas

### RGB Capture
- Synchronized with depth frame
- Full color at 640x480 (configurable)
- Standard PNG format

### Raw Depth PNG
- Preserves exact 16-bit depth values
- Values in millimeters (0-65535mm)
- Can be loaded and processed programmatically

## Machine Learning Integration

The data format is designed for ML workflows:

1. **Paired data**: RGB and depth share timestamps
2. **Standard formats**: PNG and CSV are universally compatible
3. **Flexible loading**: Choose sparse CSV or full matrix
4. **Feature extraction**: Example provided in `analyze_data.py`

Example features you can extract:
- Depth statistics (mean, std, min, max, median)
- Color statistics (RGB channels, intensity)
- Spatial features (gradients, edges)
- Object detection (using depth thresholds)

## Dependencies

Install required packages:
```bash
# ROS2 packages (if not already installed)
sudo apt install python3-rclpy python3-sensor-msgs python3-cv-bridge

# Python packages
pip3 install opencv-python numpy pandas
```

## Next Steps

1. **Capture training data**: Run `./run_capture.sh` and capture scenes
2. **Analyze data**: Run `python3 scripts/analyze_data.py`
3. **Build ML pipeline**: Use the data loading examples
4. **Customize**: Modify `capture_data.py` for your specific needs

## Customization Options

Edit [`scripts/capture_data.py`](file:///home/robt123/worskpace/realsense/scripts/capture_data.py) to:
- Change output directory
- Modify image resolution
- Add additional post-processing
- Change colormap (COLORMAP_JET, COLORMAP_TURBO, etc.)
- Enable/disable specific output formats
- Add automatic capture intervals

## Troubleshooting

**No RGB images captured:**
- Make sure you started camera with `enable_color:=true`
- Check if `/camera/color/image_raw` topic is publishing

**CSV files too large:**
- The sparse format only saves valid depths
- For very dense scenes, consider downsampling
- Or use only raw PNG format

**Colors look wrong:**
- Depth colorization auto-normalizes to scene range
- This is normal and helps visualization
- Use raw depth PNG for actual measurements
