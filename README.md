# GUESS: Inside the Algorithm

An interactive algorithm visualizer comparing **Backtracking** and **Branch and Bound** on [Simon Tatham's Guess puzzle](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/guess.html) (Mastermind), built directly on top of the original Python implementations from [`INSVanshu/Guess_Case-Study`](https://github.com/INSVanshu/Guess_Case-Study).

## Overview

The Guess puzzle hides a sequence of coloured pegs (`4` positions across `6` colours by default, with duplicate colours allowed). After each guess, the player receives:

- **Black peg**: Right colour in the right position.
- **White peg**: Right colour in the wrong position (computed from unmatched remainders to handle duplicates accurately).
- **No peg**: No match.

Every search tree node, pruning event, bound calculation, candidate suggestion, and timing measurement rendered by the web app comes directly from the preserved Python scripts (`backtracking.py` and `branch_bound.py`).

## Repository Analysis & Preserved Logic

- **`backtracking.py`**: Depth-first recursive search calling `is_prefix_consistent()`, which checks:
  - **Bound 1**: `prefix_matches <= old_black`
  - **Bound 2**: `max_shared <= old_black + old_white`
- **`branch_bound.py`**: Depth-first search calling `is_promising()`, which adds:
  - **Bound 3**: `prefix_black + (PEGS - length) >= old_black`
- **Fairness fix**: In the original standalone `play_game()`, `backtracking.py` shuffled colour order per turn while `branch_bound.py` used fixed order. Comparison mode passes the **exact same** secret combination, initial guess, configuration, and colour order to both algorithms so node and timing differences reflect only the pruning logic.
- **Non-intrusive tracing**: Optional `recorder`, `pegs`, and `allow_duplicates` parameters were added so standalone CLI execution (`python3 backtracking.py` / `python3 branch_bound.py`) remains unchanged.
- **Academic note**: Both implementations return the *first* consistent combination found rather than running minimax optimization (e.g., Knuth's algorithm). Also, a symmetric lower bound on total shared colours (`shared + remaining >= old_black + old_white`) is intentionally not injected silently so the original three-bound definition is preserved.

## Time & Space Complexity

Let `c` be the number of colours, `p` the number of positions, and `h` the number of prior guesses in history.

| Property | Backtracking | Branch and Bound |
|---|---|---|
| Leaf Search Space | `c^p` (duplicates) or `P(c, p)` | `c^p` (duplicates) or `P(c, p)` |
| Max Tree Depth | `d = p` | `d = p` |
| Worst-Case Time (per guess) | `O(h · p · c^p)` | `O(h · p · c^p)` |
| Call Stack Space | `O(p)` | `O(p)` |
| Early Pruning Rules | Bounds 1 & 2 | Bounds 1, 2 & 3 |

## Architecture

```text
React + Vite + TypeScript + Tailwind CSS + Framer Motion + Recharts
                            │
                    REST JSON (/api/*)
                            │
         Express server (`server.ts`, port 3000)
               (or optional FastAPI `backend/main.py`)
                            │
              `backend/trace_runner.py` (stdlib)
                ├── `backtracking.py`
                └── `branch_bound.py`
```

## Features

- **Overview**: Interactive peg board preview, live Python benchmark, complexity snapshot, and repository analysis notes.
- **Understand the Puzzle**: Python-backed interactive feedback calculator (including duplicate-colour step breakdown), global puzzle configuration (`3–8` colours, `2–5` positions, duplicates toggle), and dynamic complexity formulas.
- **Backtracking Visualizer**: Live SVG recursion tree with depth lines, clickable nodes, playback controls (`Start`, `Pause`, `Resume`, `Prev`, `Next`, `Restart`, speed slider, scrubber), `Beginner` / `Technical` explanations, synced pseudocode, and exact prefix evaluation.
- **Branch and Bound Visualizer**: Identical layout for direct comparison, highlighting Bound 1, Bound 2, and Bound 3 numerical evaluations, animated branch elimination, and subtree leaves skipped.
- **Side-by-Side Comparison**: Controlled head-to-head run on identical secret, initial guess, and colour order with exact tabular metrics, Recharts charts, and attempt-by-attempt search tree previews.
- **Interactive Puzzle Mode**: Play against a hidden Python-generated secret, inspect live remaining valid candidate counts, and request next-guess suggestions with full trace inspection.

## Running Locally

### Prerequisites
- Node.js 20+
- Python 3.10+

### 1. Run integrated app (Express + Python + Vite)

```bash
npm install
npm run dev
```

Open `http://localhost:3000`.

### 2. Run optional standalone FastAPI backend

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 3. Run standalone Python scripts

```bash
python3 backtracking.py
python3 branch_bound.py
```

### 4. Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Performance Comparison Methodology

- Each comparison measures **pure un-traced execution time** inside Python using `time.perf_counter_ns()` so UI event serialization never distorts runtime numbers.
- Candidate-search nodes (recursive calls) are reported separately from puzzle guesses (turns submitted to the secret oracle).
- Visual trace playback is capped cleanly at 1,000 events for large search spaces while counters always reflect the complete Python run.

## License

MIT License © 2026 Immadi Vanshika — see [LICENSE](./LICENSE).
