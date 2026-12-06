# =====================================================
# TREE MAKER - STATE SPACE TREE PICTURE
# Draws the Branch and Bound search tree as a PNG image.
#
# This file is used by cybersecurity_optimizer.py:
#     from tree_maker import draw_tree
#
# Each node in `tree` is a dictionary with the keys:
#     id, parent, level, cost, value, bound, choice, status, order
#   choice : "root" / "include" / "exclude"
#   status : "expanded" / "pruned" / "infeasible" / "optimal"
#
# Needs:  pip install matplotlib
# =====================================================

MAX_TREE_NODES = 150        # larger trees are too big to draw readably


# -----------------------------------------------------
# DRAW THE STATE SPACE TREE PICTURE
# -----------------------------------------------------

def draw_tree(tree, items, budget, best_benefit,
              filename="state_space_tree.png"):

    try:
        import matplotlib
        matplotlib.use("Agg")           # save to file, no window
        import matplotlib.pyplot as plt
        from matplotlib.patches import Patch
    except ImportError:
        print("\n(Tree picture skipped: run 'pip install matplotlib')")
        return

    if len(tree) > MAX_TREE_NODES:
        print(f"\n(Tree picture skipped: {len(tree)} nodes is too many "
              f"to draw. Limit is {MAX_TREE_NODES}.)")
        return

    colors = {
        "expanded":   "#cfe2ff",   # explored
        "pruned":     "#ffe5b4",   # bound <= best benefit
        "infeasible": "#f8c9c9",   # over budget
        "optimal":    "#b7e4c7",   # on the optimal path
    }

    # Group children under their parent

    children = {}
    for node in tree:
        children.setdefault(node["parent"], []).append(node["id"])

    # x position: leaves in separate columns, parents centred above children

    pos_x = {}
    next_slot = [0]

    def layout(node_id):
        kids = children.get(node_id, [])
        if not kids:
            pos_x[node_id] = next_slot[0]
            next_slot[0] += 1
        else:
            for k in kids:
                layout(k)
            pos_x[node_id] = sum(pos_x[k] for k in kids) / len(kids)

    layout(0)

    max_level = max(n["level"] for n in tree)
    width = max(14, (max(pos_x.values()) + 2) * 1.9)
    height = max(6, (max_level + 1) * 2.0)

    fig, ax = plt.subplots(figsize=(width, height))

    # Edges (solid = include, dashed = exclude)

    for node in tree:

        if node["parent"] is None:
            continue

        x1, y1 = pos_x[node["parent"]], -tree[node["parent"]]["level"]
        x2, y2 = pos_x[node["id"]], -node["level"]
        on_path = node["status"] == "optimal"

        ax.plot([x1, x2], [y1, y2],
                color="#2d6a4f" if on_path else "#888888",
                lw=2.6 if on_path else 1.0,
                ls="-" if node["choice"] == "include" else "--",
                zorder=1)

        ax.text((x1 + x2) / 2, (y1 + y2) / 2,
                "take" if node["choice"] == "include" else "skip",
                fontsize=7, color="#444444", ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.5), zorder=2)

    # Nodes

    for node in tree:

        x, y = pos_x[node["id"]], -node["level"]

        if node["status"] == "infeasible":
            text = f"cost={node['cost']:,}\n> budget"
        else:
            text = (f"v={node['value']}  c={node['cost']:,}\n"
                    f"bound={node['bound']:.1f}")

        if node["order"]:
            text = f"#{node['order']}\n" + text

        optimal = node["status"] == "optimal"

        ax.text(x, y, text, ha="center", va="center",
                fontsize=7, zorder=3,
                bbox=dict(boxstyle="round,pad=0.3",
                          fc=colors[node["status"]],
                          ec="#2d6a4f" if optimal else "#555555",
                          lw=1.8 if optimal else 0.8))

    # Level labels: which upgrade is decided at each level

    x_left = -1.2
    ax.text(x_left, 0, "Start", ha="right", va="center",
            fontsize=8, fontweight="bold")

    for i, item in enumerate(items, start=1):
        ax.text(x_left, -i,
                f"L{i}: {item['name']}\n"
                f"(RM {item['cost']:,}, {item['benefit']})",
                ha="right", va="center", fontsize=7, fontweight="bold")

    ax.legend(handles=[
        Patch(fc=colors["optimal"], ec="#2d6a4f", label="Optimal path"),
        Patch(fc=colors["expanded"], ec="#555555", label="Explored"),
        Patch(fc=colors["pruned"], ec="#555555",
              label="Pruned (bound <= best)"),
        Patch(fc=colors["infeasible"], ec="#555555",
              label="Pruned (over budget)"),
    ], loc="upper right", fontsize=8)

    ax.set_title(
        f"State Space Tree - Branch and Bound 0/1 Knapsack\n"
        f"Budget RM {budget:,} | Best benefit = {best_benefit} | "
        f"{len(tree)} nodes   "
        f"(v = benefit, c = cost, #n = visiting order)",
        fontsize=10)

    ax.set_xlim(x_left - 5, max(pos_x.values()) + 1)
    ax.set_ylim(-max_level - 0.8, 0.8)
    ax.axis("off")

    fig.savefig(filename, dpi=170, bbox_inches="tight")
    plt.close(fig)

    print(f"\nState space tree picture saved to: {filename}")
