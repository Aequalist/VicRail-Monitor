import csv
import json
import math
import pickle
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import mplcursors
from matplotlib.animation import FuncAnimation
from matplotlib.backends.qt_compat import QtCore
from matplotlib.collections import LineCollection

from backend.gtfs import load_gtfs



plt.rcParams["path.simplify"] = True
plt.rcParams["path.simplify_threshold"] = 0.8


ROOT = Path(__file__).resolve().parent.parent
GTFS_DIR = ROOT / "data" / "gtfs"
CACHE_DIR = ROOT / "data" / "cache"


# Approximating logitude correction for Melb latitude
LON_SCALE = math.cos(math.radians(-37.8))


def get_colour(route):
    colour = route.get("route_color", "")
    return f"#{colour}" if colour else "#888888"


def get_cache_path(operator):
    return CACHE_DIR / f"{operator}_shapes.pkl"


def draw_network(ax, data):
    for operator in ("vline", "metro"):
        print(f"Loading {operator} geometry...")

        path = GTFS_DIR / operator / "shapes.txt"
        cache_path = get_cache_path(operator)

        # Check if source GTFS files changed
        source_files = [
            path,
            GTFS_DIR / operator / "routes.txt",
            GTFS_DIR / operator / "trips.txt",
        ]
        source_signature = [
            (file.stat().st_mtime_ns, file.stat().st_size) for file in source_files
        ]

        # Load cached geometry if valid
        start = perf_counter()

        if cache_path.exists():
            with cache_path.open("rb") as file:
                cached = pickle.load(file)

            if cached["signature"] == source_signature:
                colour_segments = cached["colour_segments"]
                print(f"{operator}: loaded geometry from cache")
            else:
                colour_segments = None
        else:
            colour_segments = None

        print(f"{operator}: cache loading {perf_counter() - start:.2f}s")

        # Rebuild geometry if cache missing or outdated
        if colour_segments is None:
            print(f"{operator}: building geometry cache...")

            # Associating shapes with route ID's
            shape_routes = {}

            for trip in data[operator]["trips"].values():
                shape_id = trip["shape_id"]
                route_id = trip["route_id"]

                if shape_id:
                    shape_routes.setdefault(shape_id, set()).add(route_id)

            # Group lines by route colour
            colour_segments = {}

            def save_shape(
                shape_id,
                coordinates,
                shape_routes=shape_routes,
                operator=operator,
                colour_segments=colour_segments,
            ):
                if len(coordinates) < 2:
                    return

                route_ids = shape_routes.get(shape_id, set())
                used_colours = set()

                for route_id in route_ids:
                    route = data[operator]["routes"].get(route_id)

                    if not route:
                        continue

                    if route.get("route_short_name") == "Replacement Bus":
                        continue

                    colour = get_colour(route)

                    # Don't draw same geometry twice
                    if colour in used_colours:
                        continue

                    used_colours.add(colour)
                    colour_segments.setdefault(colour, []).append(coordinates)

            with path.open(encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)

                current_shape = None
                points = []

                for row in reader:
                    shape_id = row["shape_id"]

                    if shape_id != current_shape:
                        if current_shape is not None:
                            save_shape(current_shape, points)

                        current_shape = shape_id
                        points = []

                    longitude = float(row["shape_pt_lon"])
                    latitude = float(row["shape_pt_lat"])

                    points.append((longitude * LON_SCALE, latitude))

                # Draw final shape
                if current_shape is not None:
                    save_shape(current_shape, points)

            # Save processed geometry
            CACHE_DIR.mkdir(parents=True, exist_ok=True)

            with cache_path.open("wb") as file:
                pickle.dump(
                    {"signature": source_signature, "colour_segments": colour_segments},
                    file,
                    protocol=pickle.HIGHEST_PROTOCOL,
                )

            print(f"{operator}: cache created")

            print(f"{operator}: geometry ready in {perf_counter() - start:.2f}s")

        # Draw geometry
        start = perf_counter()

        # Drawing all segments in batches
        for colour, segments in colour_segments.items():
            collection = LineCollection(
                segments,
                colors=colour,
                linewidths=0.9 if operator == "metro" else 0.65,
                alpha=0.85 if operator == "metro" else 0.45,
                zorder=2 if operator == "metro" else 1,
            )

            ax.add_collection(collection)

        print(f"{operator}: rendering {perf_counter() - start:.2f}s")

        total_segments = sum(len(s) for s in colour_segments.values())

        print(f"{operator}: {total_segments} segments loaded")
        print(f"{operator}: rendering {perf_counter() - start:.2f}s")


