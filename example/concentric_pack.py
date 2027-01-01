"""Simple circle-cramming layout for a concentric bundle pack.

Per the user's instruction (2026-10-27): the app's own MIL-STD-339 layer
solver isn't built yet (see CONCENTRIC_TWIST_DESIGN.md in the harness_designer
repo) -- "don't worry about the solver not being built yet, let it cram the
wires however." This matches today's interim app behavior (`replan` in
handlers/concentric_handler.py): pack every wire into a circle as tightly as
reasonable, not a real MIL-STD-339 layer plan with lay length/direction.

One ring per layer, 6*layer wire slots per ring (the structural concentric-lay
growth pattern), sized off the largest wire OD in the bundle -- good enough to
look like a real bundle cross-section without implementing the full standard.
"""
import math


def pack_circle(wire_ods_mm: list) -> tuple:
    """Return (positions, envelope_diameter_mm).

    positions: list of (x_mm, y_mm), same order as wire_ods_mm, center of the
    bundle at (0, 0).
    """
    n = len(wire_ods_mm)
    if n == 0:
        return [], 0.0
    d = max(wire_ods_mm)
    if n == 1:
        return [(0.0, 0.0)], d

    positions = [(0.0, 0.0)]
    placed = 1
    layer = 1
    max_radius = d / 2.0
    while placed < n:
        slots = 6 * layer
        count_this_layer = min(slots, n - placed)
        radius = layer * d
        for i in range(count_this_layer):
            angle = 2.0 * math.pi * i / slots
            positions.append((radius * math.cos(angle), radius * math.sin(angle)))
        max_radius = radius + d / 2.0
        placed += count_this_layer
        layer += 1

    envelope_diameter = 2.0 * max_radius
    return positions, envelope_diameter
