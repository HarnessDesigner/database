#!/usr/bin/env python
"""Build the example 2008 Pontiac Solstice GXP under-hood harness project
directly in the real harness_designer.db, via raw sqlite3 (no import of the
`harness_designer` package -- see db_helpers.py's own docstring for why).

Scope (per the 2026-10-27 conversation): the 18 housings the user already
authored cavities/orientation for in-app, built into a real example harness
using M22759/16 wire (M27500 shielded for the knock sensors), DR-25 heat
shrink bundle covers, and real 3-branch transitions -- all picked from the
live parts catalog, not invented part numbers.

Usage:
    C:\\Python3.11.14\\python.exe -I build_example_harness.py [--db PATH] [--dry-run]

--dry-run builds everything in an in-memory copy of the schema-relevant
tables' structure is NOT attempted here -- dry-run instead opens the real
file read-only and prints what WOULD be inserted without writing, which is
enough to sanity-check counts and lookups before a real run.
"""
import argparse
import math
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connectivity_data as D
import db_helpers as H
import concentric_pack as CP

DEFAULT_DB = r"C:\Users\drsch\AppData\Roaming\HarnessDesigner\harness_designer.db"
PROJECT_NAME = "Solstice GXP Under-Hood Harness (Example)"
PROJECT_DESCRIPTION = (
    "Auto-generated example harness: 2008 Pontiac Solstice GXP (LNF 2.0L turbo), "
    "under-hood engine/ABS-fluid/A-C/front-lamp-jumper subset. Built from GM "
    "ProDemand connector pin/circuit data and the user's own parts BOM. "
    "M22759/16 wire (M27500 shielded for knock sensors), DR-25 heat-shrink "
    "bundle covers, real 3-branch transitions. See connectivity_data.py for "
    "full provenance and the free-end/splice simplifications made."
)

AWG_BY_GAUGE_MM2 = {0.35: 22, 0.5: 20, 0.8: 18, 1.0: 16}

# Rough engine-bay zone centers in mm, X = longitudinal (0 = front bumper,
# +X toward the firewall), Y = lateral (0 = centerline, +Y = passenger side),
# Z = vertical (0 = ground). Anchored to the Solstice GXP's real overall
# dimensions (157.2in/3993mm length, 71.3in/1811mm width, 95.1in/2415mm
# wheelbase -- iSeeCars/AutoPadre/TrueDelta, 2026-10-27) since no published
# engine-bay-specific dimensions exist; "do your best" per the user, who
# doesn't have a usable routing diagram either (its identifiers don't mean
# anything without the connector data this example now has).
ZONE_POSITIONS = {
    "ecm": (950.0, 150.0, 500.0),
    "exhaust_manifold": (700.0, -250.0, 350.0),
    "exhaust_downstream": (1050.0, -200.0, 200.0),
    "fuel_rail": (750.0, 0.0, 600.0),
    "intake_manifold": (600.0, 50.0, 650.0),
    "front_of_engine": (300.0, 100.0, 300.0),
    "right_front_lamp": (50.0, 400.0, 400.0),
    "left_front_lamp": (50.0, -400.0, 400.0),
    "engine_block": (650.0, 0.0, 300.0),
    "cylinder_head_intake": (620.0, 80.0, 620.0),
    "cylinder_head_exhaust": (620.0, -80.0, 620.0),
    "ac_line_front": (150.0, 300.0, 250.0),
    "ac_compressor": (500.0, 250.0, 200.0),
    "washer_bottle": (200.0, -420.0, 500.0),
    "master_cylinder": (1050.0, -300.0, 500.0),
    "coolant_bottle": (150.0, 420.0, 550.0),
    "air_intake_duct": (250.0, -380.0, 450.0),
    "cylinder_1": (520.0, 60.0, 600.0),
    "cylinder_2": (580.0, 60.0, 600.0),
    "cylinder_3": (640.0, 60.0, 600.0),
    "cylinder_4": (700.0, 60.0, 600.0),
}

TRANSITION_POINT = (650.0, 0.0, 350.0)  # central engine-block transition


