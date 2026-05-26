# ♛ N-Queens Intelligent Agent

A Goal-Based Agent that solves the N-Queens problem using **Depth-First Search with Backtracking**, visualised in real time through an animated Tkinter GUI. Built as a college-level AI mini-project.

---

## Problem Statement

Place **N** non-attacking queens on an **N×N** chessboard such that no two queens share the same row, column, or diagonal.

---

## PEAS Specification

| Component | Description |
|-----------|-------------|
| **Performance Measure** | Place N non-attacking queens on an N×N board (optionally enumerate all solutions) |
| **Environment** | N×N chessboard — discrete, deterministic, fully observable, static, single-agent |
| **Actuators** | `place_queen(row, col)`, `remove_queen()` (backtrack) |
| **Sensors** | Current partial board state |

---

## Search Formulation

| Property | Definition |
|----------|------------|
| **State Representation** | List `state` where `state[r]` = column of queen on row `r` |
| **Initial State** | `[]` (empty board) |
| **Goal Test** | `len(state) == N` |
| **Successor Function** | For `row = len(state)`, try each column `0..N-1` passing safety constraints |
| **Constraint Check** | No two queens share a column or diagonal |
| **Search Strategy** | Depth-First Search with chronological backtracking |

---

## Project Structure

```
IAI_aat/
├── n_queens_agent.py      # Single-file application (solver + GUI)
├── requirements.txt       # Dependencies (standard library only)
└── README.md
```

### Architecture (inside `n_queens_agent.py`)

```
┌─────────────────────────────────────────────────────┐
│                  n_queens_agent.py                   │
│                                                     │
│  ┌──────────────────────┐  ┌──────────────────────┐ │
│  │    NQueensAgent       │  │    NQueensGUI        │ │
│  │    (Solver Logic)     │  │    (Visualisation)   │ │
│  │                       │  │                      │ │
│  │  • is_safe(row, col)  │  │  • Controls panel    │ │
│  │  • is_goal()          │──│  • Canvas board      │ │
│  │  • solve(find_all)    │  │  • Telemetry panel   │ │
│  │  • _dfs(row)          │  │  • Event pump        │ │
│  │  • _emit(event)       │  │  • Worker thread     │ │
│  └──────────────────────┘  └──────────────────────┘ │
│                                                     │
│  Communication: Agent → Queue → GUI main loop       │
└─────────────────────────────────────────────────────┘
```

- **`NQueensAgent`** — Pure solver, no GUI dependency. Runs DFS with backtracking and emits events (`try`, `place`, `conflict`, `remove`, `solution`) via a callback.
- **`NQueensGUI`** — Tkinter interface. Spawns the agent on a worker thread, drains events from a `queue.Queue` every 15ms, and animates the board.
- **`main()`** — Entry point. Creates the Tk root and starts the GUI.

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| **Language** | Python 3.8+ |
| **GUI Framework** | Tkinter (ships with Python) |
| **Concurrency** | `threading` + `queue.Queue` |
| **Timing** | `time` module |
| **External Dependencies** | **None** — standard library only |

---

## How to Run Locally

### Prerequisites

- Python 3.8 or newer
- Tkinter (included with Python on Windows and macOS)

**Linux users** — install Tkinter if not already present:
```bash
# Debian / Ubuntu
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch
sudo pacman -S tk
```

**macOS (Homebrew Python)** — if you get `No module named '_tkinter'`:
```bash
brew install python-tk@3.14    # match your Python version
```

### Steps

```bash
# 1. Clone or download the project
cd IAI_aat

# 2. (Optional) Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt   # nothing to install, confirms setup

# 4. Run
python n_queens_agent.py
```

---

## Features

- **Board size N = 4 to 12** with input validation
- **Animated mode** — watch the agent place and remove queens step by step with adjustable speed (1–500 ms per step)
- **Instant solve** — skip animation, jump straight to the solution
- **Find all solutions** — enumerate every valid configuration for a given N
- **Real-time telemetry** — states explored, backtracks, recursion depth, elapsed time, solutions found, search-tree progress bar
- **Modern dark UI** — deep navy theme with purple accents, parchment-toned board, Unicode queen glyph (♛), colour-coded highlights
- **Cross-platform** — works on Windows, macOS, and Linux

### Colour Legend

| Colour | Meaning |
|--------|---------|
| 🟡 Yellow | Currently exploring |
| 🟢 Green | Safe placement |
| 🔴 Red/Pink | Conflict / backtrack |
| 🟠 Gold | Final solution |

---

## Screenshots

> Run the app and press **Start** to see the animated DFS in action.

---

## License

Academic project — free to use for educational purposes.
