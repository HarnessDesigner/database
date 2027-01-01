# Example harness data: 2008 Pontiac Solstice GXP (LNF 2.0L turbo), under-hood
# engine/ABS/SRS/front-lamp subset. Derived from GM ProDemand connector-end-view
# PDFs (pin/wire/circuit tables) and the user's own "solstice connectors.c" BOM
# (housing/terminal/seal/lock/cover part numbers). See CLAUDE conversation log
# for full provenance; this module is pure data, no DB access.
#
# Circuit numbers are the ground truth for connectivity: two pins anywhere in
# this data sharing a circuit number are the same physical wire. A pin whose
# circuit number appears nowhere else here is a FREE END (its far end is a
# fusebox, relay, ground stud, or a sub-harness/module not modeled in this
# example) -- per the user's explicit instruction, those wires still exist
# (bundled toward their real destination) but terminate unconnected.

# ---------------------------------------------------------------------------
# Placed connector instances. Each entry:
#   housing_pn   : catalog `housings.part_number`
#   pins         : {pin_label: circuit_number_str}
#   terminal_pn / seal_pn : BOM part numbers (may vary per instance even for
#                  the same housing, e.g. generator's 2 populated pins use a
#                  different terminal/seal pair than the parking-lamp jumper's
#                  4 populated pins)
#   terminal_seal_overrides : {pin_label: (terminal_pn, seal_pn)} when an
#                  instance mixes terminal/seal sizes across its own pins
#                  (e.g. the ECM connectors, which pick terminal/seal by each
#                  wire's own gauge)
#   lock_pn      : TPA lock part number, or None
#   cpa_pn       : CPA lock part number, or None
#   cover_pn     : connector cover/cavity-plug part number, or None
#   shielded_pins: set of pin labels whose wire must be shielded cable
#                  (M27500, per the user's 2026-10-27 instruction: knock
#                  sensors need shielding in this build; CMP/CKP/injectors
#                  also need shielding by the same rule but none of those
#                  three components are among the 18 housings in this build)
#   zone         : rough engine-bay placement tag, used by the build script
#                  to generate plausible 3D coordinates
# ---------------------------------------------------------------------------