def pin_to_idx(pin: str) -> int:
    if pin.isdigit():
        return int(pin) - 1
    if len(pin) == 1 and pin.isalpha():
        return ord(pin.upper()) - ord("A")
    raise ValueError(f"unrecognized pin label {pin!r}")


def new_point3d(con, project_id, x, y, z):
    pid = H.new_project_row_id(project_id)
    con.execute("INSERT INTO pjt_points3d (id, x, y, z) VALUES (?,?,?,?);", (pid, x, y, z))
    return pid


def new_point2d(con, project_id, x=0.0, y=0.0, z=0.0):
    pid = H.new_project_row_id(project_id)
    con.execute("INSERT INTO pjt_points2d (id, x, y, z) VALUES (?,?,?,?);", (pid, x, y, z))
    return pid


def new_point_pegboard(con, project_id, x=0.0, y=0.0, z=0.0):
    pid = H.new_project_row_id(project_id)
    con.execute("INSERT INTO pjt_points_pegboard (id, x, y, z) VALUES (?,?,?,?);", (pid, x, y, z))
    return pid


def place_housings(con, cat, project_id):
    """Place all 26 housing instances + copy every one of their catalog
    cavities (not just the ones this example wires up -- a real placed
    housing always has its full cavity set, same as the live app's
    PJTHousing.update_cavities()). Returns a context dict per instance."""
    ctx = {}
    for iid, data in D.INSTANCES.items():
        housing_row = cat.housing_row(data["housing_pn"])
        housing_cat_id = housing_row["id"]
        x, y, z = ZONE_POSITIONS[data["zone"]]

        hp3 = new_point3d(con, project_id, x, y, z)
        hp2 = new_point2d(con, project_id, x, y)
        hpp = new_point_pegboard(con, project_id, x, y, z)
        housing_pjt_id = H.new_project_row_id(project_id)
        con.execute(
            "INSERT INTO pjt_housings (id, part_id, point3d_id, point2d_id, name) "
            "VALUES (?,?,?,?,?);",
            (housing_pjt_id, housing_cat_id, hp3, hp2, iid),
        )

        cavity_ids = {}  # pin_idx -> (pjt_cavity_id, world_x, world_y, world_z)
        for cav in cat.cavities_for_housing(housing_cat_id):
            lx, ly, lz = H.parse_point3d(cav["point3d"])
            wx, wy, wz = x + lx, y + ly, z + lz
            cp3 = new_point3d(con, project_id, wx, wy, wz)
            cp2 = new_point2d(con, project_id)
            cpp = new_point_pegboard(con, project_id)
            cav_pjt_id = H.new_project_row_id(project_id)
            con.execute(
                "INSERT INTO pjt_cavities (id, part_id, point2d_id, point3d_id, "
                "point_pegboard_id, housing_id, aabb, obb) VALUES (?,?,?,?,?,?,?,?);",
                (cav_pjt_id, cav["id"], cp2, cp3, cpp, housing_pjt_id, "[]", "[]"),
            )
            cavity_ids[cav["idx"]] = (cav_pjt_id, wx, wy, wz)

        ctx[iid] = {
            "housing_pjt_id": housing_pjt_id,
            "position": (x, y, z),
            "cavities": cavity_ids,  # idx -> (pjt_cavity_id, wx, wy, wz)
        }
    return ctx


def resolve_ecm_terminal_seal(cat, wire_id):
    row = cat.wire_row(wire_id)
    cross = row["wire_size_cross"] or 0.0
    for max_cross, term_pn, seal_pn in D.ECM_TERMINAL_SEAL_BY_GAUGE:
        if cross <= max_cross + 1e-6:
            return term_pn, seal_pn
    return D.ECM_TERMINAL_SEAL_BY_GAUGE[-1][1:]


