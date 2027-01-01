import json
import math
import time
from email.utils import parsedate_to_datetime
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TILE_CACHE = DATA_DIR / "cache" / "tiles"

TILE_STYLES  = { 
    "light": {
        "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    },
    "dark": {
        "url": "http://localhost:8080/styles/basic-preview/{z}/{x}/{y}.png",
    },
}

WEB_MERCATOR_LIMIT = 20037508.342789244
TILE_SIZE = 256

session = requests.Session()
session.headers.update({"User-Agent": "VicRailMonitor/0.1 (desktop application)"})


def meters_to_tile(x, y, zoom):
    tiles_per_axis = 2**zoom
    world_size = WEB_MERCATOR_LIMIT * 2

    pixel_x = (x + WEB_MERCATOR_LIMIT) / world_size
    pixel_y = (WEB_MERCATOR_LIMIT - y) / world_size

    tile_x = math.floor(pixel_x * tiles_per_axis)
    tile_y = math.floor(pixel_y * tiles_per_axis)
    tile_x = max(0, min(tile_x, tiles_per_axis - 1))
    tile_y = max(0, min(tile_y, tiles_per_axis - 1))

    return tile_x, tile_y


def get_visible_tiles(xlim, ylim, zoom):
    min_x, min_y = meters_to_tile(xlim[0], ylim[1], zoom)
    max_x, max_y = meters_to_tile(xlim[1], ylim[0], zoom)

    tiles = []

    for x in range(min_x, max_x + 1):
        for y in range(min_y, max_y + 1):
            tiles.append((zoom, x, y))

    return tiles


def get_tile(zoom, x, y, style="light"):
    tile_path = TILE_CACHE / style / str(zoom) / str(x) / f"{y}.png"
    metadata_path = tile_path.with_suffix(".json")

    metadata = {}

    if tile_path.exists() and metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())
        if time.time() < metadata.get("expires", 0):
            with Image.open(tile_path) as image:
                return image.copy()

    url = TILE_STYLES[style]["url"].format(z=zoom, x=x, y=y)

    headers = {}

    if metadata.get("etag"):
        headers["If-None-Match"] = metadata["etag"]

    if metadata.get("last_modified"):
        headers["If-Modified-Since"] = metadata["last_modified"]

    response = session.get(url, headers=headers, timeout=10)

    if response.status_code == 304:
        metadata["expires"] = get_expiry(response.headers)
        metadata_path.write_text(json.dumps(metadata))

        with Image.open(tile_path) as image:
            return image.copy()

    response.raise_for_status()

    image = Image.open(BytesIO(response.content)).convert("RGBA")

    tile_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(tile_path)

    metadata = {
        "expires": get_expiry(response.headers),
        "etag": response.headers.get("ETag"),
        "last_modified": response.headers.get("Last-Modified"),
    }

    metadata_path.write_text(json.dumps(metadata))

    return image


def get_expiry(headers):
    now = time.time()

    for directive in headers.get("Cache-Control", "").split(","):
        directive = directive.strip()

        if directive.startswith("max-age="):
            return now + int(directive.split("=", 1)[1])

    expires = headers.get("Expires")

    if expires:
        return parsedate_to_datetime(expires).timestamp()

    return now + 7 * 24 * 60 * 60


def tile_bounds(zoom, x, y):
    world_size = WEB_MERCATOR_LIMIT * 2
    tile_span = world_size / (2**zoom)

    x_min = -WEB_MERCATOR_LIMIT + x * tile_span
    x_max = x_min + tile_span

    y_max = WEB_MERCATOR_LIMIT - y * tile_span
    y_min = y_max - tile_span

    return x_min, x_max, y_min, y_max

def load_tiles(xlim, ylim, zoom, style="light"):
    max_tiles = 100
    if len(visible_tiles := get_visible_tiles(xlim, ylim, zoom)) > max_tiles:
        return None

    if not visible_tiles:
        return None

    min_x = min(x for z, x, y in visible_tiles)
    max_x = max(x for z, x, y in visible_tiles)
    min_y = min(y for z, x, y in visible_tiles)
    max_y = max(y for z, x, y in visible_tiles)

    columns = max_x - min_x +1
    rows = max_y - min_y +1

    mosaic = Image.new(
            "RGBA",
            (columns * TILE_SIZE, rows * TILE_SIZE),
    )

    for z, x, y in visible_tiles:
        tile = get_tile(z, x, y, style)

        mosaic.paste(
                tile,
                ((x - min_x) * TILE_SIZE, (y - min_y) * TILE_SIZE),
        )

    extent = (
            tile_bounds(zoom, min_x, max_y)[0],
            tile_bounds(zoom, max_x, min_y)[1],
            tile_bounds(zoom, min_x, max_y)[2],
            tile_bounds(zoom, min_x, min_y)[3],
    )

    return mosaic, extent

def draw_tiles(ax, zoom, style="light"):
    visible_tiles = get_visible_tiles(
        ax.get_xlim(),
        ax.get_ylim(),
        zoom,
    )

    print("Viewport:", ax.get_xlim(), ax.get_ylim())
    print("Visible tile coordinates:", visible_tiles)

    if not visible_tiles:
        return None

    min_x = min(x for z, x, y in visible_tiles)
    max_x = max(x for z, x, y in visible_tiles)
    min_y = min(y for z, x, y in visible_tiles)
    max_y = max(y for z, x, y in visible_tiles)

    columns = max_x - min_x + 1
    rows = max_y - min_y + 1

    print("Mosaic dimensions:", columns, "x", rows)

    mosaic = Image.new(
        "RGBA",
        (columns * TILE_SIZE, rows * TILE_SIZE),
    )

    for z, x, y in visible_tiles:
        tile = get_tile(z, x, y, style)

        mosaic.paste(
            tile,
            ((x - min_x) * TILE_SIZE, (y - min_y) * TILE_SIZE),
        )

    extent = (
        tile_bounds(zoom, min_x, max_y)[0],
        tile_bounds(zoom, max_x, min_y)[1],
        tile_bounds(zoom, min_x, max_y)[2],
        tile_bounds(zoom, min_x, min_y)[3],
    )

    image = ax.imshow(
        mosaic,
        extent=extent,
        origin="upper",
        zorder=0,
    )

    print(
        f"Basemap: {columns}x{rows} tiles ({len(visible_tiles)} total) at zoom {zoom}"
    )

    return image