INSTANCES = {

    "ECM_X1": {
        "housing_pn": "1 928 404 781", "zone": "ecm",
        "pins": {
            "6": "428", "10": "225", "24": "581", "30": "23", "36": "2918",
            "38": "598", "39": "2701", "42": "808", "44": "2761", "48": "582",
            "59": "496", "60": "2303", "64": "407", "66": "7330", "67": "3111",
            "68": "5279", "82": "410", "83": "1716", "84": "1876", "86": "7329",
            "88": "2752", "89": "486", "90": "485", "91": "5278", "92": "3110",
            "95": "597", "96": "3113",
            "55": "2121", "56": "2124", "79": "2123", "80": "2122",  # IC1/4/3/2 Control
            "1": "5282", "2": "5284",  # VVT exhaust/intake solenoid control
            "13": "2130",  # Coil 4 Low Reference
            "78": "2129",  # Coil 1/2/3 Low Reference -- shared via a splice not
                           # modeled in this example; wired to COIL1 only below,
                           # COIL2/COIL3 pin 2 are left as free ends (see notes).
        },
        "terminal_seal_overrides": "ecm_by_gauge",  # resolved in db_helpers
        # Secondary locking, 96P/1.2 family (762); 96P/2.8 (763) doesn't
        # exist in the catalog -- the BOM itself flagged it as uncertain.
        # These are CPA locks per the catalog (cpa_locks), not TPA.
        "lock_pn": None, "cpa_pn": "1 928 404 762",
        "cover_pn": "1 928 404 773",
    },
    "ECM_X2": {
        "housing_pn": "1 928 404 916", "zone": "ecm",
        "pins": {
            "7": "3122", "11": "5514", "13": "492", "22": "2760", "23": "3121",
            "35": "2700", "38": "3120", "39": "380", "50": "6289",
        },
        "terminal_seal_overrides": "ecm_by_gauge",
        # Secondary locking, 58P/1.2 family (760); 58P/2.8 (761) also exists
        # but is skipped -- only one cpa_pn slot modeled per instance.
        "lock_pn": None, "cpa_pn": "1 928 404 760",
        "cover_pn": "1 928 404 917",
    },

    "HO2S_1": {
        "housing_pn": "1 928 404 900", "zone": "exhaust_manifold",
        "pins": {"1": "5279", "2": "3111", "3": "3113", "4": "5291",
                 "5": "5278", "6": "3110"},
        # BOM cited 1241380-1, not in the catalog; 1241375-1 is the matching
        # TE AMP MCP 1.5K receptacle terminal actually present (same family,
        # same .5-1mm2/1.6mm tab), confirmed 2026-10-27.
        "terminal_pn": "1241375-1", "seal_pn": "1 928 300 599",
        "lock_pn": None, "cpa_pn": None, "cover_pn": None,
    },
    "FRP": {
        "housing_pn": "1 928 403 966", "zone": "fuel_rail",
        "pins": {"1": "808", "2": "2918", "3": "598"},
        "terminal_pn": "1 928 498 056", "seal_pn": "1 928 300 599",
        "lock_pn": None, "cpa_pn": None, "cover_pn": None,
    },
    "TMAP": {
        "housing_pn": "1 928 403 736", "zone": "intake_manifold",
        "pins": {"A": "407", "B": "7329", "C": "597", "D": "7330"},
        "terminal_pn": "1 928 498 056", "seal_pn": "1 928 300 599",
        "lock_pn": None, "cpa_pn": None, "cover_pn": None,
    },

    "GENERATOR": {
        "housing_pn": "12186568", "zone": "front_of_engine",
        "pins": {"B": "225", "C": "23"},  # A, D not used -> cavity plugs
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "plug_pn": "12059168", "plugged_pins": ["A", "D"],
        "lock_pn": "12047948", "cpa_pn": None, "cover_pn": None,
    },
    "X102": {
        "housing_pn": "12186568", "zone": "right_front_lamp",
        "pins": {"A": "15", "B": "9", "C": "2234", "D": "250"},
        "terminal_pn": "12048074", "seal_pn": "15324973",
        "lock_pn": "12047948", "cpa_pn": None, "cover_pn": None,
    },
    "X103": {
        "housing_pn": "12186568", "zone": "left_front_lamp",
        "pins": {"A": "14", "B": "9", "C": "2234", "D": "150"},
        "terminal_pn": "12048074", "seal_pn": "15324973",
        "lock_pn": "12047948", "cpa_pn": None, "cover_pn": None,
    },

    "THROTTLE_BODY": {
        "housing_pn": "15355297", "zone": "intake_manifold",
        "pins": {"A": "582", "B": "581", "C": "2752", "D": "485",
                 "E": "2701", "F": "486"},
        # 4 pins at 22-20 AWG terminal, 2 pins (A,B, the higher-current motor
        # control pins) at 18-16 AWG -- per the BOM's two-tray listing.
        "terminal_seal_overrides": {
            "A": ("12191819", "15366060"), "B": ("12191819", "15366060"),
            "C": ("12191818", "15366021"), "D": ("12191818", "15366021"),
            "E": ("12191818", "15366021"), "F": ("12191818", "15366021"),
        },
        "lock_pn": None, "cpa_pn": "15317832", "cover_pn": None,
    },

    "KS1": {
        "housing_pn": "12077900", "zone": "engine_block",
        "pins": {"A": "496", "B": "1716"},
        "terminal_pn": "12084201", "seal_pn": "15324983",
        "lock_pn": "12077904", "cpa_pn": "12052834", "cover_pn": None,
        "shielded_pins": {"A", "B"},
    },
    "KS2": {
        "housing_pn": "12077900", "zone": "engine_block",
        "pins": {"A": "1876", "B": "2303"},
        "terminal_pn": "12084201", "seal_pn": "15324983",
        "lock_pn": "12077904", "cpa_pn": "12052834", "cover_pn": None,
        "shielded_pins": {"A", "B"},
    },

    "HO2S_2": {
        "housing_pn": "15326423", "zone": "exhaust_downstream",
        "pins": {"A": "3121", "B": "3120", "C": "3122", "D": "5291"},
        "terminal_pn": "12077628", "seal_pn": "15324974",
        "lock_pn": "12160826", "cpa_pn": "12077979", "cover_pn": None,
    },

    "EVAP_PURGE": {
        "housing_pn": "12052643", "zone": "intake_manifold",
        "pins": {"A": "5291", "B": "428"},
        "terminal_pn": "12048074", "seal_pn": "15324973",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },
    "ECT": {
        "housing_pn": "15449028", "zone": "engine_block",
        "pins": {"A": "2761", "B": "410"},
        "terminal_pn": "15326266", "seal_pn": "15366022",
        "lock_pn": "15305024", "cpa_pn": None, "cover_pn": None,
    },
    "VVT_INTAKE": {
        "housing_pn": "15335987", "zone": "cylinder_head_intake",
        "pins": {"A": "5293", "B": "5284"},
        "terminal_pn": "15326266", "seal_pn": "15366022",
        "lock_pn": "15305024", "cpa_pn": "15317832", "cover_pn": None,
    },
    "VVT_EXHAUST": {
        "housing_pn": "15336004", "zone": "cylinder_head_exhaust",
        "pins": {"A": "5293", "B": "5282"},
        "terminal_pn": "15326266", "seal_pn": "15366022",
        "lock_pn": "15305024", "cpa_pn": "15317832", "cover_pn": None,
    },

    "AC_PRESSURE": {
        "housing_pn": "15477863", "zone": "ac_line_front",
        "pins": {"1": "5514", "2": "2700", "3": "380"},
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },
    "AC_CLUTCH": {
        "housing_pn": "12052644", "zone": "ac_compressor",
        "pins": {"A": "250", "B": "59"},
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },

    "WASHER_PUMP": {
        "housing_pn": "12052641", "zone": "washer_bottle",
        "pins": {"A": "228", "B": "250"},
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },
    "BRAKE_FLUID": {
        "housing_pn": "12052641", "zone": "master_cylinder",
        "pins": {"A": "849", "B": "451"},
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },
    "COOLANT_LEVEL": {
        "housing_pn": "12052641", "zone": "coolant_bottle",
        "pins": {"A": "1478", "B": "451"},
        "terminal_pn": "12084200", "seal_pn": "15324974",
        "lock_pn": "12052634", "cpa_pn": None, "cover_pn": None,
    },

    "MAF": {
        "housing_pn": "13519051", "zone": "air_intake_duct",
        "pins": {"A": "492", "B": "451", "C": "5291", "D": "2760", "E": "6289"},
        "terminal_pn": "12191818", "seal_pn": "15366021",
        "lock_pn": "15418547", "cpa_pn": "15317832", "cover_pn": None,
    },

    "COIL1": {
        "housing_pn": "15466325", "zone": "cylinder_1",
        "pins": {"1": "450", "2": "2129", "3": "2121", "4": "5292"},
        "terminal_pn": "12191818", "seal_pn": "15366021",
        "lock_pn": "15418546", "cpa_pn": "15317832", "cover_pn": None,
    },
    "COIL2": {
        "housing_pn": "15466325", "zone": "cylinder_2",
        "pins": {"1": "450", "2": "2129", "3": "2122", "4": "5292"},
        "terminal_pn": "12191818", "seal_pn": "15366021",
        "lock_pn": "15418546", "cpa_pn": "15317832", "cover_pn": None,
    },
    "COIL3": {
        "housing_pn": "15466325", "zone": "cylinder_3",
        "pins": {"1": "450", "2": "2129", "3": "2123", "4": "5292"},
        "terminal_pn": "12191818", "seal_pn": "15366021",
        "lock_pn": "15418546", "cpa_pn": "15317832", "cover_pn": None,
    },
    "COIL4": {
        "housing_pn": "15466325", "zone": "cylinder_4",
        "pins": {"1": "450", "2": "2130", "3": "2124", "4": "5292"},
        "terminal_pn": "12191818", "seal_pn": "15366021",
        "lock_pn": "15418546", "cpa_pn": "15317832", "cover_pn": None,
    },
}

