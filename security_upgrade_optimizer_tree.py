"""
Idea E - Cybersecurity System Upgrade Optimizer
0/1 Knapsack with Branch and Bound (best-first) + state space tree picture.

Item     = security upgrade
Weight   = implementation cost (RM)
Value    = estimated security benefit score
Capacity = available budget (RM)

Run:  python security_upgrade_optimizer_tree.py
Output: state_space_tree.png  (picture of all nodes)
Needs:  pip install matplotlib
"""
import heapq
import itertools
from dataclasses import dataclass

import matplotlib
matplotlib.use("Agg")           # draw to file, no window needed
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


@dataclass
class Upgrade:
    name: str
    cost: int       # RM
    benefit: int    # estimated security benefit score

    @property
    def ratio(self):
        return self.benefit / self.cost


# ---------------------------------------------------------------- bound
def upper_bound(level, cost, value, items, budget):
    """Fractional-knapsack relaxation: optimistic bound for a node."""
    if cost > budget:
        return 0
    bound, total = value, cost
    i = level
    while i < len(items) and total + items[i].cost <= budget:
        total += items[i].cost
        bound += items[i].benefit
        i += 1
    if i < len(items):
        bound += (budget - total) * items[i].ratio
    return bound


# ------------------------------------------------- branch and bound
def branch_and_bound(items, budget):
    """Returns best_value, selected_items, sorted_items, tree_nodes."""
    items = sorted(items, key=lambda u: u.ratio, reverse=True)
    n = len(items)
    tie = itertools.count()

    # every node of the state space tree is stored here (for drawing)
    tree = []

    def new_node(parent, level, cost, value, bound, choice, status):
        node = dict(id=len(tree), parent=parent, level=level, cost=cost,
                    value=value, bound=bound, choice=choice, status=status,
                    order=None)
        tree.append(node)
        return node["id"]

    best_value, best_node = 0, 0
    root_b = upper_bound(0, 0, 0, items, budget)
    root = new_node(None, 0, 0, 0, root_b, "root", "expanded")

    # heap entry: (-bound, tie, node_id)
    heap = [(-root_b, next(tie), root)]
    step = 0

    while heap:
        neg_b, _, nid = heapq.heappop(heap)
        node = tree[nid]
        if -neg_b <= best_value:                 # prune by bound
            node["status"] = "pruned"
            continue
        step += 1
        node["order"] = step                     # order of expansion
        if node["level"] == n:
            continue

        lvl, cost, value = node["level"], node["cost"], node["value"]
        item = items[lvl]

        # ---- Branch 1: include
        if cost + item.cost > budget:
            new_node(nid, lvl + 1, cost + item.cost, value + item.benefit,
                     0, "include", "infeasible")
        else:
            c, v = cost + item.cost, value + item.benefit
            b = upper_bound(lvl + 1, c, v, items, budget)
            if v > best_value:
                best_value = v
            cid = new_node(nid, lvl + 1, c, v, b, "include", "expanded")
            if v == best_value:
                best_node = cid
            if b > best_value:
                heapq.heappush(heap, (-b, next(tie), cid))
            else:
                tree[cid]["status"] = "pruned"

        # ---- Branch 2: exclude
        b = upper_bound(lvl + 1, cost, value, items, budget)
        cid = new_node(nid, lvl + 1, cost, value, b, "exclude", "expanded")
        if b > best_value:
            heapq.heappush(heap, (-b, next(tie), cid))
        else:
            tree[cid]["status"] = "pruned"

    # mark the path root -> optimal node
    path = []
    cur = best_node
    while cur is not None:
        tree[cur]["status"] = "optimal"
        path.append(cur)
        cur = tree[cur]["parent"]

    selected = [items[tree[i]["level"] - 1] for i in path
                if tree[i]["choice"] == "include"][::-1]
    return best_value, selected, items, tree


# --------------------------------------------------------- drawing
COLORS = {
    "expanded":   "#cfe2ff",   # explored
    "pruned":     "#ffe5b4",   # pruned: bound <= best
    "infeasible": "#f8c9c9",   # pruned: cost > budget
    "optimal":    "#b7e4c7",   # on the optimal path
}


