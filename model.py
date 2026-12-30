# Instance: FG-04F371B9DC
# Formal constraint model (reconciled against Sections A-H) using Z3 Optimize

import json
from z3 import Int, Optimize, Or, Sum, If, sat

INSTANCE = "FG-04F371B9DC"
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}
TIER_TO_LINE = {v: k for k, v in TIER.items()}
JOBS = [f"J{i}" for i in range(1, 19)]

COST = {
    "J1":  {"M1": 1,  "M2": 10, "M3": 11, "M4": 13, "M5": 13, "M6": 13},
    "J2":  {"M1": 12, "M2": 12, "M3": 11, "M4": 13, "M5": 3,  "M6": 12},
    "J3":  {"M1": 11, "M2": 3,  "M3": 13, "M4": 12, "M5": 13, "M6": 12},
    "J4":  {"M1": 11, "M2": 7,  "M3": 13, "M4": 7,  "M5": 12, "M6": 1},
    "J5":  {"M1": 11, "M2": 8,  "M3": 1,  "M4": 12, "M5": 12, "M6": 9},
    "J6":  {"M1": 12, "M2": 10, "M3": 2,  "M4": 13, "M5": 11, "M6": 13},
    "J7":  {"M1": 1,  "M2": 13, "M3": 11, "M4": 9,  "M5": 13, "M6": 8},
    "J8":  {"M1": 7,  "M2": 10, "M3": 11, "M4": 3,  "M5": 9,  "M6": 10},
    "J9":  {"M1": 11, "M2": 3,  "M3": 7,  "M4": 12, "M5": 12, "M6": 10},
    "J10": {"M1": 10, "M2": 8,  "M3": 3,  "M4": 11, "M5": 12, "M6": 13},
    "J11": {"M1": 1,  "M2": 10, "M3": 7,  "M4": 8,  "M5": 9,  "M6": 13},
    "J12": {"M1": 12, "M2": 7,  "M3": 8,  "M4": 10, "M5": 7,  "M6": 2},
    "J13": {"M1": 11, "M2": 1,  "M3": 11, "M4": 11, "M5": 9,  "M6": 13},
    "J14": {"M1": 8,  "M2": 8,  "M3": 8,  "M4": 3,  "M5": 9,  "M6": 9},
    "J15": {"M1": 11, "M2": 13, "M3": 13, "M4": 11, "M5": 2,  "M6": 8},
    "J16": {"M1": 13, "M2": 8,  "M3": 12, "M4": 8,  "M5": 10, "M6": 2},
    "J17": {"M1": 1,  "M2": 13, "M3": 10, "M4": 2,  "M5": 10, "M6": 13},
    "J18": {"M1": 1,  "M2": 7,  "M3": 12, "M4": 12, "M5": 10, "M6": 7},
}

# Reconciled Section B + Section G (J11 keeps M1!)
ELIGIBILITY = {
    "J1":  ["M1", "M3", "M5"],
    "J2":  ["M1", "M3", "M4", "M5"],
    "J3":  ["M2", "M5"],
    "J4":  ["M1", "M6"],
    "J5":  ["M1", "M2", "M3", "M6"],
    "J6":  ["M2", "M3", "M4", "M5"],
    "J7":  ["M1", "M2", "M4", "M6"],
    "J8":  ["M1", "M2", "M4"],
    "J9":  ["M2", "M6"],
    "J10": ["M1", "M2", "M3"],
    "J11": ["M1", "M3", "M4", "M6"],  # Section G waives Section F ban on M1
    "J12": ["M4", "M6"],
    "J13": ["M2", "M5", "M6"],
    "J14": ["M1", "M4", "M5", "M6"],
    "J15": ["M4", "M5"],
    "J16": ["M1", "M2", "M3", "M6"],
    "J17": ["M1", "M4"],
    "J18": ["M1", "M2", "M5", "M6"],
}

CONFLICTS = [("J18", "J2"), ("J11", "J3"), ("J11", "J14"), ("J7", "J8"), ("J10", "J7")]
PRECEDENCE = [("J6", "J14"), ("J1", "J5"), ("J8", "J4"), ("J17", "J15")]

opt = Optimize()
line = {j: Int(f"line_{j}") for j in JOBS}

# Section B + G: Every job assigned to exactly one cleared line (tier 1..6)
for j in JOBS:
    opt.add(Or([line[j] == TIER[m] for m in ELIGIBILITY[j]]))

# Section A: Line capacity <= 4
for t in range(1, 7):
    opt.add(Sum([If(line[j] == t, 1, 0) for j in JOBS]) <= 4)

# Section C: Separations
for a, b in CONFLICTS:
    opt.add(line[a] != line[b])

# Section D: Tier precedence (strictly lower tier number)
for a, b in PRECEDENCE:
    opt.add(line[a] < line[b])

# Section E (distractor) intentionally NOT encoded.
# Section E2: M2 (tier 2) runs EXACTLY 3 jobs
opt.add(Sum([If(line[j] == 2, 1, 0) for j in JOBS]) == 3)

# Minimize total running cost (target <= 35)
total_cost = Sum([
    Sum([If(line[j] == TIER[m], COST[j][m], 0) for m in ELIGIBILITY[j]])
    for j in JOBS
])
opt.add(total_cost <= 35)
opt.minimize(total_cost)

assert opt.check() == sat, "No feasible schedule found!"
sol = opt.model()

assignment = {j: TIER_TO_LINE[sol[line[j]].as_long()] for j in JOBS}
objective = sum(COST[j][assignment[j]] for j in JOBS)

# Independent verification of all rules
assert all(sum(1 for j in JOBS if assignment[j] == m) <= 4 for m in LINES)
assert sum(1 for j in JOBS if assignment[j] == "M2") == 3
assert all(assignment[j] in ELIGIBILITY[j] for j in JOBS)
assert all(assignment[a] != assignment[b] for a, b in CONFLICTS)
assert all(TIER[assignment[a]] < TIER[assignment[b]] for a, b in PRECEDENCE)
assert objective == sol.evaluate(total_cost).as_long() and objective <= 35

output = {
    "assignment": assignment,
    "objective": objective,
    "model_url": "PASTE_YOUR_PUBLIC_RAW_URL_HERE",
}
print(json.dumps(output, indent=2))