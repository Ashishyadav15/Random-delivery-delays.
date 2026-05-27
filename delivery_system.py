"""
FastBox Delivery System Simulator
----------------------------------
Simulates one day of logistics operations:
  - Reads a JSON file describing warehouses, agents, and packages
  - Assigns each package to the nearest available agent (by Euclidean distance
    from the agent's current position to the package's warehouse)
  - Simulates pickup + delivery, accumulating travel distance per agent
  - Produces a report.json with per-agent stats and the most efficient agent

Supports two JSON input formats:
  Format A (base_case.json): warehouses/agents as lists of {id, location}
  Format B (test_case_*.json): warehouses/agents as dicts {id: [x, y]}
"""

import json
import math
import sys
import csv
from pathlib import Path


# ── Helpers ──────────────────────────────────────────────────────────────────

def euclidean(p1: list, p2: list) -> float:
    """Return the Euclidean distance between two 2-D points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def normalize_input(data: dict) -> tuple[dict, dict, list]:
    """
    Accept both supported input formats and return:
      warehouses  – dict  { id: [x, y] }
      agents      – dict  { id: [x, y] }
      packages    – list  [ {id, warehouse_key, destination} ]
    """
    # --- warehouses ---
    raw_wh = data["warehouses"]
    if isinstance(raw_wh, list):
        # Format A: [{id: "W1", location: [x, y]}, ...]
        warehouses = {w["id"]: w["location"] for w in raw_wh}
    else:
        # Format B: {"W1": [x, y], ...}
        warehouses = raw_wh

    # --- agents ---
    raw_ag = data["agents"]
    if isinstance(raw_ag, list):
        agents = {a["id"]: list(a["location"]) for a in raw_ag}
    else:
        agents = {k: list(v) for k, v in raw_ag.items()}

    # --- packages ---
    packages = []
    for p in data["packages"]:
        wh_key = p.get("warehouse_id") or p.get("warehouse")
        packages.append({
            "id": p["id"],
            "warehouse": wh_key,
            "destination": p["destination"]
        })

    return warehouses, agents, packages


# ── Core logic ────────────────────────────────────────────────────────────────

def assign_packages(packages: list, warehouses: dict, agents: dict) -> dict:
    """
    Assign each package to the nearest agent.

    The assignment is greedy: for each package we find the agent
    whose current position is closest to the package's warehouse.
    We do NOT move agents during assignment — every agent competes
    from their starting position.

    Returns a dict: { agent_id: [list of package dicts] }
    """
    assignment = {aid: [] for aid in agents}

    for pkg in packages:
        wh_loc = warehouses[pkg["warehouse"]]
        # Find agent with minimum distance to this warehouse
        nearest_agent = min(
            agents.keys(),
            key=lambda aid: euclidean(agents[aid], wh_loc)
        )
        assignment[nearest_agent].append(pkg)

    return assignment


def simulate_deliveries(assignment: dict, warehouses: dict,
                        agents: dict) -> dict:
    """
    Simulate the delivery run for each agent.

    Each agent:
      1. Travels from their starting position to each package's warehouse
      2. Travels from the warehouse to the package's destination
      (Agent position updates after each delivery so multi-package routes
       chain correctly.)

    Returns a report dict:
      {
        agent_id: {
          "packages_delivered": int,
          "total_distance": float,
          "efficiency": float          # distance per package (lower = better)
        },
        "best_agent": agent_id         # agent with lowest efficiency score
      }
    """
    report = {}

    for agent_id, pkgs in assignment.items():
        current_pos = list(agents[agent_id])  # mutable copy
        total_dist = 0.0

        for pkg in pkgs:
            wh_loc = warehouses[pkg["warehouse"]]
            dest   = pkg["destination"]

            # Leg 1: current position → warehouse (pickup)
            total_dist += euclidean(current_pos, wh_loc)
            current_pos = list(wh_loc)

            # Leg 2: warehouse → destination (delivery)
            total_dist += euclidean(current_pos, dest)
            current_pos = list(dest)

        n_delivered = len(pkgs)
        efficiency  = round(total_dist / n_delivered, 2) if n_delivered > 0 else 0.0

        report[agent_id] = {
            "packages_delivered": n_delivered,
            "total_distance":     round(total_dist, 2),
            "efficiency":         efficiency          # distance per package
        }

    # Best agent = lowest efficiency (least distance per package)
    # Only consider agents that delivered at least one package
    active_agents = {k: v for k, v in report.items() if v["packages_delivered"] > 0}
    if active_agents:
        best = min(active_agents, key=lambda aid: active_agents[aid]["efficiency"])
    else:
        best = None
    report["best_agent"] = best

    return report


# ── ASCII route visualiser (bonus) ────────────────────────────────────────────

def ascii_routes(assignment: dict, warehouses: dict, agents: dict,
                 grid_size: int = 20) -> str:
    """
    Render a rough ASCII map showing agent start positions, warehouses,
    and delivery destinations on a scaled grid.
    """
    # Collect all coordinates to compute bounding box
    all_pts = list(agents.values()) + list(warehouses.values())
    for pkgs in assignment.values():
        for p in pkgs:
            all_pts.append(p["destination"])

    max_x = max(pt[0] for pt in all_pts) or 1
    max_y = max(pt[1] for pt in all_pts) or 1

    def scale(pt):
        col = round(pt[0] / max_x * (grid_size - 1))
        row = round(pt[1] / max_y * (grid_size - 1))
        return row, col

    grid = [["." for _ in range(grid_size)] for _ in range(grid_size)]

    # Mark warehouses as W
    for wid, loc in warehouses.items():
        r, c = scale(loc)
        grid[r][c] = "W"

    # Mark agent starts as A
    for aid, loc in agents.items():
        r, c = scale(loc)
        grid[r][c] = "A"

    # Mark destinations as D
    for pkgs in assignment.values():
        for p in pkgs:
            r, c = scale(p["destination"])
            if grid[r][c] == ".":
                grid[r][c] = "D"

    # Flip vertically so y=0 is at the bottom
    grid.reverse()
    lines = ["  " + "".join(row) for row in grid]
    lines.insert(0, "  " + "-" * grid_size)
    lines.append("  " + "-" * grid_size)
    lines.append("  Legend: A=Agent  W=Warehouse  D=Destination  .=Empty")
    return "\n".join(lines)


# ── CSV export (bonus) ────────────────────────────────────────────────────────

def export_top_performer_csv(report: dict, output_path: str) -> None:
    """Save the best agent's stats to a CSV file."""
    best = report.get("best_agent")
    if best is None:
        return
    stats = report[best]
    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "agent_id", "packages_delivered", "total_distance", "efficiency"
        ])
        writer.writeheader()
        writer.writerow({
            "agent_id":           best,
            "packages_delivered": stats["packages_delivered"],
            "total_distance":     stats["total_distance"],
            "efficiency":         stats["efficiency"]
        })
    print(f"  ✓ Top performer exported → {output_path}")