# ECM's shared terminal/seal pool, selected per-wire by that wire's own
# cross-section (mm^2), per the BOM's four size classes. db_helpers picks
# from this by the resolved wire part's wire_size_cross.
ECM_TERMINAL_SEAL_BY_GAUGE = [
    # (max_cross_mm2_inclusive, terminal_pn, seal_pn)
    (0.5, "1 928 498 679", "1 928 300 934"),   # Matrix 1.2, 0.35-0.5mm2, red
    (1.0, "1 928 498 056", "1 928 300 599"),   # BDK 2.8, 0.5-1.0mm2, blue
    (2.5, "1 928 498 057", "1 928 300 600"),   # BDK 2.8, 1.5-2.5mm2, white
]

# Circuits whose destination is NOT one of this example's 18 housings:
# documents *why* a pin is a free end, for the circuit/wire notes field.
FREE_END_REASONS = {
    "5290": "Ignition 1 Voltage -- fused supply from the underhood fuse box (not modeled)",
    "5291": "Ignition 1 Voltage -- fused supply from the underhood fuse box (not modeled)",
    "5292": "Ignition 1 Voltage (coil feed) -- fused supply from the underhood fuse box (not modeled)",
    "5293": "Powertrain Main Relay Fused Supply -- relay/fusebox not modeled",
    "450": "Ground -- engine block ground stud (not modeled as a housing)",
    "451": "Ground -- body/chassis ground point (not modeled as a housing)",
    "250": "Ground -- body/chassis ground point (not modeled as a housing)",
    "150": "Ground -- X103 inline splice, far side (forward lamp harness) not modeled",
    "15": "Right Turn Signal Lamp Supply -- X102 inline splice, far side (forward lamp harness) not modeled",
    "14": "Left Turn Signal Lamp Supply -- X103 inline splice, far side (forward lamp harness) not modeled",
    "9": "Park Lamp Supply Voltage -- X102/X103 inline splice, far side not modeled",
    "2234": "Front Fog Lamp Supply Voltage -- X102/X103 inline splice, far side not modeled",
    "228": "Windshield Washer Pump Control -- body control module not modeled",
    "849": "Brake Fluid Level Sensor Signal -- IPC/BCM not modeled",
    "1478": "Coolant Level Switch Signal -- IPC/BCM not modeled",
    "59": "A/C Compressor Clutch Supply Voltage -- A/C relay not modeled (ECM circuit 459, the relay COIL control, is a different physical wire from this one)",
}