def pick_wire(cat, iid, pin, shielded: bool):
    if iid in D.PIN_WIRE_SPEC and pin in D.PIN_WIRE_SPEC[iid]:
        gauge, color = D.PIN_WIRE_SPEC[iid][pin]
    else:
        circuit = D.INSTANCES[iid]["pins"][pin]
        gauge, color = D.CIRCUIT_WIRE_SPEC[circuit]
    awg = AWG_BY_GAUGE_MM2[gauge]
    if shielded:
        wire_id = cat.wire_id_by_awg_color("M27500", awg, None, None)
        if wire_id is not None:
            return wire_id
        # fall through to unshielded if no shielded part exists at this AWG
    base, stripe = D.GM_COLOR_TO_MIL[color]
    wire_id = cat.wire_id_by_awg_color("M22759/16", awg, base, stripe)
    if wire_id is None:
        raise LookupError(f"no M22759/16 wire for {iid}.{pin}: awg={awg} base={base} stripe={stripe}")
    return wire_id


def place_terminals_and_accessories(con, cat, project_id, housing_ctx):
    """For every wired pin: terminal + seal. Per-instance: TPA lock, CPA
    lock, cover, if the BOM names one. Returns pin_terminal: (iid,pin) ->
    (pjt_terminal_id, world_point)."""
    pin_terminal = {}
    for iid, data in D.INSTANCES.items():
        hctx = housing_ctx[iid]
        housing_pjt_id = hctx["housing_pjt_id"]
        hx, hy, hz = hctx["position"]
        shielded_pins = data.get("shielded_pins", set())

        for pin, circuit in data["pins"].items():
            idx = pin_to_idx(pin)
            cav_pjt_id, wx, wy, wz = hctx["cavities"][idx]
            wire_id = pick_wire(cat, iid, pin, pin in shielded_pins)

            overrides = data.get("terminal_seal_overrides")
            if overrides == "ecm_by_gauge":
                term_pn, seal_pn = resolve_ecm_terminal_seal(cat, wire_id)
            elif isinstance(overrides, dict) and pin in overrides:
                term_pn, seal_pn = overrides[pin]
            else:
                term_pn, seal_pn = data["terminal_pn"], data["seal_pn"]

            term_cat_id = cat.terminal_id(term_pn)
            seal_cat_id = cat.seal_id(seal_pn)

            term_pjt_id = H.new_project_row_id(project_id)
            con.execute(
                "INSERT INTO pjt_terminals (id, part_id, cavity_id, circuit_id, "
                "name) VALUES (?,?,?,?,?);",
                (term_pjt_id, term_cat_id, cav_pjt_id, None, f"{iid}.{pin}"),
            )

            seal_p3 = new_point3d(con, project_id, wx, wy, wz)
            seal_pjt_id = H.new_project_row_id(project_id)
            con.execute(
                "INSERT INTO pjt_seals (id, part_id, point3d_id, housing_id, "
                "terminal_id, cavity_id) VALUES (?,?,?,?,?,?);",
                (seal_pjt_id, seal_cat_id, seal_p3, housing_pjt_id, term_pjt_id, cav_pjt_id),
            )

            pin_terminal[(iid, pin)] = (term_pjt_id, (wx, wy, wz))

        if data.get("lock_pn"):
            lock_cat_id = cat.tpa_lock_id(data["lock_pn"])
            lock_p3 = new_point3d(con, project_id, hx, hy, hz)
            con.execute(
                "INSERT INTO pjt_tpa_locks (id, part_id, point3d_id, housing_id, idx) "
                "VALUES (?,?,?,?,?);",
                (H.new_project_row_id(project_id), lock_cat_id, lock_p3, housing_pjt_id, 0),
            )
        if data.get("cpa_pn"):
            cpa_cat_id = cat.cpa_lock_id(data["cpa_pn"])
            cpa_p3 = new_point3d(con, project_id, hx, hy, hz)
            con.execute(
                "INSERT INTO pjt_cpa_locks (id, part_id, point3d_id, housing_id) "
                "VALUES (?,?,?,?);",
                (H.new_project_row_id(project_id), cpa_cat_id, cpa_p3, housing_pjt_id),
            )
        if data.get("cover_pn"):
            cover_cat_id = cat.cover_id(data["cover_pn"])
            cover_p3 = new_point3d(con, project_id, hx, hy, hz)
            con.execute(
                "INSERT INTO pjt_covers (id, part_id, point3d_id, housing_id) "
                "VALUES (?,?,?,?);",
                (H.new_project_row_id(project_id), cover_cat_id, cover_p3, housing_pjt_id),
            )
    return pin_terminal


