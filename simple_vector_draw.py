"""A tiny, dependency-free vector drawing app built with Tkinter.

Run with: python simple_vector_draw.py
"""

import json
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk
from xml.sax.saxutils import escape


class SimpleVectorDraw:
    def __init__(self, root):
        self.root = root
        self.root.title("Simple Vector Draw")
        self.root.geometry("1000x700")

        self.objects = []
        self.tool = tk.StringVar(value="freehand")
        self.color = "#1f2937"
        self.filled = tk.BooleanVar(value=False)
        self.line_width = tk.IntVar(value=3)
        self.start = None
        self.draft = None

        toolbar = ttk.Frame(root, padding=8)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(toolbar, text="Tool:").pack(side=tk.LEFT, padx=(0, 5))
        for label, value in (
            ("Freehand", "freehand"),
            ("Line", "line"),
            ("Rectangle", "rectangle"),
            ("Ellipse", "ellipse"),
            ("Text", "text"),
        ):
            ttk.Radiobutton(toolbar, text=label, value=value, variable=self.tool).pack(
                side=tk.LEFT, padx=3
            )

        ttk.Button(toolbar, text="Color", command=self.choose_color).pack(
            side=tk.LEFT, padx=(12, 4)
        )
        self.color_chip = tk.Label(toolbar, bg=self.color, width=3, relief=tk.SUNKEN)
        self.color_chip.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(toolbar, text="Fill shapes", variable=self.filled).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Label(toolbar, text="Width:").pack(side=tk.LEFT, padx=(8, 3))
        ttk.Spinbox(toolbar, from_=1, to=30, width=4, textvariable=self.line_width).pack(
            side=tk.LEFT
        )

        ttk.Button(toolbar, text="Undo", command=self.undo).pack(side=tk.RIGHT, padx=3)
        ttk.Button(toolbar, text="Clear", command=self.clear).pack(side=tk.RIGHT, padx=3)
        ttk.Button(toolbar, text="Export SVG", command=self.export_svg).pack(
            side=tk.RIGHT, padx=3
        )
        ttk.Button(toolbar, text="Save project", command=self.save_project).pack(
            side=tk.RIGHT, padx=3
        )
        ttk.Button(toolbar, text="Open project", command=self.open_project).pack(
            side=tk.RIGHT, padx=3
        )

        self.canvas = tk.Canvas(root, bg="white", highlightthickness=1, highlightbackground="#cbd5e1")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        ttk.Label(
            root,
            text="Choose a tool and draw on the white canvas. Save projects as JSON or export them as SVG.",
            padding=(8, 0, 8, 8),
        ).pack(side=tk.BOTTOM, anchor=tk.W)

    def choose_color(self):
        selected = colorchooser.askcolor(color=self.color, title="Choose drawing color")[1]
        if selected:
            self.color = selected
            self.color_chip.configure(bg=self.color)

    def on_press(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if self.tool.get() == "text":
            text = simpledialog.askstring("Add text", "Text to place on the canvas:", parent=self.root)
            if text:
                self.objects.append({"type": "text", "coords": [x, y], "text": text, "color": self.color})
                self.redraw()
            return

        self.start = (x, y)
        kind = self.tool.get()
        coords = [x, y] if kind == "freehand" else [x, y, x, y]
        fill = self.color if self.filled.get() and kind in ("rectangle", "ellipse") else None
        self.draft = {
            "type": kind,
            "coords": coords,
            "color": self.color,
            "width": self.safe_width(),
            "fill": fill,
        }

    def on_drag(self, event):
        if not self.draft:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if self.draft["type"] == "freehand":
            self.draft["coords"].extend([x, y])
        else:
            self.draft["coords"][2:] = [x, y]
        self.redraw()

    def on_release(self, event):
        if not self.draft:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if self.draft["type"] == "freehand":
            self.draft["coords"].extend([x, y])
        else:
            self.draft["coords"][2:] = [x, y]
        coords = self.draft["coords"]
        if self.draft["type"] == "freehand":
            valid = len(coords) >= 4
        else:
            valid = abs(coords[2] - coords[0]) + abs(coords[3] - coords[1]) > 2
        if valid:
            self.objects.append(self.draft)
        self.draft = None
        self.start = None
        self.redraw()

    def safe_width(self):
        try:
            return max(1, min(30, int(self.line_width.get())))
        except (ValueError, tk.TclError):
            return 3

    def undo(self):
        if self.objects:
            self.objects.pop()
            self.redraw()

    def clear(self):
        if self.objects and messagebox.askyesno("Clear canvas", "Remove all drawings?", parent=self.root):
            self.objects.clear()
            self.redraw()

    def draw_object(self, obj):
        kind = obj["type"]
        coords = obj["coords"]
        color = obj.get("color", "#1f2937")
        width = obj.get("width", 3)
        if kind == "freehand":
            if len(coords) >= 4:
                self.canvas.create_line(*coords, fill=color, width=width, capstyle=tk.ROUND, joinstyle=tk.ROUND)
        elif kind == "line":
            self.canvas.create_line(*coords, fill=color, width=width, capstyle=tk.ROUND)
        elif kind in ("rectangle", "ellipse"):
            x1, y1, x2, y2 = coords
            bounds = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
            fill = obj.get("fill") or ""
            if kind == "rectangle":
                self.canvas.create_rectangle(*bounds, outline=color, fill=fill, width=width)
            else:
                self.canvas.create_oval(*bounds, outline=color, fill=fill, width=width)
        elif kind == "text":
            x, y = coords
            self.canvas.create_text(x, y, text=obj.get("text", ""), anchor="nw", fill=color, font=("Arial", 20))

    def redraw(self):
        self.canvas.delete("all")
        for obj in self.objects:
            self.draw_object(obj)
        if self.draft:
            self.draw_object(self.draft)

    def save_project(self):
        path = filedialog.asksaveasfilename(
            title="Save drawing project",
            defaultextension=".json",
            filetypes=[("Vector drawing project", "*.json")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as file:
                json.dump({"version": 1, "objects": self.objects}, file, indent=2)

    def open_project(self):
        path = filedialog.askopenfilename(
            title="Open drawing project",
            filetypes=[("Vector drawing project", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            objects = data["objects"]
            valid_types = {"freehand", "line", "rectangle", "ellipse", "text"}
            if not isinstance(objects, list) or any(obj.get("type") not in valid_types for obj in objects):
                raise ValueError("This file is not a supported drawing project.")
            self.objects = objects
            self.redraw()
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            messagebox.showerror("Could not open project", str(error), parent=self.root)

    def export_svg(self):
        path = filedialog.asksaveasfilename(
            title="Export drawing as SVG",
            defaultextension=".svg",
            filetypes=[("SVG vector image", "*.svg")],
        )
        if not path:
            return
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        elements = []
        for obj in self.objects:
            kind, coords = obj["type"], obj["coords"]
            color = escape(obj.get("color", "#1f2937"), {'"': "&quot;"})
            stroke_width = obj.get("width", 3)
            if kind == "freehand" and len(coords) >= 4:
                points = " ".join(f"{coords[i]},{coords[i + 1]}" for i in range(0, len(coords), 2))
                elements.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>')
            elif kind == "line":
                x1, y1, x2, y2 = coords
                elements.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{stroke_width}"/>')
            elif kind in ("rectangle", "ellipse"):
                x1, y1, x2, y2 = coords
                left, top = min(x1, x2), min(y1, y2)
                w, h = abs(x2 - x1), abs(y2 - y1)
                fill = escape(obj.get("fill") or "none", {'"': "&quot;"})
                if kind == "rectangle":
                    elements.append(f'<rect x="{left}" y="{top}" width="{w}" height="{h}" fill="{fill}" stroke="{color}" stroke-width="{stroke_width}"/>')
                else:
                    elements.append(f'<ellipse cx="{left + w / 2}" cy="{top + h / 2}" rx="{w / 2}" ry="{h / 2}" fill="{fill}" stroke="{color}" stroke-width="{stroke_width}"/>')
            elif kind == "text":
                x, y = coords
                text = escape(obj.get("text", ""))
                elements.append(f'<text x="{x}" y="{y + 20}" fill="{color}" font-family="Arial" font-size="20">{text}</text>')
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
            + "\n".join(elements)
            + "\n</svg>\n"
        )
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(svg)
        except OSError as error:
            messagebox.showerror("Could not export SVG", str(error), parent=self.root)


if __name__ == "__main__":
    app_root = tk.Tk()
    SimpleVectorDraw(app_root)
    app_root.mainloop()