# Per-(instance, pin) wire gauge (mm^2) and GM 2-letter color code, exactly as
# printed on that component's own GM connector/pin-table sheet. An ECM pin
# reuses its matched partner's spec below (the wire is one continuous part
# number end to end) rather than repeating a possibly-inconsistent value from
# the ECM's own sheet -- GM's ECM-side and sensor-side sheets occasionally
# disagree on wire color (not gauge) for the same circuit (e.g. circuit 2918
# prints "YE" on the ECM X1 sheet but "GY" on the FRP sheet); the sensor's own
# sheet is treated as authoritative here.
PIN_WIRE_SPEC = {
    "GENERATOR": {"B": (0.35, "OG"), "C": (0.35, "GY")},
    "X102": {"A": (0.5, "D-BU"), "B": (0.5, "BN"), "C": (0.8, "PU"), "D": (0.8, "BK")},
    "X103": {"A": (0.5, "L-BU"), "B": (0.5, "BN"), "C": (0.8, "PU"), "D": (0.8, "BK")},
    "HO2S_1": {"1": (0.5, "WH"), "2": (0.5, "TN/WH"), "3": (0.5, "GY/WH"), "4": (0.5, "PK/BK"),
               "5": (0.5, "L-GN"), "6": (0.5, "PU/WH")},
    "FRP": {"1": (0.5, "GY"), "2": (0.5, "GY"), "3": (0.5, "GY")},
    "TMAP": {"A": (0.5, "TN"), "B": (0.5, "L-BU"), "C": (0.5, "GY"), "D": (0.5, "PU")},
    "THROTTLE_BODY": {"A": (0.8, "BN"), "B": (0.8, "YE"), "C": (0.5, "TN"),
                       "D": (0.5, "D-GN"), "E": (0.5, "GY"), "F": (0.5, "PU")},
    "KS1": {"A": (0.5, "D-BU"), "B": (0.5, "GY")},
    "KS2": {"A": (0.5, "L-BU"), "B": (0.5, "GY")},
    "HO2S_2": {"A": (0.5, "TN/WH"), "B": (0.5, "PU"), "C": (0.5, "GY/WH"), "D": (0.5, "PK/BK")},
    "EVAP_PURGE": {"A": (0.5, "PK/BK"), "B": (0.5, "D-GN/WH")},
    "ECT": {"A": (0.5, "TN"), "B": (0.5, "YE")},
    "VVT_INTAKE": {"A": (0.5, "PK/BK"), "B": (0.5, "PU")},
    "VVT_EXHAUST": {"A": (0.5, "PK/BK"), "B": (0.5, "L-GN")},
    "AC_PRESSURE": {"1": (0.35, "TN"), "2": (0.35, "GY"), "3": (0.35, "OG/BK")},
    "AC_CLUTCH": {"A": (0.5, "BK"), "B": (0.5, "D-GN")},
    "WASHER_PUMP": {"A": (0.5, "OG"), "B": (0.5, "BK")},
    "BRAKE_FLUID": {"A": (0.5, "PK"), "B": (0.5, "BK/WH")},
    "COOLANT_LEVEL": {"A": (0.5, "L-GN"), "B": (0.5, "BK/WH")},
    "MAF": {"A": (0.35, "YE"), "B": (0.35, "BK/WH"), "C": (0.35, "PK/BK"),
            "D": (0.35, "TN"), "E": (0.35, "L-BU")},
    "COIL1": {"1": (0.5, "BK"), "2": (0.35, "BN"), "3": (0.35, "PU"), "4": (0.5, "PK/BK")},
    "COIL2": {"1": (0.5, "BK"), "2": (0.35, "BN"), "3": (0.35, "OG/WH"), "4": (0.5, "PK/BK")},
    "COIL3": {"1": (0.5, "BK"), "2": (0.35, "BN"), "3": (0.35, "L-BU"), "4": (0.5, "PK/BK")},
    "COIL4": {"1": (0.5, "BK"), "2": (0.35, "BN/WH"), "3": (0.35, "D-GN/WH"), "4": (0.5, "PK/BK")},
}