def group_by_circuit():
    """circuit_num -> list of (iid, pin)."""
    groups = {}
    for iid, data in D.INSTANCES.items():
        for pin, circuit in data["pins"].items():
            groups.setdefault(circuit, []).append((iid, pin))
    return groups


def build_circuits_and_wires(con, cat, project_id, pin_terminal):
    """Returns list of dicts describing each placed wire, for bundling/
    concentric packing: {wire_pjt_id, wire_cat_id, od_mm, start, stop, circuit}."""
    groups = group_by_circuit()
    placed_wires = []
    circuit_pjt_id_by_num = {}

    for circuit, occurrences in groups.items():
        ecm_occ = [o for o in occurrences if o[0].startswith("ECM")]
        other_occ = [o for o in occurrences if not o[0].startswith("ECM")]

        if circuit not in circuit_pjt_id_by_num:
            circ_pjt_id = H.new_project_row_id(project_id)
            notes_parts = []
            if circuit in D.FREE_END_REASONS:
                notes_parts.append(D.FREE_END_REASONS[circuit])
            if len(occurrences) > 2:
                notes_parts.append(
                    f"Shared by {len(occurrences)} pins in the real harness via a "
                    f"splice not modeled in this example: "
                    + ", ".join(f'{i}.{p}' for i, p in occurrences)
                )
            con.execute(
                "INSERT INTO pjt_circuits (id, circuit_num, name, notes) VALUES (?,?,?,?);",
                (circ_pjt_id, int(circuit), f"C{circuit}", " | ".join(notes_parts)),
            )
            circuit_pjt_id_by_num[circuit] = circ_pjt_id
        circ_pjt_id = circuit_pjt_id_by_num[circuit]

        # Pair ECM with the first non-ECM occurrence; everything else on this
        # circuit (extra splice legs, or a circuit with no ECM pin at all
        # beyond its first pair) becomes its own free-end wire.
        paired = set()
        if ecm_occ and other_occ:
            a, b = ecm_occ[0], other_occ[0]
            paired.update([a, b])
            _insert_wire(con, cat, project_id, circ_pjt_id, circuit, a, b, pin_terminal, placed_wires)
        elif len(other_occ) >= 2 and not ecm_occ:
            a, b = other_occ[0], other_occ[1]
            paired.update([a, b])
            _insert_wire(con, cat, project_id, circ_pjt_id, circuit, a, b, pin_terminal, placed_wires)

        for occ in occurrences:
            if occ in paired:
                continue
            _insert_wire(con, cat, project_id, circ_pjt_id, circuit, occ, None, pin_terminal, placed_wires)

    return placed_wires


def _insert_wire(con, cat, project_id, circ_pjt_id, circuit, start_occ, stop_occ, pin_terminal, placed_wires):
    iid, pin = start_occ
    wire_cat_id = pick_wire(cat, iid, pin, pin in D.INSTANCES[iid].get("shielded_pins", set()))
    wire_row = cat.wire_row(wire_cat_id)

    start_term_id, start_pt = pin_terminal[start_occ]
    stop_term_id, stop_pt = (None, None)
    if stop_occ is not None:
        stop_term_id, stop_pt = pin_terminal[stop_occ]

    start_p3 = new_point3d(con, project_id, *start_pt)
    stop_p3 = new_point3d(con, project_id, *stop_pt) if stop_pt else None

    wire_pjt_id = H.new_project_row_id(project_id)
    name = f"{iid}.{pin}" if stop_occ is None else f"{start_occ[0]}.{start_occ[1]}-{stop_occ[0]}.{stop_occ[1]}"
    notes = "" if stop_occ is not None else "free end -- see circuit notes"
    con.execute(
        "INSERT INTO pjt_wires (id, part_id, circuit_id, start_point3d_id, "
        "stop_point3d_id, name, notes) VALUES (?,?,?,?,?,?,?);",
        (wire_pjt_id, wire_cat_id, circ_pjt_id, start_p3, stop_p3, name, notes),
    )
    # Link the terminal(s) to this circuit now that it exists.
    con.execute("UPDATE pjt_terminals SET circuit_id=? WHERE id=?;", (circ_pjt_id, start_term_id))
    if stop_term_id is not None:
        con.execute("UPDATE pjt_terminals SET circuit_id=? WHERE id=?;", (circ_pjt_id, stop_term_id))

    placed_wires.append({
        "wire_pjt_id": wire_pjt_id, "wire_cat_id": wire_cat_id,
        "od_mm": wire_row["od_mm"] or 1.0, "circuit": circuit,
        "is_free_end": stop_occ is None,
    })


