# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-29 19:25 +08:00 harness:Antigravity
"""Render clean, publication-grade PNG charts using matplotlib's thread-safe OO API."""

import io
import json
import logging
import math
from functools import cache
from pathlib import Path

import pymupdf

from .formats import DocumentError

try:
    import matplotlib
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.font_manager import fontManager
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

PALETTE = [
    "#2563EB",
    "#10B981",
    "#F59E0B",
    "#EF4444",
    "#8B5CF6",
    "#06B6D4",
    "#EC4899",
    "#84CC16",
]

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:30 +08:00 harness:Claude
@cache
def add_chinese_font():
    """matplotlib brings no Chinese, Japanese or Korean letters. PyMuPDF has a font with them."""
    path = Path(matplotlib.get_cachedir()) / "documents-cjk.ttf"
    if not path.exists():
        path.write_bytes(pymupdf.Font("cjk").buffer)
    fontManager.addfont(path)
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # it reports the missing bold for each chart
    name = fontManager.ttflist[-1].name
    matplotlib.rcParams["font.family"] = [*matplotlib.rcParams["font.family"], name]


CHART_TYPES = {"bar", "hbar", "stacked_bar", "line", "area", "scatter", "pie", "donut", "hist"}


def _to_float(value, field="data value"):
    if isinstance(value, bool) or value is None:
        raise DocumentError(f"Expected numeric {field}.")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise DocumentError(f"Expected numeric {field}, got {value!r}.") from error
    if not math.isfinite(number):
        raise DocumentError(f"Chart {field} must be finite numbers.")
    return number


def _to_float_list(values, field="values", limit=500):
    if not isinstance(values, list) or not values:
        raise DocumentError(f"Provide a non-empty list for {field}.")
    if len(values) > limit:
        raise DocumentError(f"Chart supports up to {limit} data points per series.")
    return [_to_float(item, field) for item in values]


def _normalize_payload(raw_data, chart_type):
    if isinstance(raw_data, str):
        stripped = raw_data.strip()
        if not stripped:
            raise DocumentError("Provide JSON chart data.")
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError as error:
            raise DocumentError(f"Invalid JSON in chart data: {error.msg}.") from error
    elif isinstance(raw_data, dict):
        payload = dict(raw_data)
    elif isinstance(raw_data, list):
        payload = {"values": raw_data}
    else:
        raise DocumentError("Provide chart data as a JSON object.")

    # Shorthand mapping: {"Jan": 10, "Feb": 20}
    reserved = {"labels", "values", "series", "x", "y", "points", "bins", "subtitle",
                "show_values", "colors", "width", "height", "ylim", "grid"}
    if isinstance(payload, dict) and payload and not (set(payload) & reserved):
        payload = {
            "labels": [str(key) for key in payload.keys()],
            "values": list(payload.values()),
        }
    return payload


def _extract_series(payload):
    if "series" in payload:
        raw_series = payload["series"]
        if not isinstance(raw_series, list) or not raw_series:
            raise DocumentError("Chart 'series' must be a non-empty list.")
        if len(raw_series) > 12:
            raise DocumentError("Chart supports up to 12 series.")
        series = []
        for idx, item in enumerate(raw_series, 1):
            if not isinstance(item, dict):
                raise DocumentError("Each chart series must be an object.")
            name = str(item.get("name") or f"Series {idx}")[:60]
            values = _to_float_list(item.get("values"), f"series '{name}' values")
            series.append({"name": name, "values": values})
        return series
    if "values" in payload:
        return [{"name": "", "values": _to_float_list(payload["values"])}]
    if "y" in payload:
        return [{"name": "", "values": _to_float_list(payload["y"], "y")}]
    raise DocumentError("Provide 'values' or 'series' in chart data.")


def _format_value(number):
    if abs(number - round(number)) < 1e-6:
        return f"{int(round(number)):,}"
    if abs(number) >= 1000:
        return f"{number:,.1f}"
    return f"{number:.2f}".rstrip("0").rstrip(".")


