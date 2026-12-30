import csv
import matplotlib.pyplot as plt
from collections import defaultdict


path = "data/gtfs/metro/shapes.txt"
shapes = defaultdict(list)


with open(path, encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file):
        shapes[row["shape_id"]].append((
            float(row["shape_pt_lon"]),
            float(row["shape_pt_lat"])
            ))


    fig, ax = plt.subplots(figsize=(12, 12))


    for points in shapes.values():
        if len(points) < 2:
            continue


        x, y = zip(*points)
        ax.plot(x, y, linewidth=0.35, alpha=0.35)


    ax.set_aspect("equal")
    ax.set_title("Melbourne Metro GTFS Shapes")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.2)


    plt.show()