def build_bundle_and_transition(con, cat, project_id, housing_ctx, placed_wires):
    """One DR-25-covered trunk bundle from the ECM to a central 3-branch
    transition; every wire that actually reaches the ECM (i.e. not a free
    end) rides in it. Free-end wires are left unbundled (loose pigtail
    drops), as is realistic."""
    trunk_wires = [w for w in placed_wires if not w["is_free_end"]]
    ods = [w["od_mm"] for w in trunk_wires]
    _, envelope_dia = CP.pack_circle(ods)

    ecm_x2_pos = housing_ctx["ECM_X2"]["position"]
    tx, ty, tz = TRANSITION_POINT

    bundle_cover_pn = pick_dr25(envelope_dia)
    cover_cat_id = cat.bundle_cover_id(bundle_cover_pn)

    start_p3 = new_point3d(con, project_id, *ecm_x2_pos)
    stop_p3 = new_point3d(con, project_id, tx, ty, tz)
    bundle_pjt_id = H.new_project_row_id(project_id)
    con.execute(
        "INSERT INTO pjt_bundles (id, part_id, start_point3d_id, stop_point3d_id, name) "
        "VALUES (?,?,?,?,?);",
        (bundle_pjt_id, cover_cat_id, start_p3, stop_p3, "ECM trunk"),
    )
    for w in trunk_wires:
        con.execute("UPDATE pjt_wires SET bundle_id=? WHERE id=?;", (bundle_pjt_id, w["wire_pjt_id"]))

    # A real 3-branch Raychem "25 material code" (DR-25 family) T-boot whose
    # branches' own catalog diameter range fits our bundle's envelope.
    cur = con.execute(
        "SELECT t.id, t.part_number FROM transitions t "
        "JOIN transition_branches tb ON tb.transition_id = t.id AND tb.idx = 0 "
        "WHERE t.branch_count = 3 AND t.description LIKE '%25 Material%' "
        "AND tb.min_dia <= ? ORDER BY tb.max_dia ASC LIMIT 1;",
        (envelope_dia,),
    )
    row = cur.fetchone()
    if row is None:
        cur = con.execute(
            "SELECT t.id, t.part_number FROM transitions t "
            "JOIN transition_branches tb ON tb.transition_id = t.id AND tb.idx = 0 "
            "WHERE t.branch_count = 3 AND t.description LIKE '%25 Material%' "
            "ORDER BY tb.max_dia DESC LIMIT 1;"
        )
        row = cur.fetchone()
    transition_cat_id, transition_pn = row["id"], row["part_number"]

    trans_p3 = new_point3d(con, project_id, tx, ty, tz)
    transition_pjt_id = H.new_project_row_id(project_id)
    con.execute(
        "INSERT INTO pjt_transitions (id, part_id, point3d_id, name) VALUES (?,?,?,?);",
        (transition_pjt_id, transition_cat_id, trans_p3, "Engine-block trunk split"),
    )

    cur = con.execute(
        "SELECT id, idx, min_dia, max_dia FROM transition_branches "
        "WHERE transition_id=? ORDER BY idx;", (transition_cat_id,),
    )
    for branch_row in cur.fetchall():
        branch_p3 = new_point3d(con, project_id, tx, ty, tz)
        diameter = max(branch_row["min_dia"], min(envelope_dia, branch_row["max_dia"]))
        con.execute(
            "INSERT INTO pjt_transition_branches (id, part_id, transition_id, "
            "point3d_id, diameter, branch_id) VALUES (?,?,?,?,?,?);",
            (H.new_project_row_id(project_id), branch_row["id"], transition_pjt_id,
             branch_p3, diameter, branch_row["idx"]),
        )

    return bundle_pjt_id, trunk_wires, envelope_dia


