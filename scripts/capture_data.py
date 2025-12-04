#!/usr/bin/env python3

"""
RealSense Data Capture Script
Captures depth (colorized + CSV) and RGB images for machine learning
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np
import os
from datetime import datetime
import csv


class RealSenseDataCapture(Node):
    def __init__(self):
        super().__init__('realsense_data_capture')
        
        # Initialize CV Bridge
        self.bridge = CvBridge()
        
        # Data storage
        self.latest_depth = None
        self.latest_rgb = None
        self.depth_timestamp = None
        self.rgb_timestamp = None
        
        # Create output directory
        self.output_dir = os.path.expanduser('~/realsense_data')
        self.create_output_dirs()
        
        # Subscribers
        self.depth_sub = self.create_subscription(
            Image,
            '/camera/camera/depth/image_rect_raw',
            self.depth_callback,
            10
        )
        
        self.rgb_sub = self.create_subscription(
            Image,
            '/camera/camera/color/image_raw',
            self.rgb_callback,
            10
        )
        
        # Capture counter
        self.capture_count = 0
        
        self.get_logger().info('RealSense Data Capture Node Started')
        self.get_logger().info(f'Saving data to: {self.output_dir}')
        self.get_logger().info('Press SPACE in the display window to capture')
        self.get_logger().info('Press Q to quit')
        
    def create_output_dirs(self):
        """Create organized output directory structure"""
        os.makedirs(os.path.join(self.output_dir, 'depth_colorized'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'depth_csv'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'rgb'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'depth_raw'), exist_ok=True)
        
    def depth_callback(self, msg):
        """Callback for depth image"""
        try:
            # Convert ROS Image to OpenCV (depth values in mm)
            self.latest_depth = self.bridge.imgmsg_to_cv2(msg, desired_encoding='16UC1')
            self.depth_timestamp = msg.header.stamp
        except Exception as e:
            self.get_logger().error(f'Error converting depth: {e}')
    
    def rgb_callback(self, msg):
        """Callback for RGB image"""
        try:
            # Convert ROS Image to OpenCV
            self.latest_rgb = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            self.rgb_timestamp = msg.header.stamp
        except Exception as e:
            self.get_logger().error(f'Error converting RGB: {e}')
    
    def colorize_depth(self, depth_image):
        """
        Colorize depth image for visualization matching RealSense Viewer
        Red = close, Blue = far (inverted JET colormap)
        Returns colorized image with better depth perception
        """
        # Normalize depth to 0-255 for visualization
        # Handle invalid depth (0 values)
        depth_normalized = depth_image.copy()
        
        # Mask out zero/invalid depths
        valid_mask = depth_normalized > 0
        
        if valid_mask.any():
            min_depth = depth_normalized[valid_mask].min()
            max_depth = depth_normalized[valid_mask].max()
            
            # Normalize to 0-255
            depth_normalized = np.zeros_like(depth_image, dtype=np.uint8)
            depth_normalized[valid_mask] = np.uint8(
                255 * (depth_image[valid_mask] - min_depth) / (max_depth - min_depth)
            )
        else:
            depth_normalized = np.zeros_like(depth_image, dtype=np.uint8)
        
        # Invert so close = high value, far = low value
        # This makes JET colormap show red for close (high values) and blue for far (low values)
        depth_inverted = 255 - depth_normalized
        
        # Apply colormap (JET: blue=low, red=high)
        colorized = cv2.applyColorMap(depth_inverted, cv2.COLORMAP_JET)
        
        # Set invalid depths to black
        colorized[~valid_mask] = [0, 0, 0]
        
        return colorized
    
    def save_depth_csv(self, depth_image, filename):
        """
        Save depth data as CSV with actual depth values in millimeters
        """
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header with image dimensions
            writer.writerow(['# Depth data in millimeters'])
            writer.writerow(['# Image dimensions:', f'{depth_image.shape[1]}x{depth_image.shape[0]}'])
            writer.writerow(['# Row', 'Column', 'Depth_mm'])
            
            # Write depth data - only non-zero values to save space
            height, width = depth_image.shape
            for row in range(height):
                for col in range(width):
                    depth_value = depth_image[row, col]
                    if depth_value > 0:  # Only save valid depths
                        writer.writerow([row, col, depth_value])
        
        self.get_logger().info(f'Saved depth CSV: {filename}')
    
    def save_depth_csv_full(self, depth_image, filename):
        """
        Save full depth matrix as CSV (alternative format)
        Warning: Creates large files!
        """
        np.savetxt(filename, depth_image, delimiter=',', fmt='%d')
        self.get_logger().info(f'Saved full depth matrix: {filename}')
    
    def capture_data(self):
        """Capture and save current frame data"""
        if self.latest_depth is None:
            self.get_logger().warn('No depth data available yet')
            return False
            
        if self.latest_rgb is None:
            self.get_logger().warn('No RGB data available yet - enable color with enable_color:=true')
            self.get_logger().info('Saving depth data only...')
        
        # Generate timestamp-based filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        self.capture_count += 1
        base_name = f'capture_{self.capture_count:04d}_{timestamp}'
        
        # Save colorized depth
        colorized = self.colorize_depth(self.latest_depth)
        colorized_path = os.path.join(self.output_dir, 'depth_colorized', f'{base_name}.png')
        cv2.imwrite(colorized_path, colorized)
        self.get_logger().info(f'Saved colorized depth: {colorized_path}')
        
        # Save depth as CSV (sparse format - only valid depths)
        csv_path = os.path.join(self.output_dir, 'depth_csv', f'{base_name}.csv')
        self.save_depth_csv(self.latest_depth, csv_path)
        
        # Optionally save raw depth as PNG (16-bit)
        raw_depth_path = os.path.join(self.output_dir, 'depth_raw', f'{base_name}.png')
        cv2.imwrite(raw_depth_path, self.latest_depth)
        self.get_logger().info(f'Saved raw depth (16-bit PNG): {raw_depth_path}')
        
        # Save RGB if available
        if self.latest_rgb is not None:
            rgb_path = os.path.join(self.output_dir, 'rgb', f'{base_name}.png')
            cv2.imwrite(rgb_path, self.latest_rgb)
            self.get_logger().info(f'Saved RGB: {rgb_path}')
        
        self.get_logger().info(f'✓ Capture #{self.capture_count} saved successfully!')
        return True
    
    def run(self):
        """Main loop with OpenCV display"""
        self.get_logger().info('Starting display loop...')
        self.get_logger().info('Waiting for camera data...')
        
        # Track if we've shown the "data received" message
        depth_received = False
        rgb_received = False
        
        while rclpy.ok():
            # Process ROS callbacks
            rclpy.spin_once(self, timeout_sec=0.01)
            
            # Show status when first data arrives
            if self.latest_depth is not None and not depth_received:
                self.get_logger().info('✓ Depth data received! Display window opening...')
                depth_received = True
            
            if self.latest_rgb is not None and not rgb_received:
                self.get_logger().info('✓ RGB data received! Display window opening...')
                rgb_received = True
            
            # Display current frames
            if self.latest_depth is not None:
                # Show colorized depth
                colorized = self.colorize_depth(self.latest_depth)
                cv2.imshow('Depth (Colorized) - Press SPACE to capture, Q to quit', colorized)
            
            if self.latest_rgb is not None:
                cv2.imshow('RGB - Press SPACE to capture, Q to quit', self.latest_rgb)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord(' '):  # Space bar - capture
                self.capture_data()
            elif key == ord('q') or key == ord('Q'):  # Q - quit
                self.get_logger().info('Quitting...')
                break
            elif key == ord('s') or key == ord('S'):  # S - also for capture (alternative)
                self.capture_data()
            elif key == 27:  # ESC key
                self.get_logger().info('Quitting...')
                break
        
        cv2.destroyAllWindows()


def main(args=None):
    rclpy.init(args=args)
    
    node = RealSenseDataCapture()
    
    try:
        node.run()
    except KeyboardInterrupt:
        node.get_logger().info('Interrupted by user')
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