# ── Main entry point ──────────────────────────────────────────────────────────

def run(input_path: str, output_path: str = "report.json",
        verbose: bool = True) -> dict:
    """
    Full pipeline: read → assign → simulate → report.

    Args:
        input_path:  Path to the input JSON file.
        output_path: Where to write the output report JSON.
        verbose:     Print a human-readable summary to stdout.

    Returns the report dict.
    """
    # Step 1 – Read and parse JSON
    with open(input_path, "r") as f:
        raw_data = json.load(f)

    warehouses, agents, packages = normalize_input(raw_data)

    if verbose:
        print(f"\n{'='*55}")
        print(f"  FastBox Delivery Simulation")
        print(f"  Input : {input_path}")
        print(f"{'='*55}")
        print(f"  Warehouses : {len(warehouses)}")
        print(f"  Agents     : {len(agents)}")
        print(f"  Packages   : {len(packages)}")

    # Step 2 – Assign packages to nearest agents
    assignment = assign_packages(packages, warehouses, agents)

    if verbose:
        print("\n  Package assignments:")
        for aid, pkgs in assignment.items():
            ids = [p["id"] for p in pkgs]
            print(f"    {aid} → {ids if ids else '(none)'}")

    # Step 3 – Simulate deliveries
    report = simulate_deliveries(assignment, warehouses, agents)

    # Step 4 – Save report
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    if verbose:
        print("\n  Delivery Report:")
        for aid, stats in report.items():
            if aid == "best_agent":
                continue
            print(f"    {aid}: delivered={stats['packages_delivered']}, "
                  f"distance={stats['total_distance']:.2f}, "
                  f"efficiency={stats['efficiency']:.2f} dist/pkg")
        print(f"\n  ★ Best Agent: {report['best_agent']}")
        print(f"  ✓ Report saved → {output_path}")

        # Bonus: ASCII map
        print("\n  Route Map (approximate):")
        print(ascii_routes(assignment, warehouses, agents))

    # Bonus: export top performer to CSV
    csv_path = output_path.replace(".json", "_top_performer.csv")
    export_top_performer_csv(report, csv_path)

    return report


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    input_file  = sys.argv[1] if len(sys.argv) > 1 else "data.json"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "report.json"
    run(input_file, output_file, verbose=True)
