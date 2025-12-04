import csv
import os
import numpy as np
import matplotlib.pyplot as plt

path = os.path.expanduser('~/realsensedata/analysis/measurements.csv')

captures = []
est_h = []
act_h = []
est_w = []
act_w = []

with open(path, 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        captures.append(int(row['capture_id']))
        est_h.append(float(row['est_height_cm']))
        est_w.append(float(row['est_weight_kg']))
        act_h.append(float(row['actual_height_cm']))
        act_w.append(float(row['actual_weight_kg']))

est_h = np.array(est_h)
act_h = np.array(act_h)
est_w = np.array(est_w)
act_w = np.array(act_w)

height_err = est_h - act_h
weight_err = est_w - act_w

plt.figure(figsize=(10, 8))

# Height: estimated vs actual
plt.subplot(3, 1, 1)
plt.plot(captures, est_h, 'b.-', label='Estimated height')
plt.plot(captures, act_h, 'g.-', label='Actual height')
plt.ylabel('Height (cm)')
plt.legend()
plt.grid(True)

# Weight: estimated vs actual
plt.subplot(3, 1, 2)
plt.plot(captures, est_w, 'r.-', label='Estimated weight')
plt.plot(captures, act_w, 'g.-', label='Actual weight')
plt.ylabel('Weight (kg)')
plt.legend()
plt.grid(True)

# Errors
plt.subplot(3, 1, 3)
plt.plot(captures, height_err, 'm.-', label='Height error (est-actual)')
plt.plot(captures, weight_err, 'c.-', label='Weight error (est-actual)')
plt.axhline(0, color='k', linewidth=1)
plt.xlabel('Capture ID')
plt.ylabel('Error')
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.show()
