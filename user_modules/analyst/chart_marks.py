# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 12:20 +08:00 harness:Claude
"""Where the values of a chart are in its picture, so the chat can show them under the mouse."""

import functools
import math

MAX_MARKS = 1500
MAX_POINTS_PER_LINE = 300
MAX_TEXT_CHARS = 160


def number_text(value):
    value = float(value)
    if value == int(value) and abs(value) < 1e15:
        return f"{int(value):,}"
    return f"{value:,.2f}" if abs(value) >= 1000 else f"{value:.4g}"


def colour_of(artist):
    from matplotlib.colors import to_hex
    colour = artist.get_color() if hasattr(artist, "get_color") else artist.get_facecolor()
    try:
        return to_hex(colour[0] if getattr(colour, "ndim", 1) == 2 else colour)
    except (ValueError, IndexError):
        return ""


class AxisText:
    """Values as the axis shows them: categories, dates or numbers."""

    def __init__(self, axis):
        from matplotlib import category, dates, ticker
        formatter = axis.get_major_formatter()
        self.name = axis.get_label_text()
        self.short_name = axis.axis_name
        self.is_date = isinstance(formatter, (dates.DateFormatter, dates.AutoDateFormatter, dates.ConciseDateFormatter))
        self.to_date = dates.num2date
        self.labels = {}
        # set_ticklabels() makes a FuncFormatter that looks up the text of each tick
        has_labels = isinstance(formatter, (category.StrCategoryFormatter, ticker.FixedFormatter))
        if has_labels or isinstance(getattr(formatter, "func", None), functools.partial):
            places = axis.get_majorticklocs()
            self.labels = dict(zip(map(float, places), formatter.format_ticks(places)))
        # one label for every whole number: these are categories, and grouped bars sit next to their number
        steps = sorted(self.labels)
        self.reach = 0.5 if all(math.isclose(after - before, 1) for before, after in zip(steps, steps[1:])) else 1e-6
        # pandas counts the months, days or hours itself
        self.pandas_freq = getattr(formatter, "freq", None) if type(formatter).__name__ == "TimeSeries_DateFormatter" else None

    def show(self, value, original=None, named=True):
        if isinstance(original, str) or type(original).__name__ == "Period":
            return self._with_name(str(original))
        nearest = min(self.labels, key=lambda place: abs(place - value), default=None)
        if nearest is not None and abs(nearest - value) < self.reach:
            return self._with_name(self.labels[nearest])
        if self.pandas_freq:
            from pandas import Period
            return self._with_name(str(Period(ordinal=int(value), freq=self.pandas_freq)))
        if self.is_date:
            moment = self.to_date(value)
            return self._with_name(f"{moment:%Y-%m-%d %H:%M}" if moment.hour or moment.minute else f"{moment:%Y-%m-%d}")
        return self._with_name(number_text(value), self.short_name if named else "")

    def _with_name(self, text, fallback=""):
        name = (self.name or fallback).strip()
        return f"{name}: {text}" if name else text


