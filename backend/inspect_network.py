import csv
import json
import math
from pathlib import Path


import matplotlib.pyplot as plt
import mplcursors
from matplotlib.animation import FuncAnimation
from matplotlib.collections import LineCollection


from backend.gtfs import load_gtfs


ROOT = Path(__file__).resolve().parent.parent
GTFS_DIR = ROOT / "data" / "gtfs"


# Approximating logitude correction for Melb latitude
LON_SCALE = math.cos(math.radians(-37.8))




def get_colour(route):
    colour = route.get("route_color", "")
    return f"#{colour}" if colour else "#888888"




def draw_network(ax, data):
    for operator in ("vline", "metro"):
        print(f"Loading {operator} geometry...")

        # Associating shapes with route ID's
        shape_routes = {}


        for trip in data[operator]["trips"].values():
            shape_id = trip["shape_id"]
            route_id = trip["route_id"]


            if shape_id:
                shape_routes.setdefault(shape_id, set()).add(route_id)


        #Group lines by route colour
        colour_segments = {}


        path = GTFS_DIR / operator / "shapes.txt"


        # GTFS shapes grouped by shape_id
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)


            current_shape = None
            points = []


            def save_shape(shape_id, coordinates):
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


            #Drawing all segments in batches
            for colour, segments in colour_segments.items():
                collection = LineCollection(
                        segments,
                        colors=colour,
                        linewidths=0.9 if operator == "metro" else 0.65,
                        alpha=0.85 if operator == "metro" else 0.45,
                        zorder=2 if operator == "metro" else 1,
                        )


                ax.add_collection(collection)


                print(f"{operator}: {sum(len(s) for s in colour_segments.values())} " "segments loaded")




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


        
        train_info.append({
            "vehicle": train["vehicle_id"],
            "operator": operator.upper(),
            "route": route.get("route_long_name", "Unknown route"),
            "destination": trip["trip_headsign"] if trip else "Unknown",
            "status": train["status"],
            "age": train["age_seconds"],
            })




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


    scatter.train_info =train_info
        

    cursor = mplcursors.cursor(scatter, hover=True)

        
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


        train_info.append({
            "vehicle": train["vehicle_id"],
            "operator": operator.upper(),
            "route": route.get("route_long_name", "Unkown route"),
            "destination": trip["trip_headsign"] if trip else "Unknown",
            "status": train["status"],
            "age": train["age_seconds"],
            })
            

    scatter.set_offsets(list(zip(x_positions, y_positions)))
    scatter.set_facecolors(colours)
    scatter.train_info = train_info


    return scatter


def main():
    print("Loadning GTFS timetable data...")
    data = load_gtfs()


    fig, ax = plt.subplots(figsize=(13, 13))


    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)


    draw_network(ax, data)
    print("Lines drawn:", len(ax.lines))
    scatter, cursor = draw_trains(ax, data)


    animation = FuncAnimation(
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
