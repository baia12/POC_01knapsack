## How to Run the Program

Make sure the following files are in the same folder:

- `cybersecurity_optimizer.py`
- `tree_maker.py`
- `upgrades.csv`

### Option 1: Run with user input

Open the terminal in your project folder and run:

```bash
python cybersecurity_optimizer.py
```

The program will ask for the CSV filename and available budget.

Example:

```text
Enter CSV file name [upgrades.csv]: upgrades.csv
Enter available budget (RM): 15000
```

### Option 2: Run with command-line arguments

You can also provide the CSV filename and budget directly:

```bash
python cybersecurity_optimizer.py upgrades.csv 15000
```

## Expected Output Files

After successfully running the program, the optimization results will be displayed in the terminal.

The program will also generate the following image:

```text
state_space_tree.png
```

This image visualizes the Branch and Bound State Space Tree, showing the explored nodes, pruned branches, over-budget branches, and optimal path.

**Note:** The `state_space_tree.png` file is generated automatically when the program runs. Matplotlib must be installed for the image to be generated.

install the matplotlib

```
pip install matplotlib
```
