#!/usr/bin/env python3

"""
Example script to load and analyze captured RealSense data
Demonstrates how to work with the captured depth and RGB data for ML
"""

import cv2
import numpy as np
import pandas as pd
import os
import glob
from pathlib import Path


def load_capture(base_path, capture_name):
    """
    Load all data from a single capture
    
    Args:
        base_path: Path to ~/realsense_data/
        capture_name: Name like 'capture_0001_20251127_184530_123456'
    
    Returns:
        dict with rgb, depth_raw, depth_colorized, depth_csv_df
    """
    data = {}
    
    # Load RGB
    rgb_path = os.path.join(base_path, 'rgb', f'{capture_name}.png')
    if os.path.exists(rgb_path):
        data['rgb'] = cv2.imread(rgb_path)
        print(f"✓ Loaded RGB: {data['rgb'].shape}")
    
    # Load raw depth (16-bit)
    depth_raw_path = os.path.join(base_path, 'depth_raw', f'{capture_name}.png')
    if os.path.exists(depth_raw_path):
        data['depth_raw'] = cv2.imread(depth_raw_path, cv2.IMREAD_UNCHANGED)
        print(f"✓ Loaded depth raw: {data['depth_raw'].shape}, dtype={data['depth_raw'].dtype}")
    
    # Load colorized depth (for visualization)
    depth_color_path = os.path.join(base_path, 'depth_colorized', f'{capture_name}.png')
    if os.path.exists(depth_color_path):
        data['depth_colorized'] = cv2.imread(depth_color_path)
        print(f"✓ Loaded depth colorized: {data['depth_colorized'].shape}")
    
    # Load CSV depth data
    csv_path = os.path.join(base_path, 'depth_csv', f'{capture_name}.csv')
    if os.path.exists(csv_path):
        data['depth_csv_df'] = pd.read_csv(csv_path, comment='#', 
                                            names=['row', 'col', 'depth_mm'])
        print(f"✓ Loaded CSV: {len(data['depth_csv_df'])} valid depth points")
    
    return data


def csv_to_matrix(depth_csv_df, height=480, width=640):
    """Convert sparse CSV format to full depth matrix"""
    depth_matrix = np.zeros((height, width), dtype=np.uint16)
    
    for _, row in depth_csv_df.iterrows():
        r, c, d = int(row['row']), int(row['col']), int(row['depth_mm'])
        depth_matrix[r, c] = d
    
    return depth_matrix


def analyze_depth_data(depth_matrix):
    """Analyze depth data and print statistics"""
    valid_depths = depth_matrix[depth_matrix > 0]
    
    if len(valid_depths) == 0:
        print("No valid depth data!")
        return
    
    print("\n=== Depth Statistics ===")
    print(f"Valid pixels: {len(valid_depths):,} / {depth_matrix.size:,} ({100*len(valid_depths)/depth_matrix.size:.1f}%)")
    print(f"Min depth: {valid_depths.min()} mm ({valid_depths.min()/1000:.2f} m)")
    print(f"Max depth: {valid_depths.max()} mm ({valid_depths.max()/1000:.2f} m)")
    print(f"Mean depth: {valid_depths.mean():.1f} mm ({valid_depths.mean()/1000:.2f} m)")
    print(f"Median depth: {np.median(valid_depths):.1f} mm ({np.median(valid_depths)/1000:.2f} m)")
    print(f"Std dev: {valid_depths.std():.1f} mm")


def extract_ml_features(depth_matrix, rgb_image):
    """
    Example: Extract simple features for machine learning
    This is just a demo - adapt to your specific ML task
    """
    features = {}
    
    # Depth features
    valid_depths = depth_matrix[depth_matrix > 0]
    if len(valid_depths) > 0:
        features['depth_mean'] = float(valid_depths.mean())
        features['depth_std'] = float(valid_depths.std())
        features['depth_min'] = float(valid_depths.min())
        features['depth_max'] = float(valid_depths.max())
        features['depth_median'] = float(np.median(valid_depths))
        features['valid_pixel_ratio'] = len(valid_depths) / depth_matrix.size
    
    # RGB features
    if rgb_image is not None:
        # Average color
        features['rgb_mean_b'] = float(rgb_image[:,:,0].mean())
        features['rgb_mean_g'] = float(rgb_image[:,:,1].mean())
        features['rgb_mean_r'] = float(rgb_image[:,:,2].mean())
        
        # Intensity
        gray = cv2.cvtColor(rgb_image, cv2.COLOR_BGR2GRAY)
        features['intensity_mean'] = float(gray.mean())
        features['intensity_std'] = float(gray.std())
    
    return features


def main():
    # Path to captured data
    base_path = os.path.expanduser('~/realsense_data')
    
    if not os.path.exists(base_path):
        print(f"No data found at {base_path}")
        print("Please capture some data first using: ./run_capture.sh")
        return
    
    # Find all captures
    rgb_files = glob.glob(os.path.join(base_path, 'rgb', '*.png'))
    
    if not rgb_files:
        print("No captures found!")
        print("Run ./run_capture.sh and press SPACE to capture some data")
        return
    
    print(f"Found {len(rgb_files)} captures\n")
    
    # Process the latest capture
    latest_file = sorted(rgb_files)[-1]
    capture_name = Path(latest_file).stem
    
    print(f"Loading latest capture: {capture_name}\n")
    
    # Load all data
    data = load_capture(base_path, capture_name)
    
    # Convert CSV to matrix (if you prefer working with full matrix)
    if 'depth_csv_df' in data:
        depth_from_csv = csv_to_matrix(data['depth_csv_df'])
        print(f"\n✓ Converted CSV to matrix: {depth_from_csv.shape}")
        
        # Verify it matches raw depth
        if 'depth_raw' in data:
            if np.array_equal(depth_from_csv, data['depth_raw']):
                print("✓ CSV and raw depth match perfectly!")
            else:
                print("⚠ CSV and raw depth differ slightly")
    
    # Analyze depth
    if 'depth_raw' in data:
        analyze_depth_data(data['depth_raw'])
    
    # Extract features
    if 'depth_raw' in data and 'rgb' in data:
        features = extract_ml_features(data['depth_raw'], data['rgb'])
        print("\n=== ML Features ===")
        for key, value in features.items():
            print(f"{key}: {value:.2f}")
    
    # Show visualizations
    if 'rgb' in data:
        cv2.imshow('RGB', data['rgb'])
    
    if 'depth_colorized' in data:
        cv2.imshow('Depth (Colorized)', data['depth_colorized'])
    
    if 'depth_raw' in data:
        # Normalize for display
        depth_norm = data['depth_raw'].copy().astype(float)
        valid_mask = depth_norm > 0
        if valid_mask.any():
            depth_norm[valid_mask] = (depth_norm[valid_mask] - depth_norm[valid_mask].min()) / \
                                      (depth_norm[valid_mask].max() - depth_norm[valid_mask].min()) * 255
        cv2.imshow('Depth (Raw - normalized)', depth_norm.astype(np.uint8))
    
    print("\nPress any key to close windows...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
