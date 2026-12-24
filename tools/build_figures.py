# /// script
# requires-python = ">=3.13"
# dependencies = ["cellpy>=2.3.1,<3"]
# ///
"""Draw the figures on the front page from cellpy's own example data.

The rate test that ships with cellpy (`example_data.rate_file()`) is loaded with
cellpy, and each figure is written as inline SVG into html/index.html, between
`<!-- figure:NAME -->` and `<!-- /figure:NAME -->`. The colours and text sizes
are set in html/style.css.

Run from the repository root:

    uv run tools/build_figures.py
"""

import re
from dataclasses import dataclass
from pathlib import Path

import cellpy
from cellpy.utils import example_data

PAGE = Path(__file__).parent.parent / "html" / "index.html"

# Cycles drawn in the voltage figure: (cycle number, label, CSS class).
RATE_CYCLES = [(18, "C/10", "rate-1"), (13, "1C", "rate-2"), (16, "2C", "rate-3")]
# Where on the capacity axis (mAh/g) the charge curves are labelled.
LABEL_CAPACITY = 110
# The last cycle of the test was stopped before any capacity was recorded.
LAST_FULL_CYCLE = 20


@dataclass
class Axes:
    """Convert data values to positions in an SVG drawing."""

    width: int
    height: int
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    left: int = 66
    right: int = 14
    top: int = 14
    bottom: int = 52

    def x(self, value):
        low, high = self.x_range
        span = self.width - self.left - self.right
        return self.left + (value - low) / (high - low) * span

    def y(self, value):
        low, high = self.y_range
        span = self.height - self.top - self.bottom
        return self.height - self.bottom - (value - low) / (high - low) * span

    def frame(self, x_ticks, y_ticks, x_label, y_label):
        """Return grid lines, tick labels and axis titles."""
        parts = []
        x_end = self.width - self.right
        for tick in y_ticks:
            y = self.y(tick)
            parts.append(f'<path class="grid" d="M{self.left} {y:.1f}H{x_end}"/>')
            parts.append(
                f'<text x="{self.left - 8}" y="{y + 5:.1f}" text-anchor="end">{tick:g}</text>'
            )
        tick_y = self.height - self.bottom + 21
        for tick in x_ticks:
            parts.append(
                f'<text x="{self.x(tick):.1f}" y="{tick_y}" text-anchor="middle">{tick:g}</text>'
            )
        x_middle = (self.left + x_end) / 2
        y_middle = (self.top + self.height - self.bottom) / 2
        parts.append(
            f'<text x="{x_middle:.0f}" y="{self.height - 7}" text-anchor="middle">{x_label}</text>'
        )
        parts.append(
            f'<text transform="translate(14 {y_middle:.0f}) rotate(-90)" '
            f'text-anchor="middle">{y_label}</text>'
        )
        return "".join(parts)

    def line(self, x_values, y_values, css_class, min_step=1.5):
        """Return a path, leaving out points less than `min_step` units apart."""
        points = []
        for x_value, y_value in zip(x_values, y_values):
            point = (self.x(x_value), self.y(y_value))
            if points:
                dx, dy = point[0] - points[-1][0], point[1] - points[-1][1]
                if dx * dx + dy * dy < min_step**2:
                    continue
            points.append(point)
        path = "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
        return f'<path class="{css_class}" d="M{path}"/>'

    def svg(self, content, description):
        return (
            f'<svg viewBox="0 0 {self.width} {self.height}" role="img" '
            f'aria-label="{description}">{content}</svg>'
        )


def voltage_curves(cell):
    """Voltage against capacity for one cycle at each rate."""
    axes = Axes(560, 440, x_range=(0, 380), y_range=(0, 0.8))
    parts = [
        axes.frame(
            [0, 100, 200, 300], [0, 0.2, 0.4, 0.6, 0.8], "Capacity (mAh/g)", "Voltage (V)"
        )
    ]
    for cycle, label, css_class in RATE_CYCLES:
        curves = cell.get_cap(
            cycle=cycle,
            method="forth-and-forth",
            label_cycle_number=True,
            categorical_column=True,
        )
        curves = curves[curves["potential"] <= axes.y_range[1]]
        for direction, style in [(-1, "discharge"), (1, "charge")]:
            curve = curves[curves["direction"] == direction]
            parts.append(axes.line(curve["capacity"], curve["potential"], f"{style} {css_class}"))
        charge = curves[curves["direction"] == 1]
        row = charge.iloc[(charge["capacity"] - LABEL_CAPACITY).abs().argmin()]
        x, y = axes.x(row["capacity"]), axes.y(row["potential"]) - 10
        parts.append(f'<text class="label" x="{x:.1f}" y="{y:.1f}">{label}</text>')
    return axes.svg(
        "".join(parts),
        "Voltage against capacity for a graphite cell at C/10, 1C and 2C. "
        "The charge curves move to higher voltage as the rate goes up.",
    )


def raw_trace(cell):
    """Voltage against time for the whole test."""
    raw, names = cell.data.raw, cell.schema.raw
    hours = raw[names.test_time] / 3600
    axes = Axes(420, 260, x_range=(0, 200), y_range=(0, 3))
    frame = axes.frame([0, 50, 100, 150, 200], [0, 1, 2, 3], "Time (h)", "Voltage (V)")
    trace = axes.line(hours, raw[names.potential], "trace", min_step=0.8)
    return axes.svg(frame + trace, "Voltage against time for the whole 195 hour test.")


def cycle_summary(cell):
    """Discharge capacity for each cycle."""
    summary = cell.data.summary
    summary = summary[summary["cycle_num"] <= LAST_FULL_CYCLE]
    axes = Axes(420, 260, x_range=(0, 21), y_range=(280, 380))
    parts = [axes.frame([1, 5, 10, 15, 20], [280, 320, 360], "Cycle", "Capacity (mAh/g)")]
    for row in summary.itertuples():
        x, y = axes.x(row.cycle_num), axes.y(row.discharge_capacity_gravimetric)
        parts.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="5"/>')
    for cycle, label in [(2, "C/10"), (6, "C/3"), (10, "C/2"), (13, "1C"), (16, "2C"), (19, "C/10")]:
        value = summary.loc[summary["cycle_num"] == cycle, "discharge_capacity_gravimetric"].item()
        y = axes.y(value) + 24
        parts.append(f'<text x="{axes.x(cycle):.1f}" y="{y:.1f}" text-anchor="middle">{label}</text>')
    return axes.svg(
        "".join(parts),
        "Discharge capacity for cycles 1 to 20. It is about 350 mAh/g up to C/2, "
        "344 at 1C and 304 at 2C, and returns to 351 at C/10.",
    )


def insert_figure(page, name, svg):
    """Replace what is between the two comments that mark figure `name`."""
    pattern = rf"(<!-- figure:{name} -->).*?(<!-- /figure:{name} -->)"
    page, count = re.subn(pattern, lambda match: match[1] + svg + match[2], page, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"Expected one place for figure {name!r} in {PAGE}, found {count}")
    return page


def main():
    cell = cellpy.get(example_data.rate_file())
    print(
        f"{len(cell.data.raw)} raw points, {len(cell.data.steps)} steps, "
        f"{len(cell.data.summary)} cycles"
    )
    page = PAGE.read_text(encoding="utf-8")
    page = insert_figure(page, "voltage-curves", voltage_curves(cell))
    page = insert_figure(page, "raw-trace", raw_trace(cell))
    page = insert_figure(page, "cycle-summary", cycle_summary(cell))
    PAGE.write_text(page, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