def draw_trains(ax, data):
    with (ROOT / "data" / "trains.json").open() as file:
        payload = json.load(file)

    x_positions = []
    y_positions = []
    colours = []
    train_info = []

    for train in payload["trains"]:
        operator = train["operator"]
        trip = data[operator]["trips"].get(train["trip_id"])

        route_id = trip["route_id"] if trip else train["route_id"]
        route = data[operator]["routes"].get(route_id, {})

        x_positions.append(train["longitude"] * LON_SCALE)
        y_positions.append(train["latitude"])
        colours.append(get_colour(route))

        train_info.append(
            {
                "vehicle": train["vehicle_id"],
                "operator": operator.upper(),
                "route": route.get("route_long_name", "Unknown route"),
                "destination": trip["trip_headsign"] if trip else "Unknown",
                "status": train["status"],
                "age": train["age_seconds"],
            }
        )

    scatter = ax.scatter(
        x_positions,
        y_positions,
        c=colours,
        marker="o",
        s=25,
        edgecolors="white",
        linewidths=0.5,
        zorder=5,
    )

    scatter.train_info = train_info

    cursor = mplcursors.cursor(scatter, hover=mplcursors.HoverMode.Transient)

    @cursor.connect("add")
    def on_hover(selection):
        train = scatter.train_info[selection.index]

        selection.annotation.set_text(
            f"{train['vehicle']}\n"
            f"{train['operator']}\n"
            f"{train['route']}\n"
            f"To: {train['destination']}\n"
            f"Status: {train['status']}\n"
            f"Updated: {train['age']:.0f}s ago"
        )

        selection.annotation.get_bbox_patch().set(
            facecolor="#20202a",
            edgecolor="#aaaaaa",
            alpha=0.95,
        )

        selection.annotation.set_color("white")
        selection.annotation.set_fontsize(9)

    print(f"Plotted {len(payload['trains'])} live trains")

    return scatter, cursor


def update_trains(scatter, data):
    with (ROOT / "data" / "trains.json").open() as file:
        payload = json.load(file)

    x_positions = []
    y_positions = []
    colours = []
    train_info = []

    for train in payload["trains"]:
        operator = train["operator"]
        trip = data[operator]["trips"].get(train["trip_id"])

        route_id = trip["route_id"] if trip else train["route_id"]
        route = data[operator]["routes"].get(route_id, {})

        x_positions.append(train["longitude"] * LON_SCALE)
        y_positions.append(train["latitude"])
        colours.append(get_colour(route))

        train_info.append(
            {
                "vehicle": train["vehicle_id"],
                "operator": operator.upper(),
                "route": route.get("route_long_name", "Unkown route"),
                "destination": trip["trip_headsign"] if trip else "Unknown",
                "status": train["status"],
                "age": train["age_seconds"],
            }
        )

    scatter.set_offsets(list(zip(x_positions, y_positions)))
    scatter.set_facecolors(colours)
    scatter.train_info = train_info

    return (scatter,)


def main():
    print("Loadning GTFS timetable data...")
    start = perf_counter()
    data = load_gtfs()
    print(f"GTFS loading: {perf_counter() - start:.2f}s")

    fig, ax = plt.subplots(figsize=(10, 10), dpi=80)

    fig.patch.set_facecolor("#222222")
    fig.patch.set_alpha(1.0)

    ax.set_facecolor("#222222")
    ax.patch.set_alpha(1.0)

    window = fig.canvas.manager.window 

    #window.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
    #window.setStyleSheet("background: transparent;")
    #fig.canvas.setStyleSheet("background: transparent;")

    start = perf_counter()
    draw_network(ax, data)
    start = perf_counter()
    fig.canvas.draw()
    print(f"Canvas rendering: {perf_counter() - start:.2f}s")
    print(f"Network drawing: {perf_counter() - start:.2f}s")

    scatter, _cursor = draw_trains(ax, data)

    _animation = FuncAnimation(
        fig,
        lambda frame: update_trains(scatter, data),
        interval=15000,
        blit=False,
        cache_frame_data=False,
    )

    ax.set_aspect("equal")
    ax.set_xlim(144.4 * LON_SCALE, 145.6 * LON_SCALE)
    ax.set_ylim(-38.3, -37.4)
    ax.set_axis_off()

    default_xlim = ax.get_xlim()
    default_ylim = ax.get_ylim()

    pan = {"active": False, "start": None, "xlim": None, "ylim": None}

    ax.format_coord = lambda x, y: ""

    def on_scroll(event):
        if event.inaxes != ax or event.xdata is None:
            return

        factor = 1 / 1.2 if event.button == "up" else 1.2

        xlim = ax.get_xlim()
        ylim = ax.get_ylim()

        x = event.xdata
        y = event.ydata

        ax.set_xlim(x - (x - xlim[0]) * factor, x + (xlim[1] - x) * factor)

        ax.set_ylim(y - (y - ylim[0]) * factor, y + (ylim[1] - y) * factor)

        fig.canvas.draw_idle()

    def on_press(event):
        if event.dblclick and event.button == 1:
            ax.set_xlim(default_xlim)
            ax.set_ylim(default_ylim)
            fig.canvas.draw_idle()
            return

        if event.button == 1 and event.inaxes == ax and not event.dblclick:
            pan["active"] = True
            pan["start"] = (event.xdata, event.ydata)
            pan["xlim"] = ax.get_xlim()
            pan["ylim"] = ax.get_ylim()

    def on_motion(event):
        if not pan["active"] or event.inaxes != ax:
            return

        dx = event.xdata - pan["start"][0]
        dy = event.ydata - pan["start"][1]

        ax.set_xlim(pan["xlim"][0] - dx, pan["xlim"][1] - dx)

        ax.set_ylim(pan["ylim"][0] - dy, pan["ylim"][1] - dy)

        fig.canvas.draw_idle()

    def on_release(event):
        if event.button == 1:
            pan["active"] = False

    fig.canvas.mpl_connect("scroll_event", on_scroll)
    fig.canvas.mpl_connect("button_press_event", on_press)
    fig.canvas.mpl_connect("motion_notify_event", on_motion)
    fig.canvas.mpl_connect("button_release_event", on_release)

    plt.title(
        "Victorian Rail Network",
        color="white",
        fontsize=16,
        pad=18,
    )

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
