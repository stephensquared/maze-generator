import math
import random
import tkinter as tk
from collections import deque
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk


def generate_maze(rows: int, cols: int) -> list[list[set[str]]]:
    grid = [[set() for _ in range(cols)] for _ in range(rows)]
    visited = [[False] * cols for _ in range(rows)]

    stack = [(0, 0)]
    visited[0][0] = True

    directions = [("N", -1, 0), ("S", 1, 0), ("E", 0, 1), ("W", 0, -1)]
    opposite = {"N": "S", "S": "N", "E": "W", "W": "E"}

    while stack:
        r, c = stack[-1]
        neighbors = []
        for d, dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not visited[nr][nc]:
                neighbors.append((d, nr, nc))

        if neighbors:
            d, nr, nc = random.choice(neighbors)
            grid[r][c].add(d)
            grid[nr][nc].add(opposite[d])
            visited[nr][nc] = True
            stack.append((nr, nc))
        else:
            stack.pop()

    return grid


def solve_maze(grid: list[list[set[str]]], rows: int, cols: int) -> list[tuple[int, int]]:
    direction_map = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
    goal = (rows - 1, cols - 1)
    queue = deque([(0, 0)])
    came_from: dict[tuple[int, int], tuple[int, int] | None] = {(0, 0): None}

    while queue:
        r, c = queue.popleft()
        if (r, c) == goal:
            break
        for d in grid[r][c]:
            dr, dc = direction_map[d]
            nr, nc = r + dr, c + dc
            if (nr, nc) not in came_from:
                came_from[(nr, nc)] = (r, c)
                queue.append((nr, nc))

    path: list[tuple[int, int]] = []
    node: tuple[int, int] | None = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def draw_path(img: Image.Image, path: list[tuple[int, int]], cell_size: int) -> Image.Image:
    result = img.copy()
    draw = ImageDraw.Draw(result)

    color = "#2255FF"
    line_w = max(2, cell_size // 7)
    dash_len = max(4, cell_size // 3)
    gap_len = max(2, cell_size // 5)

    centers = [
        (c * cell_size + cell_size // 2, r * cell_size + cell_size // 2)
        for r, c in path
    ]

    dist_in_phase = 0.0
    drawing = True

    for i in range(len(centers) - 1):
        x1, y1 = centers[i]
        x2, y2 = centers[i + 1]
        dx, dy = x2 - x1, y2 - y1
        seg_len = math.hypot(dx, dy)
        ux, uy = dx / seg_len, dy / seg_len

        pos = 0.0
        while pos < seg_len:
            phase_len = dash_len if drawing else gap_len
            space = phase_len - dist_in_phase
            end_pos = min(pos + space, seg_len)

            if drawing:
                draw.line(
                    [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end_pos, y1 + uy * end_pos)],
                    fill=color,
                    width=line_w,
                )

            dist_in_phase += end_pos - pos
            pos = end_pos
            if dist_in_phase >= phase_len:
                dist_in_phase = 0.0
                drawing = not drawing

    return result


def _draw_hexagon(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: str) -> None:
    points = [
        (cx + r * math.cos(math.radians(60 * i - 30)),
         cy + r * math.sin(math.radians(60 * i - 30)))
        for i in range(6)
    ]
    draw.polygon(points, fill=color)


def render_maze(
    grid: list[list[set[str]]],
    rows: int,
    cols: int,
    cell_size: int,
    bg_color: str,
    wall_color: str,
) -> Image.Image:
    wt = max(2, cell_size // 10)
    img_w = cols * cell_size + wt
    img_h = rows * cell_size + wt

    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)

    # outer border
    draw.rectangle([0, 0, img_w - 1, wt - 1], fill=wall_color)
    draw.rectangle([0, img_h - wt, img_w - 1, img_h - 1], fill=wall_color)
    draw.rectangle([0, 0, wt - 1, img_h - 1], fill=wall_color)
    draw.rectangle([img_w - wt, 0, img_w - 1, img_h - 1], fill=wall_color)

    for r in range(rows):
        for c in range(cols):
            x = c * cell_size
            y = r * cell_size
            cell = grid[r][c]

            if "S" not in cell:
                draw.rectangle(
                    [x, y + cell_size, x + cell_size + wt, y + cell_size + wt - 1],
                    fill=wall_color,
                )

            if "E" not in cell:
                draw.rectangle(
                    [x + cell_size, y, x + cell_size + wt - 1, y + cell_size + wt],
                    fill=wall_color,
                )

    marker_r = max(3, int(cell_size * 0.35))

    # start: green circle, top-left cell
    scx = cell_size // 2
    scy = cell_size // 2
    draw.ellipse([scx - marker_r, scy - marker_r, scx + marker_r, scy + marker_r], fill="#22CC44")

    # end: red hexagon, bottom-right cell
    ecx = (cols - 1) * cell_size + cell_size // 2
    ecy = (rows - 1) * cell_size + cell_size // 2
    _draw_hexagon(draw, ecx, ecy, marker_r, "#CC2222")

    return img


def validate_inputs(
    width_str: str, height_str: str, cell_size_str: str
) -> tuple[int, int, int]:
    try:
        w = int(width_str)
        h = int(height_str)
        cs = int(cell_size_str)
    except ValueError:
        raise ValueError("Width, Height, and Cell Size must be whole numbers.")

    if not (5 <= w <= 100):
        raise ValueError("Width must be between 5 and 100.")
    if not (5 <= h <= 100):
        raise ValueError("Height must be between 5 and 100.")
    if not (8 <= cs <= 60):
        raise ValueError("Cell Size must be between 8 and 60.")

    return w, h, cs


class MazeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Maze Generator")
        self.resizable(True, True)

        self.bg_color = "#FFFFFF"
        self.wall_color = "#000000"
        self.current_image: Image.Image | None = None
        self.base_image: Image.Image | None = None
        self.photo_image: ImageTk.PhotoImage | None = None
        self._grid: list[list[set[str]]] | None = None
        self._rows = 0
        self._cols = 0
        self._cell_size = 0
        self._path_visible = False

        ttk.Style().configure("TButton", foreground="black")

        self._build_controls()
        self._build_canvas()
        self._build_statusbar()

    def _build_controls(self):
        frame = ttk.Frame(self, padding=8)
        frame.pack(side=tk.TOP, fill=tk.X)

        # --- Background color ---
        ttk.Label(frame, text="Background color:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self._bg_swatch = tk.Label(frame, bg=self.bg_color, width=4, relief=tk.SOLID, bd=1)
        self._bg_swatch.grid(row=0, column=1, padx=(0, 2))
        ttk.Button(frame, text="Pick", command=self._pick_bg).grid(row=0, column=2, padx=(0, 16))

        # --- Wall color ---
        ttk.Label(frame, text="Wall color:").grid(row=1, column=0, sticky=tk.W, padx=(0, 4))
        self._wall_swatch = tk.Label(frame, bg=self.wall_color, width=4, relief=tk.SOLID, bd=1)
        self._wall_swatch.grid(row=1, column=1, padx=(0, 2))
        ttk.Button(frame, text="Pick", command=self._pick_wall).grid(row=1, column=2, padx=(0, 16))

        # --- Width ---
        ttk.Label(frame, text="Width (cells):").grid(row=0, column=3, sticky=tk.W, padx=(0, 4))
        self._width_var = tk.StringVar(value="20")
        ttk.Spinbox(frame, from_=5, to=100, textvariable=self._width_var, width=5).grid(row=0, column=4, padx=(0, 16))

        # --- Height ---
        ttk.Label(frame, text="Height (cells):").grid(row=1, column=3, sticky=tk.W, padx=(0, 4))
        self._height_var = tk.StringVar(value="20")
        ttk.Spinbox(frame, from_=5, to=100, textvariable=self._height_var, width=5).grid(row=1, column=4, padx=(0, 16))

        # --- Cell size ---
        ttk.Label(frame, text="Cell size (px):").grid(row=0, column=5, sticky=tk.W, padx=(0, 4))
        self._cell_size_var = tk.StringVar(value="20")
        ttk.Spinbox(frame, from_=8, to=60, textvariable=self._cell_size_var, width=5).grid(row=0, column=6, padx=(0, 16))

        # --- Buttons ---
        ttk.Button(frame, text="Generate", command=self.on_generate).grid(row=1, column=5, columnspan=2, padx=(0, 16))
        self._solve_btn = ttk.Button(frame, text="Solve", command=self.on_solve)
        self._solve_btn.grid(row=0, column=7, padx=(0, 4))
        ttk.Button(frame, text="Save PNG", command=self.on_save).grid(row=1, column=7, padx=(0, 4))

    def _build_canvas(self):
        frame = ttk.Frame(self)
        frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self._canvas = tk.Canvas(frame, bg="#CCCCCC", cursor="crosshair")
        hbar = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self._canvas.xview)
        vbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self._canvas.yview)
        self._canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)

        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _build_statusbar(self):
        self._status_var = tk.StringVar(value="Ready — enter dimensions and click Generate.")
        bar = ttk.Label(self, textvariable=self._status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(4, 2))
        bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _pick_bg(self):
        result = colorchooser.askcolor(color=self.bg_color, title="Choose background color")
        if result[1]:
            self.bg_color = result[1]
            self._bg_swatch.config(bg=self.bg_color)

    def _pick_wall(self):
        result = colorchooser.askcolor(color=self.wall_color, title="Choose wall color")
        if result[1]:
            self.wall_color = result[1]
            self._wall_swatch.config(bg=self.wall_color)

    def on_generate(self):
        try:
            cols, rows, cell_size = validate_inputs(
                self._width_var.get(),
                self._height_var.get(),
                self._cell_size_var.get(),
            )
        except ValueError as e:
            messagebox.showerror("Invalid Input", str(e))
            return

        self._status_var.set("Generating…")
        self.update_idletasks()

        grid = generate_maze(rows, cols)
        img = render_maze(grid, rows, cols, cell_size, self.bg_color, self.wall_color)

        self._grid = grid
        self._rows = rows
        self._cols = cols
        self._cell_size = cell_size
        self._path_visible = False
        self._solve_btn.config(text="Solve")
        self.base_image = img
        self.current_image = img
        self.photo_image = ImageTk.PhotoImage(img)

        self._canvas.delete("all")
        self._canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
        self._canvas.config(scrollregion=self._canvas.bbox("all"))

        self._status_var.set(f"Generated {cols}×{rows} maze ({img.width}×{img.height} px). Click Save PNG to export.")

    def on_solve(self):
        if self._grid is None:
            messagebox.showinfo("No Maze", "Generate a maze first.")
            return

        self._path_visible = not self._path_visible

        if self._path_visible:
            self._status_var.set("Solving…")
            self.update_idletasks()
            path = solve_maze(self._grid, self._rows, self._cols)
            img = draw_path(self.base_image, path, self._cell_size)
            self._solve_btn.config(text="Hide Path")
            self._status_var.set(f"Solution drawn — {len(path)} cells in path.")
        else:
            img = self.base_image
            self._solve_btn.config(text="Solve")
            self._status_var.set("Path hidden.")

        self.current_image = img
        self.photo_image = ImageTk.PhotoImage(img)
        self._canvas.delete("all")
        self._canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
        self._canvas.config(scrollregion=self._canvas.bbox("all"))

    def on_save(self):
        if self.current_image is None:
            messagebox.showinfo("No Maze", "Generate a maze first.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("All files", "*.*")],
            title="Save maze as PNG",
        )
        if not path:
            return

        try:
            self.current_image.save(path)
            self._status_var.set(f"Saved to {path}")
        except Exception as e:
            messagebox.showerror("Save Failed", str(e))


def main():
    app = MazeApp()
    app.geometry("800x600")
    app.mainloop()


if __name__ == "__main__":
    main()
