import csv
import numpy as np
import matplotlib.pyplot as plt
import os

log_path = os.path.expanduser("~/realsensedata/analysis/measurements.csv")

captures = []
est_h = []
act_h = []
est_w = []
act_w = []

with open(log_path, "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        try:
            cid = int(row["capture_id"])
        except ValueError:
            continue
        eh = float(row["est_height_cm"])
        ew = float(row["est_weight_kg"])
        ah = float(row["actual_height_cm"]) if row["actual_height_cm"] != "nan" else np.nan
        aw = float(row["actual_weight_kg"]) if row["actual_weight_kg"] != "nan" else np.nan

        captures.append(cid)
        est_h.append(eh)
        est_w.append(ew)
        act_h.append(ah)
        act_w.append(aw)

captures = np.array(captures)
est_h = np.array(est_h)
est_w = np.array(est_w)
act_h = np.array(act_h)
act_w = np.array(act_w)

# Height error (only where actual is available)
mask_h = ~np.isnan(act_h)
height_err = est_h[mask_h] - act_h[mask_h]

# Weight error
mask_w = ~np.isnan(act_w)
weight_err = est_w[mask_w] - act_w[mask_w]

plt.figure(figsize=(10, 8))

# 1) Height: estimated vs actual
plt.subplot(3,1,1)
plt.plot(captures[mask_h], act_h[mask_h], "g.-", label="Actual height")
plt.plot(captures[mask_h], est_h[mask_h], "b.-", label="Estimated height")
plt.ylabel("Height (cm)")
plt.legend()
plt.grid(True)

# 2) Weight: estimated vs actual
plt.subplot(3,1,2)
plt.plot(captures[mask_w], act_w[mask_w], "g.-", label="Actual weight")
plt.plot(captures[mask_w], est_w[mask_w], "r.-", label="Estimated weight")
plt.ylabel("Weight (kg)")
plt.legend()
plt.grid(True)

# 3) Error graphs
plt.subplot(3,1,3)
plt.plot(captures[mask_h], height_err, "b.-", label="Height error (est - actual)")
plt.plot(captures[mask_w], weight_err, "r.-", label="Weight error (est - actual)")
plt.axhline(0, color="k", linewidth=1)
plt.xlabel("Capture #")
plt.ylabel("Error")
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.show()