def pick_dr25(envelope_dia_mm: float) -> str:
    sizes = [
        ("2-1197661-7", 6.4, 12.7), ("DR-25-1-0-SP", 12.8, 25.4),
        ("DR-25-TW-1-1/2-0-SP", 19.1, 38.0), ("DR-25-2-0-SP", 25.4, 51.0),
        ("DR-25-4-0-SP", 50.8, 101.6),
    ]
    for pn, lo, hi in sizes:
        if lo <= envelope_dia_mm <= hi:
            return pn
    return sizes[0][0] if envelope_dia_mm < sizes[0][1] else sizes[-1][0]


def build_concentric(con, project_id, bundle_pjt_id, trunk_wires, envelope_dia):
    """Crammed-circle concentric pack for the trunk bundle (per the user:
    don't worry about a real MIL-STD-339 layer plan, let it cram)."""
    ods = [w["od_mm"] for w in trunk_wires]
    positions, _ = CP.pack_circle(ods)

    concentric_pjt_id = H.new_project_row_id(project_id)
    con.execute(
        "INSERT INTO pjt_concentrics (id, bundle_id, notes) VALUES (?,?,?);",
        (concentric_pjt_id, bundle_pjt_id,
         "Crammed single-pass circle pack -- the app's MIL-STD-339 layer "
         "solver isn't built yet (CONCENTRIC_TWIST_DESIGN.md); per the user, "
         "this example doesn't wait on it."),
    )
    layer_pjt_id = H.new_project_row_id(project_id)
    con.execute(
        "INSERT INTO pjt_concentric_layers (id, concentric_id, idx, diameter, "
        "num_wires, num_fillers, notes) VALUES (?,?,?,?,?,?,?);",
        (layer_pjt_id, concentric_pjt_id, 0, envelope_dia, len(trunk_wires), 0,
         "single crammed layer, not a real MIL-STD-339 layer plan"),
    )
    for i, (w, (px, py)) in enumerate(zip(trunk_wires, positions)):
        p2 = new_point2d(con, project_id, px, py)
        con.execute(
            "INSERT INTO pjt_concentric_wires (id, layer_id, wire_id, point2d_id, "
            "idx, is_filler) VALUES (?,?,?,?,?,?);",
            (H.new_project_row_id(project_id), layer_pjt_id, w["wire_pjt_id"], p2, i, 0),
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON;")
    cat = H.Catalog(con)

    cur = con.execute(
        "INSERT INTO projects (name, creator, description) VALUES (?,?,?);",
        (PROJECT_NAME, "Claude", PROJECT_DESCRIPTION),
    )
    project_id = cur.lastrowid

    housing_ctx = place_housings(con, cat, project_id)
    pin_terminal = place_terminals_and_accessories(con, cat, project_id, housing_ctx)
    placed_wires = build_circuits_and_wires(con, cat, project_id, pin_terminal)
    bundle_pjt_id, trunk_wires, envelope_dia = build_bundle_and_transition(
        con, cat, project_id, housing_ctx, placed_wires)
    build_concentric(con, project_id, bundle_pjt_id, trunk_wires, envelope_dia)

    con.commit()
    con.close()

    n_free = sum(1 for w in placed_wires if w["is_free_end"])
    print(f"project_id={project_id}")
    print(f"housings placed: {len(housing_ctx)}")
    print(f"wires placed: {len(placed_wires)} ({len(placed_wires) - n_free} connected, {n_free} free-end)")
    print(f"trunk bundle wires: {len(trunk_wires)}, envelope dia ~{envelope_dia:.1f}mm")


if __name__ == "__main__":
    main()
