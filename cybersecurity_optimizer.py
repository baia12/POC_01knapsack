# =====================================================
# CYBERSECURITY SYSTEM UPGRADE OPTIMIZER
# Algorithm: 0/1 Knapsack using Branch and Bound
# Features : CSV input, DP verification
# Graph    : drawn by tree_maker.py (must be in the same folder)
#
# Run:  python cybersecurity_optimizer.py
#       python cybersecurity_optimizer.py upgrades.csv 15000
# CSV format (first line is the header):
#       name,cost,benefit
#       Firewall Upgrade,5000,80
# =====================================================

import csv
import sys
from functools import reduce
from math import gcd

from tree_maker import draw_tree      # graph file

DEFAULT_CSV = "upgrades.csv"
TREE_PICTURE = "state_space_tree.png"


# -----------------------------------------------------
# 1. LOAD SECURITY UPGRADES FROM CSV FILE
# -----------------------------------------------------

def load_upgrades_from_csv(filename):
    """Read upgrades from a CSV file. Returns a list of dictionaries."""

    upgrades = []

    with open(filename, newline="", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("The CSV file is empty.")

        # Accept headers in any letter case, e.g. Name, COST, Benefit
        reader.fieldnames = [h.strip().lower() for h in reader.fieldnames]

        for column in ("name", "cost", "benefit"):
            if column not in reader.fieldnames:
                raise ValueError(
                    f"Missing column '{column}'. "
                    "Header must be: name,cost,benefit"
                )

        for line_no, row in enumerate(reader, start=2):

            try:
                name = row["name"].strip()
                cost = int(row["cost"].replace(",", "")
                           .replace("RM", "").strip())
                benefit = int(row["benefit"].strip())
            except (ValueError, AttributeError):
                print(f"  Warning: line {line_no} skipped (invalid data).")
                continue

            if not name or cost <= 0 or benefit < 0:
                print(f"  Warning: line {line_no} skipped "
                      "(cost must be > 0 and benefit >= 0).")
                continue

            upgrades.append(
                {"name": name, "cost": cost, "benefit": benefit}
            )

    if not upgrades:
        raise ValueError("No valid security upgrades found in the file.")

    return upgrades


# -----------------------------------------------------
# 2. DISPLAY AVAILABLE UPGRADES
# -----------------------------------------------------

def display_upgrades(upgrades):

    print("\n========== AVAILABLE SECURITY UPGRADES ==========")

    print(f"{'No.':<5}{'Upgrade':<25}{'Cost (RM)':<15}{'Benefit'}")

    print("-" * 60)

    for i, item in enumerate(upgrades, start=1):

        print(
            f"{i:<5}{item['name']:<25}"
            f"{item['cost']:<15}{item['benefit']}"
        )


# -----------------------------------------------------
# 3. CALCULATE UPPER BOUND
# -----------------------------------------------------

def calculate_bound(index, current_cost, current_benefit):

    bound = current_benefit
    remaining = budget - current_cost

    # Estimate maximum benefit using fractional knapsack

    for i in range(index, len(items)):

        if items[i]["cost"] <= remaining:

            remaining -= items[i]["cost"]
            bound += items[i]["benefit"]

        else:

            fraction = remaining / items[i]["cost"]

            bound += items[i]["benefit"] * fraction

            break

    return bound


# -----------------------------------------------------
# 4. TREE MAKER - RECORD EVERY NODE OF THE SEARCH
# -----------------------------------------------------

def new_node(parent, level, cost, benefit, bound, choice, status):
    """Save one node of the state space tree and return its id."""

    node = {
        "id": len(tree),
        "parent": parent,
        "level": level,        # number of upgrades decided so far
        "cost": cost,
        "value": benefit,
        "bound": bound,
        "choice": choice,      # root / include / exclude
        "status": status,      # expanded / pruned / infeasible / optimal
        "order": None,         # visiting order (#1, #2, ...)
    }

    tree.append(node)

    return node["id"]


# -----------------------------------------------------
# 5. BRANCH AND BOUND ALGORITHM (depth-first, recursive)
# -----------------------------------------------------

def branch_and_bound(index, current_cost, current_benefit,
                     selected, parent_id, choice):

    global best_benefit
    global best_cost
    global best_items
    global best_node
    global pruned_branches
    global infeasible_branches
    global visited_nodes

    visited_nodes += 1

    # Record this node in the tree

    node_id = new_node(parent_id, index, current_cost, current_benefit,
                       current_benefit, choice, "expanded")
    tree[node_id]["order"] = visited_nodes

    # Update the best solution
    # Equation (2.1): Objective function

    if current_benefit > best_benefit:

        best_benefit = current_benefit
        best_cost = current_cost
        best_items = selected.copy()
        best_node = node_id

    # Stop when all items have been considered

    if index == len(items):
        return

    # Calculate upper bound

    bound = calculate_bound(
        index, current_cost, current_benefit
    )
    tree[node_id]["bound"] = bound

    # PRUNING: Stop if this branch cannot improve the solution

    if bound <= best_benefit:

        pruned_branches += 1
        tree[node_id]["status"] = "pruned"
        return

    current_item = items[index]

    # BRANCH 1: INCLUDE the current security upgrade
    #2. Equation (2.2): Budget constraint

    if current_cost + current_item["cost"] <= budget:
        #Equation (2.3): Binary decision constraint
        selected.append(current_item)

        branch_and_bound(
            index + 1,
            current_cost + current_item["cost"],
            current_benefit + current_item["benefit"],
            selected,
            node_id,
            "include"
        )

        # Backtrack: remove the selected item

        selected.pop()

    else:

        # Over budget: record the rejected branch in the tree

        infeasible_branches += 1
        new_node(node_id, index + 1,
                 current_cost + current_item["cost"],
                 current_benefit + current_item["benefit"],
                 0, "include", "infeasible")

    # BRANCH 2: EXCLUDE the current security upgrade

    branch_and_bound(
        index + 1,
        current_cost,
        current_benefit,
        selected,
        node_id,
        "exclude"
    )


def solve(upgrades, budget_value):
    """Prepare the data, run Branch and Bound, mark the optimal path."""

    global budget, items, tree
    global best_benefit, best_cost, best_items, best_node
    global pruned_branches, infeasible_branches, visited_nodes

    budget = budget_value

    # Sort upgrades by benefit-to-cost ratio (highest first)

    items = sorted(
        upgrades,
        key=lambda x: x["benefit"] / x["cost"],
        reverse=True
    )

    # Initialize algorithm variables

    best_benefit = 0
    best_cost = 0
    best_items = []
    best_node = 0

    pruned_branches = 0
    infeasible_branches = 0
    visited_nodes = 0
    tree = []

    # Execute Branch and Bound

    branch_and_bound(0, 0, 0, [], None, "root")

    # Mark the path from the root to the best solution

    node_id = best_node

    while node_id is not None:
        tree[node_id]["status"] = "optimal"
        node_id = tree[node_id]["parent"]


# -----------------------------------------------------
# 6. DYNAMIC PROGRAMMING CHECK (verification)
# -----------------------------------------------------

def dp_check(upgrades, budget_value):
    """Solve the same problem with DP to confirm the optimal benefit."""

    # Divide by the greatest common divisor of all costs and the budget
    # (e.g. 500) so the DP table stays small.

    step = reduce(gcd, [u["cost"] for u in upgrades], budget_value)

    if step == 0:
        step = 1

    capacity = budget_value // step

    dp = [0] * (capacity + 1)

    for u in upgrades:

        weight = u["cost"] // step

        for w in range(capacity, weight - 1, -1):

            dp[w] = max(dp[w], dp[w - weight] + u["benefit"])

    return dp[capacity]


# -----------------------------------------------------
# 7. DISPLAY OPTIMIZATION RESULTS
# -----------------------------------------------------

def display_results(upgrades):

    print("\n========== OPTIMIZATION RESULTS ==========")

    print("\nRecommended Security Upgrades:")

    if best_items:

        for i, item in enumerate(best_items, start=1):

            print(
                f"{i}. {item['name']:<25}"
                f"RM{item['cost']:,} | "
                f"Benefit: {item['benefit']}"
            )

    else:

        print("No security upgrades selected.")

    print("\n------------------------------------------")

    print(f"Available Budget       : RM{budget:,}")
    print(f"Total Implementation   : RM{best_cost:,}")
    print(f"Remaining Budget       : RM{budget - best_cost:,}")
    print(f"Total Benefit Score    : {best_benefit}")

    print("------------------------------------------")

    print(f"Visited Nodes          : {visited_nodes}")
    print(f"Pruned (bound)         : {pruned_branches}")
    print(f"Pruned (over budget)   : {infeasible_branches}")

    # Verification with dynamic programming

    dp_benefit = dp_check(upgrades, budget)
    status = "MATCH - result is optimal" if dp_benefit == best_benefit \
        else "MISMATCH - please check the program"

    print("------------------------------------------")
    print(f"DP Verification        : {dp_benefit} ({status})")

    print("\nOptimization completed successfully!")


# -----------------------------------------------------
# 8. MAIN PROGRAM
# -----------------------------------------------------

def main():

    print("=" * 55)
    print(" CYBERSECURITY SYSTEM UPGRADE OPTIMIZER")
    print("       0/1 KNAPSACK - BRANCH AND BOUND")
    print("=" * 55)

    # Get the CSV file (command line argument or typed in)

    filename = sys.argv[1] if len(sys.argv) > 1 else None
    budget_value = None

    if len(sys.argv) > 2:
        try:
            budget_value = int(sys.argv[2])
        except ValueError:
            print("Invalid budget argument. Please enter it below.")
    while True:

        if filename is None:
            filename = input(
                f"\nEnter CSV file name [{DEFAULT_CSV}]: "
            ).strip() or DEFAULT_CSV

        try:
            upgrades = load_upgrades_from_csv(filename)
            print(f"Loaded {len(upgrades)} upgrades from '{filename}'.")
            break

        except FileNotFoundError:
            print(f"File '{filename}' not found.")

        except ValueError as error:
            print(f"Error: {error}")

        filename = None          # ask again

    # Display available security upgrades

    display_upgrades(upgrades)

    # Get organization budget

    while True:

        try:
            if budget_value is None:
                
                budget_value = int(
                    input("\nEnter available budget (RM): ")
                )

            if budget_value < 0:
                print("Budget cannot be negative.")
                budget_value = None
                continue

            break

        except ValueError:

            print("Invalid input! Please enter a whole number.")

    # Run Branch and Bound

    solve(upgrades, budget_value)

    # Show results, verification and tree picture

    display_results(upgrades)

    draw_tree(tree, items, budget, best_benefit, TREE_PICTURE)


# Run program

if __name__ == "__main__":
    main()