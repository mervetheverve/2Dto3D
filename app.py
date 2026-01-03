from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from flask import Flask, Response, render_template, request
from PIL import Image
import trimesh


app = Flask(__name__)


@dataclass
class ConversionSettings:
    max_dimension: int = 256
    xy_scale: float = 1.0
    height_scale: float = 6.0


def _heightmap_from_image(image: Image.Image, settings: ConversionSettings) -> np.ndarray:
    image = image.convert("L")
    image.thumbnail((settings.max_dimension, settings.max_dimension))
    heightmap = np.asarray(image, dtype=np.float32)
    heightmap /= 255.0
    return heightmap


def _build_solid_from_heightmap(
    heightmap: np.ndarray, xy_scale: float, height_scale: float
) -> trimesh.Trimesh:
    rows, cols = heightmap.shape
    x_coords = np.arange(cols, dtype=np.float32) * xy_scale
    y_coords = np.arange(rows, dtype=np.float32) * xy_scale
    x_grid, y_grid = np.meshgrid(x_coords, y_coords)
    top_z = heightmap * height_scale

    top_vertices = np.column_stack(
        [x_grid.ravel(), y_grid.ravel(), top_z.ravel()]
    )
    bottom_vertices = np.column_stack(
        [x_grid.ravel(), y_grid.ravel(), np.zeros(rows * cols, dtype=np.float32)]
    )

    vertices = np.vstack([top_vertices, bottom_vertices])
    top_offset = 0
    bottom_offset = rows * cols

    faces = []

    def vertex_index(r: int, c: int, offset: int) -> int:
        return offset + r * cols + c

    for r in range(rows - 1):
        for c in range(cols - 1):
            v00 = vertex_index(r, c, top_offset)
            v10 = vertex_index(r, c + 1, top_offset)
            v01 = vertex_index(r + 1, c, top_offset)
            v11 = vertex_index(r + 1, c + 1, top_offset)
            faces.append([v00, v10, v11])
            faces.append([v00, v11, v01])

            b00 = vertex_index(r, c, bottom_offset)
            b10 = vertex_index(r, c + 1, bottom_offset)
            b01 = vertex_index(r + 1, c, bottom_offset)
            b11 = vertex_index(r + 1, c + 1, bottom_offset)
            faces.append([b00, b11, b10])
            faces.append([b00, b01, b11])

    for c in range(cols - 1):
        v0 = vertex_index(0, c, top_offset)
        v1 = vertex_index(0, c + 1, top_offset)
        b0 = vertex_index(0, c, bottom_offset)
        b1 = vertex_index(0, c + 1, bottom_offset)
        faces.append([v0, v1, b1])
        faces.append([v0, b1, b0])

        v0 = vertex_index(rows - 1, c, top_offset)
        v1 = vertex_index(rows - 1, c + 1, top_offset)
        b0 = vertex_index(rows - 1, c, bottom_offset)
        b1 = vertex_index(rows - 1, c + 1, bottom_offset)
        faces.append([v0, b1, v1])
        faces.append([v0, b0, b1])

    for r in range(rows - 1):
        v0 = vertex_index(r, 0, top_offset)
        v1 = vertex_index(r + 1, 0, top_offset)
        b0 = vertex_index(r, 0, bottom_offset)
        b1 = vertex_index(r + 1, 0, bottom_offset)
        faces.append([v0, b1, v1])
        faces.append([v0, b0, b1])

        v0 = vertex_index(r, cols - 1, top_offset)
        v1 = vertex_index(r + 1, cols - 1, top_offset)
        b0 = vertex_index(r, cols - 1, bottom_offset)
        b1 = vertex_index(r + 1, cols - 1, bottom_offset)
        faces.append([v0, v1, b1])
        faces.append([v0, b1, b0])

    mesh = trimesh.Trimesh(vertices=vertices, faces=np.array(faces), process=True)
    mesh.remove_duplicate_faces()
    mesh.remove_unreferenced_vertices()
    return mesh


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.post("/api/convert")
def convert_to_stl() -> Response:
    upload = request.files.get("image")
    if upload is None:
        return Response("Missing image file", status=400)

    height_scale = float(request.form.get("height_scale", 6.0))
    xy_scale = float(request.form.get("xy_scale", 1.0))
    max_dimension = int(request.form.get("max_dimension", 256))

    settings = ConversionSettings(
        max_dimension=max_dimension,
        xy_scale=xy_scale,
        height_scale=height_scale,
    )

    image = Image.open(upload.stream)
    heightmap = _heightmap_from_image(image, settings)
    mesh = _build_solid_from_heightmap(heightmap, settings.xy_scale, settings.height_scale)

    stl_bytes = mesh.export(file_type="stl")
    return Response(
        stl_bytes,
        mimetype="application/sla",
        headers={"Content-Disposition": "attachment; filename=heightmap.stl"},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
