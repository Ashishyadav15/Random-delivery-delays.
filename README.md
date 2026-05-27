# FastBox Delivery System Simulator
### Python Assignment — Nexgensis Technologies Pvt. Ltd.

---

## Overview

A logistics simulator for **FastBox**, a fictional delivery company.  
Given a JSON file describing warehouses, agents, and packages, the program:

1. Parses the input data
2. Assigns each package to the nearest available agent (by Euclidean distance)
3. Simulates the full delivery run, computing distance traveled per agent
4. Outputs a `report.json` with per-agent stats and identifies the most efficient agent

---

## How to Run

### Requirements
- Python 3.9+ (no third-party libraries required — uses only the standard library)

### Basic usage
```bash
python delivery_system.py <input_file.json> <output_report.json>
```

### Examples
```bash
# Run with the provided base case
python delivery_system.py base_case.json report.json

# Run with a test case
python delivery_system.py test_cases/test_case_1.json report.json
```

---

## Input Format

The program supports **two JSON input formats**:

**Format A** (`base_case.json` style) — warehouses/agents as a list of objects:
```json
{
  "warehouses": [{"id": "W1", "location": [0, 0]}],
  "agents":     [{"id": "A1", "location": [5, 5]}],
  "packages":   [{"id": "P1", "warehouse_id": "W1", "destination": [30, 40]}]
}
```

**Format B** (test case style) — warehouses/agents as a dict:
```json
{
  "warehouses": {"W1": [0, 0]},
  "agents":     {"A1": [5, 5]},
  "packages":   [{"id": "P1", "warehouse": "W1", "destination": [30, 40]}]
}
```

Both formats are auto-detected and handled transparently.

---

## Output Format (`report.json`)

```json
{
  "A1": {
    "packages_delivered": 2,
    "total_distance": 121.21,
    "efficiency": 60.61
  },
  "A2": {
    "packages_delivered": 2,
    "total_distance": 79.21,
    "efficiency": 39.60
  },
  "A3": {
    "packages_delivered": 1,
    "total_distance": 14.14,
    "efficiency": 14.14
  },
  "best_agent": "A3"
}
```

- **`total_distance`** — sum of all travel legs (agent → warehouse + warehouse → destination)
- **`efficiency`** — `total_distance / packages_delivered` (lower = more efficient)
- **`best_agent`** — agent with the lowest efficiency score

---

## Project Structure

```
fastbox_delivery_system/
├── delivery_system.py       # Main solution
├── base_case.json           # Provided base test input
├── README.md                # This file
└── test_cases/
    ├── test_case_1.json
    ├── test_case_2.json
    ├── ...
    └── test_case_10.json
```

---

## Bonus Features Implemented

| Feature | Details |
|---|---|
| **ASCII Route Visualiser** | Prints a scaled grid map to the console showing agent start positions (A), warehouses (W), and delivery destinations (D) |
| **CSV Export — Top Performer** | Automatically saves the best agent's stats to `<report_name>_top_performer.csv` |

---

## Assumptions & Engineering Decisions

The following assumptions were made for scenarios not explicitly defined in the assignment:

| # | Scenario | Assumption Made |
|---|---|---|
| 1 | **Package assignment strategy** | Each package is assigned independently to the nearest agent based on the agent's *starting position*. No re-assignment happens after the first pass. |
| 2 | **Multi-package routing order** | When an agent has multiple packages, they are delivered in the order they were assigned (i.e., the order they appear in the input JSON). No route optimization (TSP) is applied. |
| 3 | **Agent position update between deliveries** | After delivering one package, the agent's current position is updated to the delivery destination before calculating distance for the next package. |
| 4 | **Tie-breaking (equidistant agents)** | When two agents are exactly equidistant from a warehouse, Python's `min()` selects the first one encountered (alphabetical by agent ID, since dicts preserve insertion order in Python 3.7+). |
| 5 | **"Best agent" definition** | Best agent = lowest `efficiency` score (total distance ÷ packages delivered), meaning they covered the least distance per package. Only agents who delivered at least one package are considered. |
| 6 | **Agents with zero packages** | Included in the report with `packages_delivered: 0`, `total_distance: 0.0`, `efficiency: 0.0`. They are excluded from best-agent selection. |
| 7 | **Dual input format support** | Both `base_case.json` (list-of-objects) and test case (dict) formats are supported, auto-detected at runtime. The `warehouse_id` and `warehouse` package keys are both accepted. |

---

## Sample Console Output

```
=======================================================
  FastBox Delivery Simulation
  Input : base_case.json
=======================================================
  Warehouses : 3
  Agents     : 3
  Packages   : 5

  Package assignments:
    A1 → ['P1', 'P4']
    A2 → ['P2', 'P5']
    A3 → ['P3']

  Delivery Report:
    A1: delivered=2, distance=121.21, efficiency=60.61 dist/pkg
    A2: delivered=2, distance=79.21,  efficiency=39.60 dist/pkg
    A3: delivered=1, distance=14.14,  efficiency=14.14 dist/pkg

  ★ Best Agent: A3
  ✓ Report saved → report.json

  Route Map (approximate):
  --------------------
  .............D......
  ...
  --------------------
  Legend: A=Agent  W=Warehouse  D=Destination  .=Empty

  ✓ Top performer exported → report_top_performer.csv
```

---

*Submitted for the Python Developer Assignment Round — Nexgensis Technologies Pvt. Ltd.*
