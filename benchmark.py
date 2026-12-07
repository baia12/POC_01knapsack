"""
Benchmark Cybersecurity System Upgrade Optimizer.

Reads Ammar's prepared CSV datasets and measures ONLY solver.solve().
Dynamic Programming verification and state-space graph generation are excluded.

Expected folder structure:
    benchmark.py
    cybersecurity_optimizer.py
    tree_maker.py
    benchmark_datasets/
        upgrades_5.csv
        upgrades_10.csv
        upgrades_15.csv
        upgrades_20.csv
        upgrades_25.csv

Each dataset must use the columns:
    name,cost,benefit

Run:
    python benchmark.py
    python benchmark.py --trials 10
    python benchmark.py --budget-ratio 0.6
    python benchmark.py --output my_results.csv
"""

import argparse
import csv
import statistics
import time
import tracemalloc
from pathlib import Path

import cybersecurity_optimizer as solver


DATASET_SIZES = [5, 10, 15, 20, 25]
DATASET_FOLDER = Path(__file__).resolve().parent / "benchmark_datasets"


def load_dataset(size):
    """Load one of Ammar's CSV datasets using the optimizer's CSV loader."""
    filename = DATASET_FOLDER / f"upgrades_{size}.csv"

    if not filename.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {filename}\n"
            "Please check the benchmark_datasets folder and CSV filename."
        )

    upgrades = solver.load_upgrades_from_csv(str(filename))

    if len(upgrades) != size:
        raise ValueError(
            f"{filename.name} should contain exactly {size} valid upgrades, "
            f"but {len(upgrades)} valid rows were loaded."
        )

    return upgrades


def run_one_benchmark(upgrades, budget):
    """Measure the solve() call only, excluding DP and graph generation."""
    tracemalloc.start()

    try:
        start_time = time.perf_counter()
        solver.solve(upgrades, budget)
        execution_time = time.perf_counter() - start_time

        _current_memory, peak_memory = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    # Copy solver results before the next run resets its global variables.
    return {
        "execution_time_ms": execution_time * 1000,
        "peak_memory_kb": peak_memory / 1024,
        "visited_nodes": solver.visited_nodes,
        "bound_pruned": solver.pruned_branches,
        "over_budget_branches": solver.infeasible_branches,
        "optimal_benefit": solver.best_benefit,
        "total_cost": solver.best_cost,
    }


def benchmark_all(trials, budget_ratio):
    """Run all five prepared datasets and calculate average measurements."""
    results = []

    for size in DATASET_SIZES:
        upgrades = load_dataset(size)

        # The CSV format has no budget column. Use the same percentage
        # of the dataset's total cost for each dataset size by default.
        total_cost_of_all_upgrades = sum(item["cost"] for item in upgrades)
        budget = int(total_cost_of_all_upgrades * budget_ratio)

        trial_results = []

        print(f"\nTesting {size} upgrades")
        print(f"Dataset      : upgrades_{size}.csv")
        print(f"Budget       : RM{budget:,}")
        print(f"Trials       : {trials}")

        for trial in range(1, trials + 1):
            result = run_one_benchmark(upgrades, budget)
            trial_results.append(result)

            print(
                f"  Trial {trial}/{trials}: "
                f"{result['execution_time_ms']:.3f} ms, "
                f"{result['peak_memory_kb']:.2f} KB"
            )

        results.append({
            "dataset_file": f"upgrades_{size}.csv",
            "dataset_size": size,
            "trials": trials,
            "budget_rm": budget,
            "average_execution_time_ms": statistics.mean(
                r["execution_time_ms"] for r in trial_results
            ),
            "average_peak_memory_kb": statistics.mean(
                r["peak_memory_kb"] for r in trial_results
            ),
            "average_visited_nodes": statistics.mean(
                r["visited_nodes"] for r in trial_results
            ),
            "average_bound_pruned": statistics.mean(
                r["bound_pruned"] for r in trial_results
            ),
            "average_over_budget_branches": statistics.mean(
                r["over_budget_branches"] for r in trial_results
            ),
            "optimal_benefit": trial_results[-1]["optimal_benefit"],
            "total_cost": trial_results[-1]["total_cost"],
        })

    return results


def save_results(results, filename):
    """Export the benchmark summary to a CSV file."""
    if not results:
        raise ValueError("There are no benchmark results to save.")

    output_path = Path(filename).resolve()

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark Branch and Bound using Ammar's CSV datasets."
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=5,
        help="Number of runs for each dataset (default: 5).",
    )
    parser.add_argument(
        "--budget-ratio",
        type=float,
        default=0.5,
        help=(
            "Budget as a fraction of the sum of all upgrade costs "
            "(default: 0.5, or 50%%)."
        ),
    )
    parser.add_argument(
        "--output",
        default="benchmark_results.csv",
        help="Output CSV filename (default: benchmark_results.csv).",
    )

    args = parser.parse_args()

    if args.trials < 1:
        parser.error("--trials must be at least 1.")
    if not 0 < args.budget_ratio <= 1:
        parser.error("--budget-ratio must be greater than 0 and at most 1.")

    print("=" * 68)
    print(" CYBERSECURITY OPTIMIZER - BRANCH AND BOUND BENCHMARK")
    print("=" * 68)
    print(f"Dataset folder : {DATASET_FOLDER}")
    print(f"Dataset sizes  : {DATASET_SIZES}")
    print(f"Trials/size    : {args.trials}")
    print(f"Budget ratio   : {args.budget_ratio:.0%}")
    print("Measured part  : solver.solve() only")
    print("Excluded       : DP verification and graph generation")

    try:
        results = benchmark_all(args.trials, args.budget_ratio)
        output_path = save_results(results, args.output)
    except (FileNotFoundError, ValueError, OSError) as error:
        parser.exit(1, f"\nBenchmark stopped: {error}\n")

    print("\n========== BENCHMARK SUMMARY ==========")
    for row in results:
        print(
            f"{row['dataset_size']:>2} upgrades | "
            f"{row['average_execution_time_ms']:.3f} ms | "
            f"{row['average_peak_memory_kb']:.2f} KB | "
            f"{row['average_visited_nodes']:.1f} visited nodes"
        )

    print(f"\nResults exported to: {output_path}")


if __name__ == "__main__":
    main()