# Derived: circuit_num -> (gauge, color), from whichever non-ECM instance's
# own pin carries that circuit (every circuit in this build has exactly one
# non-ECM side; an ECM pin reuses its partner's spec through this map).
CIRCUIT_WIRE_SPEC = {}
for _iid, _pins in PIN_WIRE_SPEC.items():
    for _pin, _spec in _pins.items():
        _circuit = INSTANCES[_iid]["pins"][_pin]
        CIRCUIT_WIRE_SPEC[_circuit] = _spec
del _iid, _pins, _pin, _spec, _circuit

# Base/stripe MIL wire-color code (M22759 family): index 0 = Black, 1..9 as
# printed on the GM diagrams' own legend order.
MIL_COLOR_ORDER = ["Black", "Brown", "Red", "Orange", "Yellow",
                    "Green", "Blue", "Violet", "Gray", "White"]

# GM 2-letter wire-color code -> (base, stripe|None) in the MIL_COLOR_ORDER
# palette above. Not a literal translation (GM uses more colors than the
# 9-wire MIL code provides) -- each GM code gets its own fixed, distinct
# base/stripe pair so the mapping is 1:1 and reproducible.
GM_COLOR_TO_MIL = {
    "BK": ("Black", None), "WH": ("White", None), "GY": ("Gray", None),
    "BN": ("Brown", None), "RD": ("Red", None), "OG": ("Orange", None),
    "YE": ("Yellow", None), "GN": ("Green", None), "PU": ("Violet", None),
    "TN": ("White", "Brown"), "PK": ("Red", "White"),
    "L-BU": ("Blue", "White"), "D-BU": ("Blue", "Black"),
    "L-GN": ("Green", "White"), "D-GN": ("Green", "Black"),
    "BK/WH": ("Black", "White"), "GY/WH": ("Gray", "White"),
    "BN/WH": ("Brown", "White"), "OG/BK": ("Orange", "Black"),
    "OG/WH": ("Orange", "White"), "TN/BK": ("White", "Black"),
    "TN/WH": ("White", "Gray"), "PK/BK": ("Red", "Black"),
    "D-GN/WH": ("Green", "Gray"), "RD/WH": ("Red", "Gray"),
    "PU/WH": ("Violet", "White"), "WH/BK": ("White", "Black"),
}