def draw_tree(tree, items, budget, best_value, filename="state_space_tree.png"):
    children = {}
    for nd in tree:
        children.setdefault(nd["parent"], []).append(nd["id"])

    # x position: leaves get consecutive slots, parents sit above children
    pos_x = {}
    slot = itertools.count()

    def layout(nid):
        kids = children.get(nid, [])
        if not kids:
            pos_x[nid] = next(slot)
        else:
            for k in kids:
                layout(k)
            pos_x[nid] = sum(pos_x[k] for k in kids) / len(kids)

    layout(0)

    max_level = max(nd["level"] for nd in tree)
    width = max(14, (max(pos_x.values()) + 2) * 1.9)
    height = max(6, (max_level + 1) * 2.0)
    fig, ax = plt.subplots(figsize=(width, height))

    X_SCALE, Y_SCALE = 1.0, 1.0
    # edges first (so boxes cover line ends)
    for nd in tree:
        if nd["parent"] is None:
            continue
        x1, y1 = pos_x[nd["parent"]], -tree[nd["parent"]]["level"] * Y_SCALE
        x2, y2 = pos_x[nd["id"]], -nd["level"] * Y_SCALE
        on_path = nd["status"] == "optimal"
        ax.plot([x1, x2], [y1, y2],
                color="#2d6a4f" if on_path else "#888888",
                lw=2.6 if on_path else 1.0,
                ls="-" if nd["choice"] == "include" else "--", zorder=1)
        ax.text((x1 + x2) / 2, (y1 + y2) / 2,
                "take" if nd["choice"] == "include" else "skip",
                fontsize=7, color="#444444", ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.5), zorder=2)

    # nodes
    for nd in tree:
        x, y = pos_x[nd["id"]], -nd["level"] * Y_SCALE
        if nd["status"] == "infeasible":
            txt = f"cost={nd['cost']:,}\n> budget"
        else:
            txt = (f"v={nd['value']}  c={nd['cost']:,}\n"
                   f"bound={nd['bound']:.1f}")
        if nd["order"]:
            txt = f"#{nd['order']}\n" + txt
        ax.text(x, y, txt, ha="center", va="center", fontsize=7, zorder=3,
                bbox=dict(boxstyle="round,pad=0.3", fc=COLORS[nd["status"]],
                          ec="#2d6a4f" if nd["status"] == "optimal" else "#555555",
                          lw=1.8 if nd["status"] == "optimal" else 0.8))

    # level labels (which upgrade is decided at that level)
    x_left = -1.2
    ax.text(x_left, 0, "Start", ha="right", va="center", fontsize=8,
            fontweight="bold")
    for i, it in enumerate(items, start=1):
        ax.text(x_left, -i * Y_SCALE, f"L{i}: {it.name}\n(RM {it.cost:,}, {it.benefit})",
                ha="right", va="center", fontsize=7, fontweight="bold")

    ax.legend(handles=[
        Patch(fc=COLORS["optimal"], ec="#2d6a4f", label="Optimal path"),
        Patch(fc=COLORS["expanded"], ec="#555555", label="Explored (expanded)"),
        Patch(fc=COLORS["pruned"], ec="#555555", label="Pruned (bound <= best)"),
        Patch(fc=COLORS["infeasible"], ec="#555555", label="Pruned (over budget)"),
    ], loc="upper right", fontsize=8)

    ax.set_title(f"State Space Tree - Branch and Bound 0/1 Knapsack\n"
                 f"Budget RM {budget:,} | Best benefit = {best_value} | "
                 f"{len(tree)} nodes generated   "
                 f"(v = value, c = cost, bound = upper bound, #n = expansion order)",
                 fontsize=10)
    ax.set_xlim(x_left - 5, max(pos_x.values()) + 1)
    ax.set_ylim(-max_level * Y_SCALE - 0.8, 0.8)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(filename, dpi=170)
    plt.close(fig)
    print(f"Tree picture saved to {filename}")


# ------------------------------------------------------- verification
def dp_check(items, budget):
    dp = [0] * (budget + 1)
    for u in items:
        for w in range(budget, u.cost - 1, -1):
            dp[w] = max(dp[w], dp[w - u.cost] + u.benefit)
    return dp[budget]


def main():
    # Use a small list (6-8 items) for a readable picture.
    upgrades = [
        Upgrade("Multi-Factor Authentication", 3000, 90),
        Upgrade("Next-Gen Firewall",           8000, 85),
        Upgrade("Endpoint Antivirus/EDR",      5000, 80),
        Upgrade("Automated Cloud Backup",      4000, 75),
        Upgrade("Staff Security Training",     2500, 60),
        Upgrade("Email Spam/Phishing Filter",  2000, 55),
        Upgrade("Password Manager",            1500, 40),
    ]
    budget = 12000
    print("Available upgrades:")
    print(f"{'Upgrade':32}{'Cost (RM)':>10}{'Benefit':>9}{'Ratio':>8}")
    for u in upgrades:
        print(f"{u.name:32}{u.cost:>10}{u.benefit:>9}{u.ratio * 1000:>8.1f}")
    print("(Ratio shown as benefit per RM 1,000)\n")
    print(f"Budget: RM {budget:,}\n")


    best, chosen, sorted_items, tree = branch_and_bound(upgrades, budget)

    print("=== Optimal selection ===")
    for u in chosen:
        print(f"  - {u.name}: RM {u.cost:,} (benefit {u.benefit})")
    total = sum(u.cost for u in chosen)
    print(f"Total cost    : RM {total:,} (remaining RM {budget - total:,})")
    print(f"Total benefit : {best}")
    print(f"Nodes generated: {len(tree)}")
    print(f"DP check: {dp_check(upgrades, budget)} "
          f"({'MATCH' if dp_check(upgrades, budget) == best else 'MISMATCH'})")

    draw_tree(tree, sorted_items, budget, best)


if __name__ == "__main__":
    main()