class ChartReader:
    def __init__(self, figure, crop):
        self.figure = figure
        self.crop = crop
        self.marks = []

    def add(self, axes, corners, *lines):
        """corners are in the axes' own numbers"""
        import numpy as np
        places = axes.transData.transform(np.asarray(corners, dtype=float))
        if not np.isfinite(places).all():
            return
        frame = axes.bbox
        low, high = places.min(axis=0), places.max(axis=0)
        if (high < frame.min - 1).any() or (low > frame.max + 1).any():
            return
        low, high = np.clip(low, frame.min, frame.max), np.clip(high, frame.min, frame.max)
        inches = np.array([low, high]) / self.figure.dpi
        across = (inches[:, 0] - self.crop.x0) / self.crop.width
        down = 1 - (inches[:, 1] - self.crop.y0) / self.crop.height
        text = "\n".join(line for line in lines if line)[:MAX_TEXT_CHARS]
        self.marks.append([*(round(float(part), 4) for part in (across[0], down[1], across[1], down[0])), text])

    def read(self):
        for axes in self.figure.axes:
            if not axes.get_visible() or axes.name == "3d" or axes.get_label() == "<colorbar>":
                continue
            self.x_text, self.y_text = AxisText(axes.xaxis), AxisText(axes.yaxis)
            legend = axes.get_legend()
            self.legend = {
                colour_of(handle): label.get_text() for handle, label in zip(legend.legend_handles, legend.get_texts())
            } if legend else {}
            self.read_grids(axes)
            self.read_bars(axes)
            self.read_pies(axes)
            self.read_lines(axes)
            self.read_dots(axes)
        return self.marks[::math.ceil(len(self.marks) / MAX_MARKS) or 1]

    def name_of(self, artist, colour=None):
        label = str(artist.get_label() or "")
        return label if label and not label.startswith("_") else self.legend.get(colour or colour_of(artist), "")

    def read_lines(self, axes):
        import numpy as np
        for line in axes.lines:
            across, up = (np.ma.filled(np.ma.asarray(part, dtype=float), np.nan) for part in line.get_data(orig=False))
            is_error_bar = axes.containers and len(across) <= 3 and str(line.get_label()).startswith("_")
            if line.get_transform() != axes.transData or not line.get_visible() or is_error_bar:
                continue
            originals, name = line.get_xdata(orig=True), self.name_of(line)
            for index in range(0, len(across), math.ceil(len(across) / MAX_POINTS_PER_LINE) or 1):
                point = across[index], up[index]
                if np.isfinite(point).all():
                    original = originals[index] if len(originals) == len(across) else None
                    self.add(axes, [point], name, self.x_text.show(point[0], original), self.y_text.show(point[1]))

    def read_dots(self, axes):
        import numpy as np
        from matplotlib.collections import PathCollection
        from matplotlib.colors import to_hex
        for dots in axes.collections:
            if not isinstance(dots, PathCollection) or dots.get_offset_transform() != axes.transData:
                continue
            points = np.ma.filled(np.ma.asarray(dots.get_offsets(), dtype=float), np.nan)
            colours = dots.get_facecolor()
            for index in range(0, len(points), math.ceil(len(points) / MAX_MARKS) or 1):
                if np.isfinite(points[index]).all():
                    colour = to_hex(colours[index % len(colours)]) if len(colours) else ""
                    x, y = points[index]
                    self.add(axes, [(x, y)], self.name_of(dots, colour), self.x_text.show(x), self.y_text.show(y))

    def read_bars(self, axes):
        from matplotlib.container import BarContainer
        for bars in axes.containers:
            if not isinstance(bars, BarContainer) or not bars.patches:
                continue
            sideways = bars.orientation == "horizontal"
            along, size = (self.y_text, self.x_text) if sideways else (self.x_text, self.y_text)
            spans = [bar.get_bbox().intervaly if sideways else bar.get_bbox().intervalx for bar in bars.patches]
            is_histogram = len(spans) > 1 and math.isclose(spans[0][1], spans[1][0], rel_tol=1e-9, abs_tol=1e-12)
            for bar, (start, end) in zip(bars.patches, spans):
                place = f"{number_text(start)} to {number_text(end)}" if is_histogram and not along.labels and not along.is_date \
                    else along.show((start + end) / 2, named=False)
                value = bar.get_width() if sideways else bar.get_height()
                name = self.name_of(bars, colour_of(bar))
                self.add(axes, bar.get_bbox().get_points(), name, place, size.show(value, named=False))

    def read_pies(self, axes):
        from matplotlib.patches import Wedge
        for slice_ in axes.patches:
            if not isinstance(slice_, Wedge):
                continue
            share = f"{(slice_.theta2 - slice_.theta1) / 360:.1%}"
            hole = slice_.r - slice_.width if slice_.width else 0
            steps = max(1, round((slice_.theta2 - slice_.theta1) / 8))
            # many points per slice, so the nearest one is always in the right slice
            for step in range(steps):
                angle = math.radians(slice_.theta1 + (slice_.theta2 - slice_.theta1) * (step + 0.5) / steps)
                for part in (0.15, 0.5, 0.85):
                    distance = hole + (slice_.r - hole) * part
                    centre = slice_.center
                    self.add(axes, [(centre[0] + distance * math.cos(angle), centre[1] + distance * math.sin(angle))],
                             self.name_of(slice_), share)

    def read_grids(self, axes):
        import numpy as np
        from matplotlib.collections import QuadMesh
        for mesh in axes.collections:
            if isinstance(mesh, QuadMesh):
                corners = mesh.get_coordinates()
                values = np.ma.asarray(mesh.get_array())
                if values.size == (corners.shape[0] - 1) * (corners.shape[1] - 1):
                    self.read_cells(axes, values.reshape(corners.shape[0] - 1, corners.shape[1] - 1), corners[0, :, 0], corners[:, 0, 1])
        for image in axes.images:
            values = np.ma.asarray(image.get_array())
            if values.ndim == 2:
                left, right, bottom, top = image.get_extent()
                first, last = (top, bottom) if image.origin == "upper" else (bottom, top)
                rows, columns = values.shape
                self.read_cells(axes, values, np.linspace(left, right, columns + 1), np.linspace(first, last, rows + 1))

    def read_cells(self, axes, values, across, up):
        import numpy as np
        if values.size > MAX_MARKS:
            return
        for (row, column), value in np.ndenumerate(np.ma.filled(values.astype(float), np.nan)):
            if np.isfinite(value):
                left, right, start, end = across[column], across[column + 1], up[row], up[row + 1]
                self.add(axes, [(left, start), (right, end)], self.x_text.show((left + right) / 2),
                         self.y_text.show((start + end) / 2), number_text(value))


def read_marks(figure, crop):
    """[left, top, right, bottom, text] of each value, as parts of the picture's width and height."""
    return ChartReader(figure, crop).read()
