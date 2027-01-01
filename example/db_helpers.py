"""Raw-sqlite3 helpers for building the example Solstice GXP harness project
directly in the real harness_designer.db -- no import of the `harness_designer`
package (avoids Config / circular-import issues entirely; see the project's
own MEMORY.md "Config is a live DB, not a fixture" rule).

Row ids are generated with a local, byte-for-byte reimplementation of
`harness_designer.database.id_generator`'s packing scheme (verified against
that module directly): 16 bytes, big-endian,
[project_id:24][timestamp_ns:64][reserved:20][version:4][user_id:16].
"""
import sqlite3
import threading
import time
import uuid
import ast

_PROJECT_ID_BITS = 24
_TIMESTAMP_BITS = 64
_VERSION_BITS = 4
_RESERVED_BITS = 20
_USER_ID_BITS = 16

_USER_ID_SHIFT = 0
_VERSION_SHIFT = _USER_ID_SHIFT + _USER_ID_BITS
_RESERVED_SHIFT = _VERSION_SHIFT + _VERSION_BITS
_TIMESTAMP_SHIFT = _RESERVED_SHIFT + _RESERVED_BITS
_PROJECT_ID_SHIFT = _TIMESTAMP_SHIFT + _TIMESTAMP_BITS

_PROJECT_ID_MASK = (1 << _PROJECT_ID_BITS) - 1
_TIMESTAMP_MASK = (1 << _TIMESTAMP_BITS) - 1
_VERSION_MASK = (1 << _VERSION_BITS) - 1
_USER_ID_MASK = (1 << _USER_ID_BITS) - 1
_FORMAT_VERSION = 1
_LOCAL_USER_ID = 0

NIL_UUID = b"\x00" * 16


class _MonotonicClock:
    def __init__(self):
        self._lock = threading.Lock()
        self._last = 0

    def next_ns(self) -> int:
        with self._lock:
            now = time.time_ns()
            if now <= self._last:
                now = self._last + 1
            self._last = now
            return now


_clock = _MonotonicClock()


def new_project_row_id(project_id: int) -> bytes:
    ts = _clock.next_ns()
    value = (
        ((project_id & _PROJECT_ID_MASK) << _PROJECT_ID_SHIFT)
        | ((ts & _TIMESTAMP_MASK) << _TIMESTAMP_SHIFT)
        | ((_FORMAT_VERSION & _VERSION_MASK) << _VERSION_SHIFT)
        | (_LOCAL_USER_ID & _USER_ID_MASK)
    )
    return value.to_bytes(16, byteorder="big", signed=False)


# ---------------------------------------------------------------------------
# Catalog lookups (read-only against the same connection the build script
# writes through -- these only ever SELECT).
# ---------------------------------------------------------------------------

class Catalog:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        self._cache = {}

    def _one(self, table: str, pn: str, cols: str = "id"):
        key = (table, pn, cols)
        if key in self._cache:
            return self._cache[key]
        cur = self.con.execute(f'SELECT {cols} FROM "{table}" WHERE part_number=?;', (pn,))
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"{table}: part_number {pn!r} not found in catalog")
        result = row if len(row.keys() if hasattr(row, "keys") else row) > 1 else row[0]
        self._cache[key] = result
        return result

    def housing_id(self, pn: str) -> bytes:
        return self._one("housings", pn)

    def housing_row(self, pn: str) -> sqlite3.Row:
        return self._one("housings", pn, cols="*")

    def terminal_id(self, pn: str) -> bytes:
        return self._one("terminals", pn)

    def seal_id(self, pn: str) -> bytes:
        return self._one("seals", pn)

    def tpa_lock_id(self, pn: str) -> bytes:
        return self._one("tpa_locks", pn)

    def cpa_lock_id(self, pn: str) -> bytes:
        return self._one("cpa_locks", pn)

    def cover_id(self, pn: str) -> bytes:
        return self._one("covers", pn)

    def bundle_cover_id(self, pn: str) -> bytes:
        return self._one("bundle_covers", pn)

    def bundle_cover_row(self, pn: str) -> sqlite3.Row:
        return self._one("bundle_covers", pn, cols="*")

    def transition_id(self, pn: str) -> bytes:
        return self._one("transitions", pn)

    def cavities_for_housing(self, housing_id: bytes) -> list:
        cur = self.con.execute(
            "SELECT id, idx, point3d, angle3d, quat3d, point2d, angle2d, quat2d "
            "FROM cavities WHERE housing_id=? ORDER BY idx;",
            (housing_id,),
        )
        return cur.fetchall()

    def wire_id_by_awg_color(self, spec: str, awg: int, base: str, stripe) -> bytes | None:
        """spec: 'M22759/16' (default) or 'M27500' (shielded). Returns None if
        no catalog row matches -- caller decides how to handle a gap."""
        cache_key = ("wire", spec, awg, base, stripe)
        if cache_key in self._cache:
            return self._cache[cache_key]
        if spec == "M22759/16":
            pn = f"M22759/16-{awg}-0" if stripe is None else None
            if stripe is None:
                cur = self.con.execute(
                    "SELECT w.id FROM wires w JOIN colors c ON w.color_id=c.id "
                    "WHERE w.part_number LIKE 'M22759/16-%' AND w.wire_size_awg=? "
                    "AND c.name=? AND w.stripe_color_id=X'00000000000000000000000000000000';",
                    (awg, base),
                )
            else:
                cur = self.con.execute(
                    "SELECT w.id FROM wires w "
                    "JOIN colors c ON w.color_id=c.id "
                    "JOIN colors s ON w.stripe_color_id=s.id "
                    "WHERE w.part_number LIKE 'M22759/16-%' AND w.wire_size_awg=? "
                    "AND c.name=? AND s.name=?;",
                    (awg, base, stripe),
                )
        elif spec == "M27500":
            # Single-conductor shielded, ETFE (150C) jacket, tin-plated braid --
            # one representative construction per AWG is enough for this example.
            cur = self.con.execute(
                "SELECT id FROM wires WHERE part_number LIKE ? AND wire_size_awg=? LIMIT 1;",
                (f"M27500-{awg}VA1T14", awg),
            )
        else:
            raise ValueError(spec)
        row = cur.fetchone()
        result = row[0] if row else None
        self._cache[cache_key] = result
        return result

    def wire_row(self, wire_id: bytes) -> sqlite3.Row:
        cur = self.con.execute(
            "SELECT id, part_number, od_mm, wire_size_cross, wire_size_awg "
            "FROM wires WHERE id=?;", (wire_id,),
        )
        return cur.fetchone()


def parse_point3d(text: str) -> tuple:
    """Catalog point3d/angle3d/quat3d columns are str(list) -- literal_eval them."""
    return tuple(ast.literal_eval(text))
