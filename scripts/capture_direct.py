#!/usr/bin/env python3
"""
RealSense Data Capture - Enhanced for Feedbunk Analysis
Uses pyrealsense2 directly with a static ROI and real-time graphs
"""

import pyrealsense2 as rs
import numpy as np
import cv2
import os
from datetime import datetime
import csv
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk


class RealSenseCapture:
    def __init__(self):
        self.outputdir = os.path.expanduser("~/realsensedata")
        self.create_output_dirs()

        # Pipeline setup
        self.pipeline = rs.pipeline()
        self.config = rs.config()
        self.config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
        self.config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)

        self.colorizer = rs.colorizer()
        self.colorizer.set_option(rs.option.color_scheme, 2)  # White to Black
        self.align = rs.align(rs.stream.color)
        self.capturecount = 0

        # ROI parameters (kept for reference)
        self.border_grey_min = np.array([70, 70, 70])
        self.border_grey_max = np.array([100, 100, 103])

        # Analysis storage
        self.depth_measurements = []
        self.actual_depths = []   # Manual input
        self.actual_weights = []  # Manual input
        self.feed_density = 0.751  # kg/liter (used only in rough plots)

        # Weight scale for calibration: W = weight_scale * volume_m3
        self.weight_scale = 2066.383   

        self.log_path = os.path.join(self.outputdir, "analysis", "measurements.csv")
        if not os.path.exists(self.log_path):
            with open(self.log_path, "w") as f:
                f.write("capture_id,est_height_cm,est_weight_kg,actual_height_cm,actual_weight_kg\n")

        print("RealSense Feedbunk Analyzer Ready")
        print("=" * 50)
        print(f"Output: {self.outputdir}")
        print("\nControls:")
        print("SPACE - Capture frame + analyze")
        print("D - Input actual depth (cm)")
        print("W - Input actual weight (kg)")
        print("Q/ESC - Quit")
        print("C - Change color scheme")

    def create_output_dirs(self):
        os.makedirs(os.path.join(self.outputdir, "depth_colorized"), exist_ok=True)
        os.makedirs(os.path.join(self.outputdir, "depth_csv"), exist_ok=True)
        os.makedirs(os.path.join(self.outputdir, "rgb"), exist_ok=True)
        os.makedirs(os.path.join(self.outputdir, "analysis"), exist_ok=True)

    def detect_feedbunk_roi(self, color_image):
        """Static inner rectangular ROI."""
        height, width = color_image.shape[:2]

        static_top = int(height * 0.35)
        static_bottom = int(height * 0.68)

        # Limit ROI horizontally between inner vertical strips
        static_left = int(width * 0.10)
        static_right = int(width * 0.80)

        x = static_left
        w = static_right - static_left
        y = static_top
        h = static_bottom - static_top

        roi = (x, y, w, h)

        mask = np.zeros((height, width), dtype=np.uint8)
        mask[y:y + h, x:x + w] = 255
        return roi, mask

    def analyze_feedbunk_volume(self, depth_image, color_image, roi):
        """
        Estimate average feed height and weight using ALL valid pixels in ROI.

        - Bunk bottom from left/right empty strips.
        - Height map relative to bunk bottom.
        - Pixels with height > 2 cm are treated as feed.
        """
        x, y, w, h = roi

        depth_roi = depth_image[y:y+h, x:x+w].astype(np.float32)
        valid_mask = (depth_roi > 50) & (depth_roi < 4000)
        if np.sum(valid_mask) < w * h * 0.3:
            return 0.0, 0.0, np.zeros((h, w), dtype=np.float32), 0.0

        depth_smoothed = cv2.medianBlur(depth_roi, 5)

        # Floor estimation from left/right empty strips
        strip_w = max(5, w // 12)
        left_strip = depth_smoothed[:, 0:strip_w]
        right_strip = depth_smoothed[:, w-strip_w:w]

        left_valid = left_strip[(left_strip > 50) & (left_strip < 4000)]
        right_valid = right_strip[(right_strip > 50) & (right_strip < 4000)]
        floor_samples = np.concatenate([left_valid, right_valid])

        if floor_samples.size == 0:
            depths_valid = depth_smoothed[valid_mask]
            if depths_valid.size == 0:
                return 0.0, 0.0, np.zeros((h, w), dtype=np.float32), 0.0
            q80 = np.quantile(depths_valid, 0.8)
            floor_samples = depths_valid[depths_valid >= q80]

        bunk_depth_mm = float(np.median(floor_samples))

        # Height map relative to bunk bottom
        height_map = np.maximum(0.0, bunk_depth_mm - depth_smoothed)

        # Feed mask: valid depth and > 2 cm
        feed_mask = valid_mask & (height_map > 20.0)

        if np.count_nonzero(feed_mask) == 0:
            return 0.0, 0.0, height_map, 0.0

        feed_heights = height_map[feed_mask]
        avg_height_cm = np.median(feed_heights) / 10.0

        # Raw geometric volume (for calibration)
        pixel_m = 0.0008  # adjust after calibration if needed
        pixel_area_m2 = pixel_m * pixel_m
        height_m = feed_heights / 1000.0
        volume_m3 = np.sum(height_m * pixel_area_m2)

        # Weight from calibrated scale
        weight_kg = self.weight_scale * volume_m3

        return avg_height_cm, weight_kg, height_map, volume_m3

    def save_depth_csv(self, depth_image, filename):
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Depth data in millimeters'])
            writer.writerow(['Image dimensions', f"{depth_image.shape[1]}x{depth_image.shape[0]}"])
            writer.writerow(['Row', 'Column', 'Depth_mm'])
            height, width = depth_image.shape
            for row in range(height):
                for col in range(width):
                    depth_value = depth_image[row, col]
                    if depth_value > 0:
                        writer.writerow([row, col, depth_value])

    def capture_frame(self, depth_frame, color_frame):
        self.capturecount += 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        basename = f"capture{self.capturecount:04d}_{timestamp}"

        depth_image = np.asanyarray(depth_frame.get_data())
        color_image = np.asanyarray(color_frame.get_data())

        roi, mask = self.detect_feedbunk_roi(color_image)
        avg_height_cm, weight_kg, height_map, volume_m3 = self.analyze_feedbunk_volume(
            depth_image,
            color_image,
            roi
        )

        self.depth_measurements.append(avg_height_cm)

        print(f"Capture {self.capturecount}: ROI={roi}, Height={avg_height_cm:.1f}cm, "
              f"Weight={weight_kg:.2f}kg")
        print(f"DEBUG volume_m3={volume_m3}")

        # Save files
        schemenames = {0: 'jet', 1: 'classic', 2: 'whitetoblack'}
        for schemeid, schemename in schemenames.items():
            self.colorizer.set_option(rs.option.color_scheme, schemeid)
            depth_colorized = self.colorizer.colorize(depth_frame)
            colorized_image = np.asanyarray(depth_colorized.get_data())
            colorized_path = os.path.join(self.outputdir, "depth_colorized",
                                          f"{basename}_{schemename}.png")
            cv2.imwrite(colorized_path, colorized_image)

        csv_path = os.path.join(self.outputdir, "depth_csv", f"{basename}.csv")
        self.save_depth_csv(depth_image, csv_path)

        rgb_path = os.path.join(self.outputdir, "rgb", f"{basename}.png")
        annotated_rgb = color_image.copy()
        x, y, w, h = roi
        cv2.rectangle(annotated_rgb, (x, y), (x + w, y + h), (0, 255, 0), 3)
        cv2.putText(annotated_rgb, f"H:{avg_height_cm:.1f}cm W:{weight_kg:.2f}kg",
                    (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.imwrite(rgb_path, annotated_rgb)

    def input_actual_values(self):
        """Interactive input for ground truth measurements"""
        print("\n--- Enter Actual Measurements ---")
        try:
            actual_depth = float(input("Actual depth (cm) or Enter to skip: "))
            if actual_depth > 0:
                self.actual_depths.append(actual_depth)
                print(f"Recorded actual depth: {actual_depth}cm")
        except:
            pass

        try:
            actual_weight = float(input("Actual weight (kg) or Enter to skip: "))
            if actual_weight >= 0:
                self.actual_weights.append(actual_weight)
                print(f"Recorded actual weight: {actual_weight}kg")
        except:
            pass

    def plot_height_profile(self, height_map):
        """Plot 1D height profile (cm) along bunk length."""
        if height_map.size == 0:
            return
        height_cm = height_map / 10.0
        profile_cm = np.median(height_cm, axis=1)
        x_axis = np.arange(len(profile_cm))
        plt.figure("Height profile")
        plt.clf()
        plt.plot(x_axis, profile_cm, "b-")
        plt.xlabel("Distance along bunk (pixels)")
        plt.ylabel("Feed height (cm)")
        plt.grid(True)
        plt.tight_layout()
        plt.show(block=False)
        plt.pause(0.01)

    def update_graphs(self, avg_height_cm, weight_kg):
        """Update matplotlib graphs."""
        if len(self.depth_measurements) > 1:
            plt.clf()

            plt.subplot(3, 1, 1)
            plt.plot(self.depth_measurements, 'b-', label='Estimated')
            if self.actual_depths:
                plt.plot(self.actual_depths, 'r--', label='Actual')
            plt.ylabel('Depth (cm)')
            plt.legend()
            plt.grid(True)

            plt.subplot(3, 1, 2)
            weights_est = [m * self.feed_density * 0.01 for m in self.depth_measurements]
            plt.plot(weights_est, 'g-', label='Estimated')
            if self.actual_weights:
                plt.plot(self.actual_weights, 'r--', label='Actual')
            plt.ylabel('Weight (kg)')
            plt.legend()
            plt.grid(True)

            n = min(len(self.depth_measurements), len(self.actual_depths))
            if n > 0:
                est = np.array(self.depth_measurements[:n])
                act = np.array(self.actual_depths[:n])
                errors = np.abs(est - act)
                plt.subplot(3, 1, 3)
                plt.plot(range(1, n + 1), errors, 'r-', label='Abs Error')
                plt.ylabel('Error (cm)')
                plt.xlabel('Capture #')
                plt.legend()
                plt.grid(True)

            plt.tight_layout()
            plt.draw()
            plt.pause(0.01)

    def show_height_profile(self, height_map):
        if height_map is None or height_map.size == 0:
            return
        height_cm = height_map / 10.0
        profile_cm = np.median(height_cm, axis=1)
        x_axis = np.arange(len(profile_cm))
        plt.figure("Height profile")
        plt.clf()
        plt.plot(x_axis, profile_cm, "b-")
        plt.xlabel("Distance along bunk (pixels)")
        plt.ylabel("Feed height (cm)")
        plt.grid(True)
        plt.tight_layout()
        plt.show(block=False)
        plt.pause(0.01)

    def start(self):
        print("Starting camera...")
        profile = self.pipeline.start(self.config)
        depth_sensor = profile.get_device().first_depth_sensor()
        depth_scale = depth_sensor.get_depth_scale()
        print(f"Depth Scale: {depth_scale}")
        print("Warming up camera...")
        for _ in range(30):
            self.pipeline.wait_for_frames()
        print("Camera ready!")

    def stop(self):
        self.pipeline.stop()
        cv2.destroyAllWindows()
        plt.close('all')

    def run(self):
        try:
            self.start()
            root = tk.Tk()
            root.title("Analysis Graphs")

            fig, ax = plt.subplots(figsize=(10, 8))
            canvas = FigureCanvasTkAgg(fig, master=root)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

            while True:
                frames = self.pipeline.wait_for_frames()
                aligned_frames = self.align.process(frames)
                depth_frame = aligned_frames.get_depth_frame()
                color_frame = aligned_frames.get_color_frame()
                if not depth_frame or not color_frame:
                    continue

                depth_colorized = self.colorizer.colorize(depth_frame)
                depth_colorized_image = np.asanyarray(depth_colorized.get_data())
                color_image = np.asanyarray(color_frame.get_data())

                roi, mask = self.detect_feedbunk_roi(color_image)
                x, y, w, h = roi

                avg_height_cm, weight_kg, height_map, volume_m3 = self.analyze_feedbunk_volume(
                    np.asanyarray(depth_frame.get_data()),
                    color_image,
                    roi
                )

                self.plot_height_profile(height_map)

                annotated_rgb = color_image.copy()
                cv2.rectangle(annotated_rgb, (x, y), (x + w, y + h), (0, 255, 0), 3)
                cv2.putText(annotated_rgb, f"ROI H:{avg_height_cm:.1f}cm W:{weight_kg:.2f}kg",
                            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                height_cm_full = height_map / 10.0
                feed_mask_roi = (height_cm_full > 2.0).astype(np.uint8)
                full_mask = np.zeros(color_image.shape[:2], dtype=np.uint8)
                full_mask[y:y+h, x:x+w] = feed_mask_roi
                overlay = color_image.copy()
                overlay[full_mask > 0] = (0, 255, 0)

                cv2.imshow("RealSense RGB + ROI", annotated_rgb)
                cv2.imshow("Depth", depth_colorized_image)
                cv2.imshow("Detection Mask", overlay)

                key = cv2.waitKey(1) & 0xFF
                if key == ord(' '):
                    self.capture_frame(depth_frame, color_frame)
                    self.update_graphs(avg_height_cm, weight_kg)
                    self.show_height_profile(height_map)
                elif key in [ord('d'), ord('D')]:
                    self.input_actual_values()
                    self.update_graphs(avg_height_cm, weight_kg)
                elif key == ord('q') or key == 27:
                    break
                elif key in [ord('c'), ord('C')]:
                    schemes = [0, 1, 2, 3, 4, 5, 6, 7, 8]
                    current = int(self.colorizer.get_option(rs.option.color_scheme))
                    next_scheme = (schemes.index(current) + 1) % len(schemes)
                    self.colorizer.set_option(rs.option.color_scheme, schemes[next_scheme])
                    print(f"Color scheme: {schemes[next_scheme]}")

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.stop()


def main():
    capture = RealSenseCapture()
    capture.run()


if __name__ == "__main__":
    main()
