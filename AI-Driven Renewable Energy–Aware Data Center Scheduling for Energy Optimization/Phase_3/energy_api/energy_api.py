# energy_api.py
from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from prometheus_client import generate_latest, Gauge, CONTENT_TYPE_LATEST
import copy
import math

app = Flask(__name__)
CORS(app)

# Prometheus Metrics
CO2_SAVED_GAUGE = Gauge('scheduler_co2_saved_kg', 'CO2 saved in kg by using NSGA-II over Greedy')
NSGA_COVERAGE_GAUGE = Gauge('scheduler_nsga_coverage_ratio', 'Coverage ratio of NSGA-II allocation')
GREEDY_COVERAGE_GAUGE = Gauge('scheduler_greedy_coverage_ratio', 'Coverage ratio of Greedy allocation')
NSGA_GRID_DRAW_GAUGE = Gauge('scheduler_nsga_grid_draw_watts', 'Grid draw in watts for NSGA-II')
GREEDY_GRID_DRAW_GAUGE = Gauge('scheduler_greedy_grid_draw_watts', 'Grid draw in watts for Greedy')


# In-memory node store (user will add)
nodes_store = []

def _f(v, default=0.0):
    try:
        return float(v)
    except:
        return default

@app.route("/reset", methods=["POST"])
def reset_nodes():
    global nodes_store
    nodes_store = []
    return jsonify({"message":"Nodes reset"}), 200

@app.route("/add_node", methods=["POST"])
def add_node():
    data = request.get_json(force=True)
    if not data or "node" not in data:
        return jsonify({"error":"Invalid input, require 'node' field"}), 400

    entry = {
        "node": str(data.get("node")),
        "area": str(data.get("area","")),
        "solar": _f(data.get("solar",0)),
        "wind": _f(data.get("wind",0)),
        "battery": _f(data.get("battery",0)),   # percent 0-100
        "load": _f(data.get("load",0)),         # watts
    }
    nodes_store.append(entry)
    return jsonify({"message": f"Node '{entry['node']}' added", "node": entry}), 201

@app.route("/nodes", methods=["GET"])
def get_nodes():
    return jsonify(nodes_store), 200

# ALGORITHMS 

def greedy_allocate(nodes, energy_budget=1000):
    """
    Greedy: sort by capacity (solar+wind+battery_weight), allocate top-down.
    Returns list with 'assigned' field set.
    """
    arr = copy.deepcopy(nodes)
    for n in arr:
        # capacity = instantaneous renewable + dischargeable battery (battery weight 2)
        n["capacity"] = max(0.0, n.get("solar",0) + n.get("wind",0) + (n.get("battery",0) * 2.0))
        n["assigned"] = 0
        n["explanation"] = ""

    sorted_nodes = sorted(arr, key=lambda x: x["capacity"], reverse=True)
    budget = float(energy_budget)

    for n in sorted_nodes:
        cap = n["capacity"]
        # allocate as much as possible: min(load, capacity, remaining budget)
        assign = int(min(n.get("load",0), cap, budget))
        n["assigned"] = assign
        budget -= assign
        n["explanation"] = f"Greedy assigned {assign}W (cap={cap:.0f}, load={n.get('load',0):.0f})"

    # Return sorted list so dashboard shows in same order as greedy ranking
    return sorted_nodes

def nsga2_allocate(nodes, energy_budget=1000):
    """
    NSGA-II inspired allocator (proportional multi-objective allocation).
    Steps:
      1) compute normalized objectives and combined 'score'
      2) convert scores to positive weights
      3) allocate energy_budget proportionally to weights subject to per-node capacity and load
      4) if leftover budget remains, do a second pass greedily to fill unmet demands
    Returns list with 'assigned_ai' and 'score' fields set.
    """
    arr = copy.deepcopy(nodes)

    # Normalization constants (tunable)
    MAX_SOLAR, MAX_WIND, MAX_BATTERY, MAX_LOAD = 300.0, 200.0, 100.0, 400.0

    # Multi-objective weights (tunable)
    W_SOLAR, W_WIND, W_BATTERY, W_LOAD = 0.35, 0.25, 0.30, 0.10

    # Compute normalized score
    for n in arr:
        s = min(n.get("solar",0) / MAX_SOLAR, 1.0)
        w = min(n.get("wind",0) / MAX_WIND, 1.0)
        b = min(n.get("battery",0) / MAX_BATTERY, 1.0)
        l = min(n.get("load",0) / MAX_LOAD, 1.0)

        renew_score = W_SOLAR * s + W_WIND * w + W_BATTERY * b
        load_penalty = W_LOAD * l
        score = renew_score - load_penalty
        n["score"] = score

        n["capacity"] = max(0.0, n.get("solar",0) + n.get("wind",0) + (1.2 * n.get("battery",0)))  # battery contributes, smaller weight than greedy
        n["assigned_ai"] = 0
        n["explanation"] = ""

    # Convert scores to positive weights for proportional allocation.
    # Use softplus-like transformation: weight = max(0.0001, score - min_score + epsilon)
    scores = [n["score"] for n in arr]
    min_score = min(scores) if scores else 0.0
    eps = 1e-3
    weights = []
    for n in arr:
        w = max(eps, (n["score"] - min_score) + 0.01)  # shift so smallest becomes small positive
        weights.append(w)

    total_weight = sum(weights) or 1.0
    budget = float(energy_budget)

    # First pass: proportional allocation (bounded by node's load and capacity)
    for i, n in enumerate(arr):
        proportional_share = (weights[i] / total_weight) * budget
        alloc = int(min(n.get("load",0), n.get("capacity",0), round(proportional_share)))
        n["assigned_ai"] = alloc

    # Reduce budget by assigned so far
    assigned_so_far = sum(n["assigned_ai"] for n in arr)
    remaining = max(0.0, budget - assigned_so_far)

    # Second pass: if remaining budget exists, give to nodes with unmet demand and highest score (greedy leftover)
    if remaining > 0:
        # nodes that still need energy sorted by score desc
        needers = sorted(arr, key=lambda x: (x.get("score",0), x.get("load",0)-x.get("assigned_ai",0)), reverse=True)
        for n in needers:
            if remaining <= 0:
                break
            unmet = int(max(0, n.get("load",0) - n.get("assigned_ai",0)))
            cap_left = int(max(0, n.get("capacity",0) - n.get("assigned_ai",0)))
            give = int(min(unmet, cap_left, remaining))
            if give > 0:
                n["assigned_ai"] += give
                remaining -= give

    # Build explanations
    for n in arr:
        n["explanation"] = (
            f"NSGA-II-inspired alloc {n['assigned_ai']}W | score={n['score']:.3f} | "
            f"cap={n['capacity']:.0f} | load={n['load']:.0f}"
        )

    # Return arr sorted by score (descending) so UI shows NSGA priority ordering
    arr_sorted = sorted(arr, key=lambda x: x["score"], reverse=True)
    return arr_sorted

