import csv
import json
import math
from pathlib import Path


import matplotlib.pyplot as plt
import mplcursors
from matplotlib.animation import FuncAnimation


from backend.gtfs import load_gtfs


ROOT = Path(__file__).resolve().parent.parent
GTFS_DIR = ROOT / "data" / "gtfs"


# Approximating logitude correction for Melb latitude
LON_SCALE = math.cos(math.radians(-37.8))




def get_colour(route):
    colour = route.get("route_color", "")
    return f"#{colour}" if colour else "#888888"




def draw_network(ax, data):
    for operator in ("metro", "vline"):
        print(f"Loading {operator} geometry...")

        # Associating shapes with route ID's
        shape_routes = {}


        for trip in data[operator]["trips"].values():
            shape_id = trip["shape_id"]
            route_id = trip["route_id"]


            if shape_id:
                shape_routes.setdefault(shape_id, set()).add(route_id)


        path = GTFS_DIR / operator / "shapes.txt"


        # GTFS shapes grouped by shape_id
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)


            current_shape = None
            points = []


            def draw_shape(shape_id, coordinates):
                if len(coordinates) < 2:
                    return


                route_ids = shape_routes.get(shape_id, set())


                for route_id in route_ids:
                    route = data[operator]["routes"].get(route_id)


                    if route:
                       colour = get_colour(route)
                       x, y = zip(*coordinates)


                       ax.plot(
                            x, y,
                            color=colour,
                            linewidth=0.65 if operator == "metro" else 0.8,
                            alpha=0.75,
                            zorder=1,
                            )


                for row in reader:
                    shape_id = row["shape_id"]


                    if shape_id != current_shape:
                        if current_shape is not None:
                            draw_shape(current_shape, points)



                        current_shape = shape_id
                        points = []


                    longitude = float(row["shape_pt_lon"])
                    latitude = float(row["shape_pt_lat"])


                    points.append((longitude * LON_SCALE, latitude))


                if current_shape is not None:
                    draw_shape(current_shape, points)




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
        

    cursor = mplcursors.cursor(scatter, hover=True)

        
    @cursor.connect("add")
    def on_hover(selection):
        train = train_info[selection.index]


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


    for train in payload["trains"]:
        operator = train["operator"]
        trip = data[operator]["trips"].get(train["trip_id"])


        route_id = trip["route_id"] if trip else train["route_id"]
        route = data[operator]["routes"].get(route_id, {})


        x_positions.append(train["longitude"] * LON_SCALE)
        y_positions.append(train["latitude"])
        colours.append(get_colour(route))


    scatter.set_offsets(list(zip(x_positions, y_positions)))
    scatter.set_facecolors(colours)


    return scatter


def main():
    print("Loadning GTFS timetable data...")
    data = load_gtfs()


    fig, ax = plt.subplots(figsize=(13, 13))


    fig.patch.set_facecolor("#15151d")
    ax.set_facecolor("#15151d")


    draw_network(ax, data)
    scatter, cursor = draw_trains(ax, data)


    animation = FuncAnimation(
            fig,
            lambda frame: update_trains(scatter, data),
            interval=15000,
            blit=False,
            cache_frame_data=False,
            )


    ax.set_aspect("equal")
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
