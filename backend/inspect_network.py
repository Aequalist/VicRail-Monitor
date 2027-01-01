import csv
import json
import pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import mplcursors
from matplotlib.animation import FuncAnimation
from matplotlib.collections import LineCollection
from pyproj import Transformer
from shapely.geometry import LineString

from backend.gtfs import load_gtfs
from backend.tiles import draw_tiles, load_tiles

plt.rcParams["path.simplify"] = True
plt.rcParams["path.simplify_threshold"] = 0.8

SIMPLIFY_TOLERANCES = (80.0, 20.0, 2.0)


ROOT = Path(__file__).resolve().parent.parent
GTFS_DIR = ROOT / "data" / "gtfs"
CACHE_DIR = ROOT / "data" / "cache"


TRANSFORMER = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)


def get_colour(route):
    colour = route.get("route_color", "")
    return f"#{colour}" if colour else "#888888"


def get_cache_path(operator):
    return CACHE_DIR / f"{operator}_shapes.pkl"


def draw_network(ax, data):
    collections = {tolerance: [] for tolerance in SIMPLIFY_TOLERANCES}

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
            ("EPSG:3857", 3, SIMPLIFY_TOLERANCES),
            *((file.stat().st_mtime_ns, file.stat().st_size) for file in source_files),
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
            colour_segments = {tolerance: {} for tolerance in SIMPLIFY_TOLERANCES}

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

                    for tolerance in SIMPLIFY_TOLERANCES:
                        line = LineString(coordinates).simplify(
                            tolerance,
                            preserve_topology=False,
                        )

                        simplified = list(line.coords)

                        if len(simplified) < 2:
                            continue

                        colour_segments[tolerance].setdefault(colour, []).append(
                            simplified
                        )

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
                    x, y = TRANSFORMER.transform(longitude, latitude)
                    points.append((x, y))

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
        for tolerance, colour_groups in colour_segments.items():
            total_segments = sum(
                    len(segments)
                    for segments in colour_groups.values()
            )

            total_points = sum(
                len(segment)
                for segments in colour_groups.values()
                for segment in segments
            )

            print(
                f"{operator}: {tolerance}m | "
                f"{total_points:,} points | "
                f"{total_segments} segments"
            )

            for colour, segments in colour_groups.items():
                collection = LineCollection(
                    segments,
                    colors=[colour],
                    linewidths=1.5,
                    zorder=3 if operator == "metro" else 2,
                )

                collection.set_visible(tolerance == 20.0)

                if operator == "metro":
                    print(f"Metro colour: {colour}, segments: {len(segments)}")
                ax.add_collection(collection)
                collections[tolerance].append(collection)

        print(f"{operator}: drawing setup {perf_counter() - start:.2f}s")

    return collections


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

        x, y = TRANSFORMER.transform(train["longitude"], train["latitude"])
        x_positions.append(x)
        y_positions.append(y)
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
        s=38,
        edgecolors="white",
        linewidths=0.8,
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

        x, y = TRANSFORMER.transform(train["longitude"], train["latitude"])
        x_positions.append(x)
        y_positions.append(y)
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

    # window = fig.canvas.manager.window

    # window.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
    # window.setStyleSheet("background: transparent;")
    # fig.canvas.setStyleSheet("background: transparent;")

    start = perf_counter()
    network_collections = draw_network(ax, data)

    start = perf_counter()
    fig.canvas.draw()

    scatter, _cursor = draw_trains(ax, data)

    _animation = FuncAnimation(
        fig,
        lambda frame: update_trains(scatter, data),
        interval=15000,
        blit=False,
        cache_frame_data=False,
    )

    ax.set_aspect("equal")
    x_min, y_min = TRANSFORMER.transform(144.4, -38.3)
    x_max, y_max = TRANSFORMER.transform(145.6, -37.4)
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    tile_style = "dark"
    tile_image = draw_tiles(ax, zoom=11, style=tile_style)
    ax.set_axis_off()

    default_xlim = ax.get_xlim()
    default_ylim = ax.get_ylim()

    pan = {
        "active": False,
        "start": None,
        "xlim": None,
        "ylim": None,
        "last_draw": 0,
    }
    
    tile_executor = ThreadPoolExecutor(max_workers=1)
    tile_future = None
    tile_generation = 0
    tile_request_generation = 0

    def refresh_tiles():
        nonlocal tile_future, tile_request_generation

        if tile_future is not None:
            tile_future.cancel()

        tile_request_generation = tile_generation

        xlim = ax.get_xlim()
        ylim = ax.get_ylim()

        viewport_width = xlim[1] - xlim[0]

        if viewport_width > 500_000:
            tile_zoom = 7
        elif viewport_width > 200_000:
            tile_zoom = 8
        elif viewport_width > 80_000:
            tile_zoom = 9
        elif viewport_width > 30_000:
            tile_zoom = 10
        elif viewport_width > 15_000:
            tile_zoom = 11
        elif viewport_width > 8_000:
            tile_zoom = 12
        elif viewport_width > 5_000:
            tile_zoom = 13
        else:
            tile_zoom = 14

        print("Loading tiles for viewport:", xlim, ylim)

        tile_future = tile_executor.submit(
                load_tiles,
                xlim,
                ylim,
                tile_zoom,
                tile_style,
        )

        tile_poll_timer.start()

    def check_tile_load():
        nonlocal tile_future, tile_image

        if tile_future is None or not tile_future.done():
            return

        future = tile_future
        tile_future = None
        tile_poll_timer.stop()

        try:
            result = future.result()
        except Exception as error: # noqa: BLE001
            print(f"Tile loading failed: {error}")
            return

        if result is None or tile_request_generation != tile_generation:
            return

        mosaic, extent = result
        print(f"Tiles loaded: {mosaic.size[0]}x{mosaic.size[1]} pixels")

        new_image = ax.imshow(
                mosaic,
                extent=extent,
                origin="upper",
                zorder=0,
        )

        if tile_image is not None:
            tile_image.remove()

        tile_image = new_image
        print("Basemap update.")
        fig.canvas.draw_idle()

    tile_poll_timer = fig.canvas.new_timer(interval=100)
    tile_poll_timer.add_callback(check_tile_load)

    tile_timer = fig.canvas.new_timer(interval=300)
    tile_timer.add_callback(refresh_tiles)

    def schedule_tile_refresh():
        nonlocal tile_generation

        tile_generation += 1
        tile_timer.stop()
        tile_timer.start()

    ax.format_coord = lambda x, y: ""

    def on_scroll(event):
        if event.inaxes != ax or event.xdata is None:
            return
        factor = 1 / 1.2 if event.button == "up" else 1.2

        xlim = ax.get_xlim()
        ylim = ax.get_ylim()

        current_width = xlim[1] - xlim[0]

        min_width = 5_000
        max_width = 800_000

        factor = min(
                max(factor, min_width / current_width),
                max_width / current_width,
        )

        x = event.xdata
        y = event.ydata

        ax.set_xlim(
            x - (x - xlim[0]) * factor,
            x + (xlim[1] - x) * factor,
        )

        ax.set_ylim(
            y - (y - ylim[0]) * factor,
            y + (ylim[1] - y) * factor,
        )

        viewport_width = xlim[1] - xlim[0]

        if viewport_width > 250000:
            target_tolerance = 80.0
        elif viewport_width > 80000:
            target_tolerance = 20.0
        else:
            target_tolerance = 2.0

        for tolerance, items in network_collections.items():
            visible = tolerance == target_tolerance

            for collection in items:
                collection.set_visible(visible)

        fig.canvas.draw_idle()
        schedule_tile_refresh()

    def on_press(event):
        if event.dblclick and event.button == 1:
            ax.set_xlim(default_xlim)
            ax.set_ylim(default_ylim)

            for tolerance, items in network_collections.items():
                visible = tolerance == 20.0

                for collection in items:
                    collection.set_visible(visible)

            fig.canvas.draw_idle()
            schedule_tile_refresh()
            return

        if event.button == 1 and event.inaxes == ax and not event.dblclick:
            pan["active"] = True
            pan["start"] = (event.x, event.y)
            pan["xlim"] = ax.get_xlim()
            pan["ylim"] = ax.get_ylim()

    def on_motion(event):
        if not pan["active"] or event.x is None or event.y is None:
            return

        dx = event.x - pan["start"][0]
        dy = event.y - pan["start"][1]

        bbox = ax.get_window_extent()

        scale_x = (pan["xlim"][1] - pan["xlim"][0]) / bbox.width
        scale_y = (pan["ylim"][1] - pan["ylim"][0]) / bbox.height

        ax.set_xlim(
                pan["xlim"][0] - dx * scale_x,
                pan["xlim"][1] - dx * scale_x,
        )

        ax.set_ylim(
                pan["ylim"][0] - dy * scale_y,
                pan["ylim"][1] - dy * scale_y,
        )

        now = perf_counter()

        if now - pan["last_draw"] >= 1 / 60:
            pan["last_draw"] = now
            fig.canvas.draw_idle()

    def on_release(event):
        if event.button == 1:
            pan["active"] = False
            fig.canvas.draw_idle()
            schedule_tile_refresh()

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