# Metrics util (same as before)
def compute_metrics(allocation_list, assigned_key="assigned"):
    total_assigned = sum(float(n.get(assigned_key,0)) for n in allocation_list)
    total_load = sum(float(n.get("load",0)) for n in allocation_list)
    coverage = (total_assigned / total_load) if total_load>0 else 0.0
    grid_draw = sum(max(0.0, float(n.get("load",0)) - float(n.get(assigned_key,0))) for n in allocation_list)
    return {
        "total_assigned": total_assigned,
        "total_load": total_load,
        "coverage_ratio": coverage,
        "grid_draw": grid_draw
    }

@app.route("/compare", methods=["GET"])
def compare():
    if not nodes_store:
        return jsonify({"error":"No nodes defined. Add nodes via /add_node"}), 400

    greedy_result = greedy_allocate(nodes_store, energy_budget=1000)
    nsga_result = nsga2_allocate(nodes_store, energy_budget=1000)

    greedy_metrics = compute_metrics(greedy_result, assigned_key="assigned")
    nsga_metrics = compute_metrics(nsga_result, assigned_key="assigned_ai")

    EMISSION_FACTOR = 0.7
    greedy_grid_kwh = greedy_metrics["grid_draw"] / 1000.0
    nsga_grid_kwh = nsga_metrics["grid_draw"] / 1000.0
    co2_greedy = greedy_grid_kwh * EMISSION_FACTOR
    co2_nsga = nsga_grid_kwh * EMISSION_FACTOR
    co2_saving_kg = max(0.0, co2_greedy - co2_nsga)

    # Choose better: prefer coverage first, then lower grid draw
    better = "NSGA-II inspired" if (nsga_metrics["coverage_ratio"] > greedy_metrics["coverage_ratio"] - 1e-6 and nsga_metrics["grid_draw"] <= greedy_metrics["grid_draw"] + 1e-6) else "Greedy (baseline)"

    explanation = (
        f"Greedy: assigned {greedy_metrics['total_assigned']:.0f}W of {greedy_metrics['total_load']:.0f}W "
        f"({greedy_metrics['coverage_ratio']*100:.1f}% coverage), grid draw {greedy_metrics['grid_draw']:.0f}W).\n"
        f"NSGA-II: assigned {nsga_metrics['total_assigned']:.0f}W of {nsga_metrics['total_load']:.0f}W "
        f"({nsga_metrics['coverage_ratio']*100:.1f}% coverage), grid draw {nsga_metrics['grid_draw']:.0f}W).\n"
        f"Estimated CO₂ saved by NSGA-II over Greedy ≈ {co2_saving_kg:.2f} kg (1-hour equivalent, EF={EMISSION_FACTOR} kgCO₂/kWh).\n"
    )
    if better.startswith("NSGA-II"):
        explanation += "Recommendation: NSGA-II inspired scheduler performs better by distributing energy proportionally to multi-objective scores and then using leftover budget more fairly; it improves renewable coverage while reducing grid draw."
    else:
        explanation += "Recommendation: Greedy performed better for this particular input; Greedy is simpler and may outperform in skewed single-node-dominant cases."

    # Update Prometheus metrics
    CO2_SAVED_GAUGE.set(co2_saving_kg)
    NSGA_COVERAGE_GAUGE.set(nsga_metrics["coverage_ratio"])
    GREEDY_COVERAGE_GAUGE.set(greedy_metrics["coverage_ratio"])
    NSGA_GRID_DRAW_GAUGE.set(nsga_metrics["grid_draw"])
    GREEDY_GRID_DRAW_GAUGE.set(greedy_metrics["grid_draw"])

    return jsonify({
        "greedy": greedy_result,
        "nsga": nsga_result,
        "metrics": {"greedy": greedy_metrics, "nsga": nsga_metrics, "co2_saving_kg": co2_saving_kg, "better": better},
        "explanation": explanation
    }), 200

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

@app.route("/")
def home():
    return jsonify({"message":"AI Energy Scheduler API - add nodes -> /add_node (POST) -> /compare (GET)"}), 200

if __name__ == "__main__":
    app.run(port=55809, debug=True)