def render_chart(title, chart_type="bar", data="", x_label="", y_label=""):
    if not HAS_MATPLOTLIB:
        raise DocumentError("matplotlib is not installed. Install matplotlib to generate charts.")
    kind = str(chart_type or "bar").strip().lower()
    if kind not in CHART_TYPES:
        allowed = ", ".join(sorted(CHART_TYPES))
        raise DocumentError(f"Unsupported chart_type '{kind}'. Choose one of: {allowed}.")
    title_text = str(title or "").strip()[:140]
    if not title_text:
        raise DocumentError("Provide a title for the chart.")

    payload = _normalize_payload(data, kind)
    colors = payload.get("colors") if isinstance(payload.get("colors"), list) and payload.get("colors") else PALETTE
    width = max(4.5, min(14.0, float(payload.get("width", 8.4))))
    height = max(3.2, min(10.0, float(payload.get("height", 5.0))))
    show_values = payload.get("show_values")
    subtitle = str(payload.get("subtitle") or "").strip()[:160]

    add_chinese_font()
    figure = Figure(figsize=(width, height), dpi=180, facecolor="#FFFFFF")
    FigureCanvasAgg(figure)
    axis = figure.add_subplot(111)
    axis.set_facecolor("#FFFFFF")

    if kind in {"pie", "donut"}:
        series = _extract_series(payload)
        values = series[0]["values"]
        if any(val < 0 for val in values) or sum(values) <= 0:
            raise DocumentError("Pie/donut chart values must be non-negative with a positive total.")
        labels = [str(item)[:40] for item in (payload.get("labels") or [f"Item {i + 1}" for i in range(len(values))])]
        if len(labels) != len(values):
            raise DocumentError("Number of labels must match number of values.")
        slice_colors = [colors[idx % len(colors)] for idx in range(len(values))]
        wedge_props = {"width": 0.44, "edgecolor": "#FFFFFF", "linewidth": 2} if kind == "donut" else {
            "edgecolor": "#FFFFFF", "linewidth": 1.5
        }
        axis.pie(
            values,
            labels=labels,
            colors=slice_colors,
            autopct="%1.1f%%",
            startangle=90,
            pctdistance=0.76 if kind == "donut" else 0.64,
            wedgeprops=wedge_props,
            textprops={"fontsize": 9.5, "color": "#1E293B"},
        )
        axis.axis("equal")
    elif kind == "hist":
        raw_values = payload.get("values") or (payload.get("series", [{}])[0].get("values") if isinstance(payload.get("series"), list) else None)
        values = _to_float_list(raw_values, "values", limit=5000)
        bins = max(2, min(60, int(payload.get("bins", min(20, max(5, int(math.sqrt(len(values)))))))) )
        axis.hist(values, bins=bins, color=colors[0], edgecolor="#FFFFFF", linewidth=0.8, alpha=0.9)
    elif kind == "scatter":
        if "series" in payload and isinstance(payload["series"], list):
            for idx, item in enumerate(payload["series"][:12]):
                x_vals = _to_float_list(item.get("x"), "x")
                y_vals = _to_float_list(item.get("y"), "y")
                if len(x_vals) != len(y_vals):
                    raise DocumentError("Each scatter series must have equal-length x and y lists.")
                axis.scatter(
                    x_vals, y_vals, s=46, alpha=0.85,
                    color=colors[idx % len(colors)],
                    label=str(item.get("name") or f"Series {idx + 1}")[:60],
                )
            if len(payload["series"]) > 1:
                axis.legend(frameon=False, fontsize=9)
        elif "points" in payload and isinstance(payload["points"], list) and payload["points"]:
            x_vals = [_to_float(pair[0], "x") for pair in payload["points"][:500]]
            y_vals = [_to_float(pair[1], "y") for pair in payload["points"][:500]]
            axis.scatter(x_vals, y_vals, s=46, alpha=0.85, color=colors[0])
        else:
            x_vals = _to_float_list(payload.get("x"), "x")
            y_vals = _to_float_list(payload.get("y"), "y")
            if len(x_vals) != len(y_vals):
                raise DocumentError("Scatter chart x and y lists must have the same length.")
            axis.scatter(x_vals, y_vals, s=46, alpha=0.85, color=colors[0])
    else:
        series = _extract_series(payload)
        point_count = len(series[0]["values"])
        if any(len(item["values"]) != point_count for item in series):
            raise DocumentError("All chart series must have the same number of values.")
        raw_labels = payload.get("labels")
        if raw_labels is not None:
            if not isinstance(raw_labels, list) or len(raw_labels) != point_count:
                raise DocumentError("Number of labels must match number of values.")
            labels = [str(item)[:40] for item in raw_labels]
        else:
            labels = [str(index + 1) for index in range(point_count)]
        positions = list(range(point_count))

        if kind == "bar":
            series_count = len(series)
            group_width = 0.76
            bar_width = group_width / series_count
            annotate = show_values if show_values is not None else (point_count * series_count <= 18)
            for idx, item in enumerate(series):
                offset = (idx - (series_count - 1) / 2) * bar_width
                x_coords = [pos + offset for pos in positions]
                bar_colors = (
                    [colors[p % len(colors)] for p in range(point_count)]
                    if series_count == 1 and payload.get("colors")
                    else colors[idx % len(colors)]
                )
                bars = axis.bar(x_coords, item["values"], width=bar_width * 0.92,
                                color=bar_colors, label=item["name"] or None, zorder=3)
                if annotate:
                    for bar_rect, value in zip(bars, item["values"]):
                        axis.text(
                            bar_rect.get_x() + bar_rect.get_width() / 2,
                            bar_rect.get_height(),
                            _format_value(value),
                            ha="center", va="bottom", fontsize=8.5, color="#334155",
                        )
            axis.set_xticks(positions)
            axis.set_xticklabels(labels)
        elif kind == "stacked_bar":
            bottoms = [0.0] * point_count
            for idx, item in enumerate(series):
                axis.bar(positions, item["values"], width=0.62, bottom=bottoms,
                         color=colors[idx % len(colors)], label=item["name"] or None, zorder=3)
                bottoms = [base + val for base, val in zip(bottoms, item["values"])]
            axis.set_xticks(positions)
            axis.set_xticklabels(labels)
        elif kind == "hbar":
            series_count = len(series)
            bar_height = 0.72 / series_count
            annotate = show_values if show_values is not None else (point_count * series_count <= 18)
            for idx, item in enumerate(series):
                offset = (idx - (series_count - 1) / 2) * bar_height
                y_coords = [pos + offset for pos in positions]
                bars = axis.barh(y_coords, item["values"], height=bar_height * 0.9,
                                 color=colors[idx % len(colors)], label=item["name"] or None, zorder=3)
                if annotate:
                    for bar_rect, value in zip(bars, item["values"]):
                        axis.text(
                            bar_rect.get_width(),
                            bar_rect.get_y() + bar_rect.get_height() / 2,
                            " " + _format_value(value),
                            ha="left", va="center", fontsize=8.5, color="#334155",
                        )
            axis.set_yticks(positions)
            axis.set_yticklabels(labels)
            axis.invert_yaxis()
        elif kind in {"line", "area"}:
            for idx, item in enumerate(series):
                color = colors[idx % len(colors)]
                marker = "o" if point_count <= 24 else None
                axis.plot(positions, item["values"], color=color, linewidth=2.3,
                          marker=marker, markersize=5, label=item["name"] or None, zorder=3)
                if kind == "area":
                    axis.fill_between(positions, item["values"], alpha=0.18, color=color, zorder=2)
            if point_count > 16:
                step = math.ceil(point_count / 12)
                tick_idx = list(range(0, point_count, step))
                if tick_idx[-1] != point_count - 1:
                    tick_idx.append(point_count - 1)
                axis.set_xticks(tick_idx)
                axis.set_xticklabels([labels[i] for i in tick_idx])
            else:
                axis.set_xticks(positions)
                axis.set_xticklabels(labels)

        if len(series) > 1 or (len(series) == 1 and series[0]["name"] and series[0]["name"] != y_label):
            axis.legend(frameon=False, fontsize=9, loc="best")

        if kind != "hbar" and (min(point_count, 16) > 8 or max((len(lbl) for lbl in labels), default=0) > 11):
            for tick in axis.get_xticklabels():
                tick.set_rotation(30)
                tick.set_horizontalalignment("right")

    if kind not in {"pie", "donut"}:
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.spines["left"].set_color("#CBD5E1")
        axis.spines["bottom"].set_color("#CBD5E1")
        axis.tick_params(colors="#334155", labelsize=9)
        if payload.get("grid", True):
            axis.grid(axis="x" if kind == "hbar" else "y", linestyle="--", linewidth=0.6, color="#E2E8F0", zorder=0)
            axis.set_axisbelow(True)
        if x_label:
            axis.set_xlabel(str(x_label)[:80], fontsize=10, color="#1E293B", labelpad=8)
        if y_label:
            axis.set_ylabel(str(y_label)[:80], fontsize=10, color="#1E293B", labelpad=8)
        ylim = payload.get("ylim")
        if isinstance(ylim, list) and len(ylim) == 2:
            axis.set_ylim(_to_float(ylim[0], "ylim[0]"), _to_float(ylim[1], "ylim[1]"))

    if subtitle:
        axis.set_title(title_text, fontsize=13.5, fontweight="bold", color="#0F172A", pad=22, loc="left")
        axis.text(0.0, 1.02, subtitle, transform=axis.transAxes, fontsize=9.5, color="#64748B", va="bottom")
    else:
        axis.set_title(title_text, fontsize=13.5, fontweight="bold", color="#0F172A", pad=14, loc="left")

    figure.tight_layout()
    output = io.BytesIO()
    figure.savefig(output, format="png", dpi=180, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.22)
    return output.getvalue()
