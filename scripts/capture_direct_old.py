#!/usr/bin/env python3

"""
RealSense Data Capture - Standalone Version
Uses pyrealsense2 directly for better control and native colorization
Red = Close, Blue = Far (like RealSense Viewer)
"""

import pyrealsense2 as rs
import numpy as np
import cv2
import os
from datetime import datetime
import csv


class RealSenseCapture:
    def __init__(self):
        # Create output directory
        self.output_dir = os.path.expanduser('~/realsense_data')
        self.create_output_dirs()
        
        # Initialize RealSense pipeline
        self.pipeline = rs.pipeline()
        self.config = rs.config()
        
        # Configure streams
        self.config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
        self.config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
        
        # Create colorizer for depth visualization (like RealSense Viewer)
        self.colorizer = rs.colorizer()
        self.colorizer.set_option(rs.option.color_scheme, 2)  # White to Black
        # Scheme 0 = Jet, 1 = Classic, 2 = White to Black, 3 = Black to White, 
        # 4 = Bio, 5 = Cold, 6 = Warm, 7 = Quantized, 8 = Pattern
        
        # Align depth to color
        self.align = rs.align(rs.stream.color)
        
        # Capture counter
        self.capture_count = 0
        
        print("RealSense Standalone Capture")
        print("=" * 50)
        print(f"Output: {self.output_dir}")
        print("")
        print("Controls:")
        print("  SPACE - Capture frame")
        print("  Q/ESC - Quit")
        print("  C     - Change color scheme")
        print("")
        
    def create_output_dirs(self):
        """Create organized output directory structure"""
        os.makedirs(os.path.join(self.output_dir, 'depth_colorized'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'depth_csv'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'rgb'), exist_ok=True)
    
    def start(self):
        """Start the pipeline"""
        print("Starting camera...")
        profile = self.pipeline.start(self.config)
        
        # Get depth sensor and set parameters
        depth_sensor = profile.get_device().first_depth_sensor()
        depth_scale = depth_sensor.get_depth_scale()
        print(f"Depth Scale: {depth_scale}")
        
        # Warm up camera
        print("Warming up camera...")
        for _ in range(30):
            self.pipeline.wait_for_frames()
        
        print("✓ Camera ready!")
        print("")
    
    def stop(self):
        """Stop the pipeline"""
        self.pipeline.stop()
        cv2.destroyAllWindows()
    
    def save_depth_csv(self, depth_image, filename):
        """Save depth data as CSV (sparse format - only valid depths)"""
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['# Depth data in millimeters'])
            writer.writerow(['# Image dimensions:', f'{depth_image.shape[1]}x{depth_image.shape[0]}'])
            writer.writerow(['# Row', 'Column', 'Depth_mm'])
            
            height, width = depth_image.shape
            for row in range(height):
                for col in range(width):
                    depth_value = depth_image[row, col]
                    if depth_value > 0:
                        writer.writerow([row, col, depth_value])
        
        print(f"  ✓ Saved CSV: {os.path.basename(filename)}")
    
    def capture_frame(self, depth_frame, color_frame):
        """Capture and save current frame with all color schemes"""
        self.capture_count += 1
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        base_name = f'capture_{self.capture_count:04d}_{timestamp}'
        
        print(f"\nCapture #{self.capture_count}:")
        
        # Get data as numpy arrays
        depth_image = np.asanyarray(depth_frame.get_data())
        color_image = np.asanyarray(color_frame.get_data())
        
        # Color scheme names
        scheme_names = {
            0: "jet",
            1: "classic", 
            2: "white_to_black",
            3: "black_to_white",
            4: "bio",
            5: "cold",
            6: "warm",
            7: "quantized",
            8: "pattern"
        }
        
        # Save all color schemes
        print(f"  Saving {len(scheme_names)} color schemes...")
        for scheme_id, scheme_name in scheme_names.items():
            # Set color scheme
            self.colorizer.set_option(rs.option.color_scheme, scheme_id)
            
            # Colorize with this scheme
            depth_colorized = self.colorizer.colorize(depth_frame)
            colorized_image = np.asanyarray(depth_colorized.get_data())
            
            # Save with scheme name in filename
            colorized_path = os.path.join(
                self.output_dir, 
                'depth_colorized', 
                f'{base_name}_{scheme_name}.png'
            )
            cv2.imwrite(colorized_path, colorized_image)
        
        print(f"  ✓ Saved all color schemes")
        
        # Save depth CSV
        csv_path = os.path.join(self.output_dir, 'depth_csv', f'{base_name}.csv')
        self.save_depth_csv(depth_image, csv_path)
        
        # Save RGB
        rgb_path = os.path.join(self.output_dir, 'rgb', f'{base_name}.png')
        cv2.imwrite(rgb_path, color_image)
        print(f"  ✓ Saved RGB: {os.path.basename(rgb_path)}")
        
        print(f"✓ Capture #{self.capture_count} complete!")
    
    def cycle_color_scheme(self):
        """Cycle through color schemes"""
        schemes = {
            0: "Jet (Red=Far, Blue=Close)",
            1: "Classic", 
            2: "White to Black",
            3: "Black to White",
            4: "Bio",
            5: "Cold",
            6: "Warm",
            7: "Quantized",
            8: "Pattern"
        }
        current = int(self.colorizer.get_option(rs.option.color_scheme))
        next_scheme = (current + 1) % 9
        self.colorizer.set_option(rs.option.color_scheme, next_scheme)
        print(f"Color scheme: {schemes[next_scheme]}")
    
    def run(self):
        """Main capture loop"""
        try:
            self.start()
            
            current_scheme = 0
            self.colorizer.set_option(rs.option.color_scheme, current_scheme)
            print("Color scheme: Jet (default)")
            print("")
            
            while True:
                # Get frames
                frames = self.pipeline.wait_for_frames()
                
                # Align depth to color
                aligned_frames = self.align.process(frames)
                
                depth_frame = aligned_frames.get_depth_frame()
                color_frame = aligned_frames.get_color_frame()
                
                if not depth_frame or not color_frame:
                    continue
                
                # Colorize depth using RealSense colorizer
                depth_colorized = self.colorizer.colorize(depth_frame)
                
                # Convert to numpy for display
                depth_colorized_image = np.asanyarray(depth_colorized.get_data())
                color_image = np.asanyarray(color_frame.get_data())
                
                # Display
                cv2.imshow('RealSense Depth (SPACE=capture, C=change colors, Q=quit)', 
                          depth_colorized_image)
                cv2.imshow('RealSense RGB (SPACE=capture, Q=quit)', color_image)
                
                # Handle keyboard
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord(' '):  # Space - capture
                    self.capture_frame(depth_frame, color_frame)
                elif key == ord('q') or key == ord('Q') or key == 27:  # Q or ESC - quit
                    print("\nQuitting...")
                    break
                elif key == ord('c') or key == ord('C'):  # C - cycle color scheme
                    self.cycle_color_scheme()
                elif key == ord('s') or key == ord('S'):  # S - also capture
                    self.capture_frame(depth_frame, color_frame)
        
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.stop()
            print("Done!")


def main():
    capture = RealSenseCapture()
    capture.run()


if __name__ == '__main__':
    main()
