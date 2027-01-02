"""Pure-stdlib Python execution bridge for the Guess Case Study algorithms.

Invokes the exact repository implementations in `backtracking.py` and
`branch_bound.py`, collecting structured trace events, exact node counts,
bound evaluations, and high-resolution execution timings (`perf_counter_ns`).
"""

import json
import math
import os
import random
import sys
import time

# Ensure repo root is on sys.path so standalone scripts import cleanly.
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backtracking import backtracking, calculate_feedback  # noqa: E402
from branch_bound import branch_and_bound  # noqa: E402

ALL_COLORS = ["R", "G", "B", "Y", "O", "P", "C", "K"]


def total_search_space(num_colors, pegs, allow_duplicates):
    if allow_duplicates:
        return num_colors ** pegs
    if pegs > num_colors:
        return 0
    return math.perm(num_colors, pegs)


def validate_config(num_colors, pegs, allow_duplicates):
    if not isinstance(num_colors, int) or num_colors < 3 or num_colors > len(ALL_COLORS):
        raise ValueError(f"Number of colors must be between 3 and {len(ALL_COLORS)}.")
    if not isinstance(pegs, int) or pegs < 2 or pegs > 5:
        raise ValueError("Number of positions must be between 2 and 5.")
    if not allow_duplicates and pegs > num_colors:
        raise ValueError(
            "Cannot disallow duplicates when positions exceed available colors."
        )
    return ALL_COLORS[:num_colors]


def validate_combination(combo, allowed_colors, pegs, allow_duplicates, label="combination"):
    if not isinstance(combo, list) or len(combo) != pegs:
        raise ValueError(f"{label} must contain exactly {pegs} pegs.")
    for c in combo:
        if c not in allowed_colors:
            raise ValueError(f"Invalid color '{c}' in {label}. Allowed: {allowed_colors}.")
    if not allow_duplicates and len(set(combo)) != len(combo):
        raise ValueError(f"{label} cannot contain duplicate colors when duplicates are disabled.")
    return list(combo)


class TraceRecorder:
    """Records exact search events from backtracking.py / branch_bound.py."""

    def __init__(self, algorithm, max_events=1200, record_events=True):
        self.algorithm = algorithm
        self.max_events = max_events
        self.record_events = record_events
        self.events = []
        self.total_events = 0
        self.truncated = False
        self.stats = {
            "nodesExplored": 0,
            "nodesPruned": 0,
            "bound1Prunes": 0,
            "bound2Prunes": 0,
            "bound3Prunes": 0,
            "leafRejects": 0,
            "backtracks": 0,
            "maxDepth": 0,
            "leavesSkipped": 0,
        }

    def _snapshot_stats(self):
        return dict(self.stats)

    def _emit(self, event):
        self.total_events += 1
        if not self.record_events:
            return
        if len(self.events) < self.max_events:
            event["step"] = self.total_events
            event["stats"] = self._snapshot_stats()
            self.events.append(event)
        else:
            self.truncated = True

    def on_visit(self, node_id, parent_id, candidate, depth, position, color, line):
        self.stats["nodesExplored"] += 1
        if depth > self.stats["maxDepth"]:
            self.stats["maxDepth"] = depth
        self._emit({
            "type": "enter",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": None,
            "failedBound": None,
            "boundEvaluations": [],
            "leafChecks": [],
            "skippedLeaves": 0,
            "line": line,
        })

    def on_check(
        self,
        node_id,
        parent_id,
        candidate,
        depth,
        position,
        color,
        valid,
        bound_evaluations,
        failed_bound,
        line,
    ):
        self._emit({
            "type": "check_bounds",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": valid,
            "failedBound": failed_bound,
            "boundEvaluations": bound_evaluations,
            "leafChecks": [],
            "skippedLeaves": 0,
            "line": line,
        })

    def on_prune(
        self,
        node_id,
        parent_id,
        candidate,
        depth,
        position,
        color,
        bound_evaluations,
        failed_bound,
        skipped_leaves,
        line,
    ):
        self.stats["nodesPruned"] += 1
        self.stats["leavesSkipped"] += skipped_leaves
        if failed_bound == "bound1":
            self.stats["bound1Prunes"] += 1
        elif failed_bound == "bound2":
            self.stats["bound2Prunes"] += 1
        elif failed_bound == "bound3":
            self.stats["bound3Prunes"] += 1

        self._emit({
            "type": "prune",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": False,
            "failedBound": failed_bound,
            "boundEvaluations": bound_evaluations,
            "leafChecks": [],
            "skippedLeaves": skipped_leaves,
            "line": line,
        })

    def on_leaf_reject(
        self,
        node_id,
        parent_id,
        candidate,
        depth,
        position,
        color,
        leaf_checks,
        line,
    ):
        self.stats["leafRejects"] += 1
        self.stats["nodesPruned"] += 1
        self._emit({
            "type": "leaf_reject",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": False,
            "failedBound": "leaf_mismatch",
            "boundEvaluations": [],
            "leafChecks": leaf_checks,
            "skippedLeaves": 1,
            "line": line,
        })

    def on_accept(
        self,
        node_id,
        parent_id,
        candidate,
        depth,
        position,
        color,
        leaf_checks,
        line,
    ):
        self._emit({
            "type": "accept",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": True,
            "failedBound": None,
            "boundEvaluations": [],
            "leafChecks": leaf_checks,
            "skippedLeaves": 0,
            "line": line,
        })

    def on_choose_color(self, node_id, parent_id, candidate, depth, position, color, line):
        # Kept internal; enter event on child already shows placement cleanly
        pass

    def on_backtrack(self, node_id, parent_id, candidate, depth, position, color, line):
        self.stats["backtracks"] += 1
        self._emit({
            "type": "backtrack",
            "nodeId": node_id,
            "parentId": parent_id,
            "candidate": list(candidate),
            "depth": depth,
            "position": position,
            "color": color,
            "valid": None,
            "failedBound": None,
            "boundEvaluations": [],
            "leafChecks": [],
            "skippedLeaves": 0,
            "line": line,
        })


def normalize_history(raw_history, allowed_colors, pegs, allow_duplicates):
    history = []
    for i, entry in enumerate(raw_history or []):
        guess = validate_combination(
            entry["guess"], allowed_colors, pegs, allow_duplicates, f"history[{i}].guess"
        )
        black = int(entry["black"])
        white = int(entry["white"])
        if black < 0 or white < 0 or black + white > pegs:
            raise ValueError(f"Invalid feedback in history[{i}]: black={black}, white={white}.")
        history.append((guess, black, white))
    return history


def run_single_trace(payload):
    algorithm = payload.get("algorithm", "backtracking")
    if algorithm not in ("backtracking", "branch_bound"):
        raise ValueError("algorithm must be 'backtracking' or 'branch_bound'.")

    num_colors = int(payload.get("numColors", 6))
    pegs = int(payload.get("numPegs", 4))
    allow_duplicates = bool(payload.get("allowDuplicates", True))
    max_events = min(max(int(payload.get("maxEvents", 1000)), 50), 2500)
    record_events = bool(payload.get("recordEvents", True))

    allowed_colors = validate_config(num_colors, pegs, allow_duplicates)
    color_order = payload.get("colorOrder") or allowed_colors
    if len(color_order) != num_colors or set(color_order) != set(allowed_colors):
        color_order = allowed_colors

    history = normalize_history(payload.get("history", []), allowed_colors, pegs, allow_duplicates)
    recorder = TraceRecorder(algorithm, max_events=max_events, record_events=record_events)

    start_ns = time.perf_counter_ns()
    if algorithm == "backtracking":
        result = backtracking(
            history,
            color_order=color_order,
            pegs=pegs,
            allow_duplicates=allow_duplicates,
            recorder=recorder,
        )
    else:
        result = branch_and_bound(
            history,
            color_order=color_order,
            pegs=pegs,
            allow_duplicates=allow_duplicates,
            recorder=recorder,
        )
    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

    # Also measure pure un-traced execution time for realistic performance comparison
    pure_start_ns = time.perf_counter_ns()
    if algorithm == "backtracking":
        backtracking(
            history,
            color_order=color_order,
            pegs=pegs,
            allow_duplicates=allow_duplicates,
            recorder=None,
        )
    else:
        branch_and_bound(
            history,
            color_order=color_order,
            pegs=pegs,
            allow_duplicates=allow_duplicates,
            recorder=None,
        )
    pure_elapsed_ms = (time.perf_counter_ns() - pure_start_ns) / 1_000_000.0

    return {
        "algorithm": algorithm,
        "config": {
            "numColors": num_colors,
            "numPegs": pegs,
            "allowDuplicates": allow_duplicates,
            "colors": color_order,
            "searchSpace": total_search_space(num_colors, pegs, allow_duplicates),
        },
        "history": [
            {"guess": g, "black": b, "white": w} for g, b, w in history
        ],
        "candidate": result,
        "found": result is not None,
        "stats": recorder.stats,
        "executionTimeMs": round(pure_elapsed_ms, 4),
        "tracedTimeMs": round(elapsed_ms, 4),
        "totalEvents": recorder.total_events,
        "traceTruncated": recorder.truncated,
        "events": recorder.events,
    }


def _solve_full_game(algorithm, secret, initial_guess, color_order, pegs, allow_duplicates, max_attempts=20):
    history = []
    attempts = []
    total_stats = {
        "nodesExplored": 0,
        "nodesPruned": 0,
        "bound1Prunes": 0,
        "bound2Prunes": 0,
        "bound3Prunes": 0,
        "leafRejects": 0,
        "backtracks": 0,
        "maxDepth": 0,
        "leavesSkipped": 0,
    }
    total_time_ms = 0.0
    solved = False

    for attempt_num in range(1, max_attempts + 1):
        if attempt_num == 1:
            guess = list(initial_guess)
            black, white = calculate_feedback(secret, guess, colors=color_order)
            attempts.append({
                "attempt": attempt_num,
                "guess": guess,
                "black": black,
                "white": white,
                "isInitialGuess": True,
                "stats": {k: 0 for k in total_stats},
                "executionTimeMs": 0.0,
                "historyBefore": [],
            })
        else:
            recorder = TraceRecorder(algorithm, max_events=0, record_events=False)
            if algorithm == "backtracking":
                guess = backtracking(
                    history,
                    color_order=color_order,
                    pegs=pegs,
                    allow_duplicates=allow_duplicates,
                    recorder=recorder,
                )
            else:
                guess = branch_and_bound(
                    history,
                    color_order=color_order,
                    pegs=pegs,
                    allow_duplicates=allow_duplicates,
                    recorder=recorder,
                )

            # Pure timing without tracing overhead
            pure_start_ns = time.perf_counter_ns()
            if algorithm == "backtracking":
                backtracking(
                    history,
                    color_order=color_order,
                    pegs=pegs,
                    allow_duplicates=allow_duplicates,
                    recorder=None,
                )
            else:
                branch_and_bound(
                    history,
                    color_order=color_order,
                    pegs=pegs,
                    allow_duplicates=allow_duplicates,
                    recorder=None,
                )
            pure_ms = (time.perf_counter_ns() - pure_start_ns) / 1_000_000.0
            total_time_ms += pure_ms

            if guess is None:
                break

            black, white = calculate_feedback(secret, guess, colors=color_order)
            for k in total_stats:
                if k == "maxDepth":
                    total_stats[k] = max(total_stats[k], recorder.stats[k])
                else:
                    total_stats[k] += recorder.stats[k]

            attempts.append({
                "attempt": attempt_num,
                "guess": list(guess),
                "black": black,
                "white": white,
                "isInitialGuess": False,
                "stats": dict(recorder.stats),
                "executionTimeMs": round(pure_ms, 4),
                "historyBefore": [{"guess": g, "black": b, "white": w} for g, b, w in history],
            })

        if black == pegs:
            solved = True
            break
        history.append((list(guess), black, white))

    return {
        "algorithm": algorithm,
        "solved": solved,
        "guessCount": len(attempts),
        "totalTimeMs": round(total_time_ms, 4),
        "totals": total_stats,
        "attempts": attempts,
    }


def run_comparison(payload):
    num_colors = int(payload.get("numColors", 6))
    pegs = int(payload.get("numPegs", 4))
    allow_duplicates = bool(payload.get("allowDuplicates", True))
    allowed_colors = validate_config(num_colors, pegs, allow_duplicates)
    color_order = payload.get("colorOrder") or allowed_colors
    if len(color_order) != num_colors or set(color_order) != set(allowed_colors):
        color_order = allowed_colors

    if payload.get("secret"):
        secret = validate_combination(payload["secret"], allowed_colors, pegs, allow_duplicates, "secret")
    else:
        if allow_duplicates:
            secret = [random.choice(allowed_colors) for _ in range(pegs)]
        else:
            secret = random.sample(allowed_colors, pegs)

    if payload.get("initialGuess"):
        initial_guess = validate_combination(
            payload["initialGuess"], allowed_colors, pegs, allow_duplicates, "initialGuess"
        )
    else:
        # Deterministic neutral default when user hasn't picked one, or random if requested
        if allow_duplicates:
            initial_guess = [allowed_colors[i % len(allowed_colors)] for i in range(pegs)]
        else:
            initial_guess = list(allowed_colors[:pegs])

    bt_result = _solve_full_game("backtracking", secret, initial_guess, color_order, pegs, allow_duplicates)
    bb_result = _solve_full_game("branch_bound", secret, initial_guess, color_order, pegs, allow_duplicates)

    return {
        "config": {
            "numColors": num_colors,
            "numPegs": pegs,
            "allowDuplicates": allow_duplicates,
            "colors": color_order,
            "searchSpace": total_search_space(num_colors, pegs, allow_duplicates),
        },
        "secret": secret,
        "initialGuess": initial_guess,
        "backtracking": bt_result,
        "branchBound": bb_result,
    }


def count_remaining_candidates(payload):
    num_colors = int(payload.get("numColors", 6))
    pegs = int(payload.get("numPegs", 4))
    allow_duplicates = bool(payload.get("allowDuplicates", True))
    allowed_colors = validate_config(num_colors, pegs, allow_duplicates)
    history = normalize_history(payload.get("history", []), allowed_colors, pegs, allow_duplicates)
    max_samples = min(max(int(payload.get("maxSamples", 8)), 0), 20)
    space = total_search_space(num_colors, pegs, allow_duplicates)

    if space > 40000:
        return {
            "exact": False,
            "count": None,
            "searchSpace": space,
            "samples": [],
            "message": f"Search space ({space:,}) exceeds instant enumeration cap (40,000).",
        }

    count = 0
    samples = []
    current = []

    def dfs():
        nonlocal count
        if len(current) == pegs:
            for old_guess, old_black, old_white in history:
                b, w = calculate_feedback(current, old_guess, colors=allowed_colors)
                if b != old_black or w != old_white:
                    return
            count += 1
            if len(samples) < max_samples:
                samples.append(list(current))
            return

        # Safe prefix check using Bound 1 & 2 & 3 to count fast while staying exact
        length = len(current)
        if length > 0 and history:
            for old_guess, old_black, old_white in history:
                pb = sum(1 for i in range(length) if current[i] == old_guess[i])
                if pb > old_black or pb + (pegs - length) < old_black:
                    return
                sh = sum(min(current.count(c), old_guess.count(c)) for c in set(current))
                if sh > old_black + old_white:
                    return

        for color in allowed_colors:
            if not allow_duplicates and color in current:
                continue
            current.append(color)
            dfs()
            current.pop()

    dfs()
    return {
        "exact": True,
        "count": count,
        "searchSpace": space,
        "samples": samples,
    }


def compute_feedback(payload):
    num_colors = int(payload.get("numColors", 6))
    pegs = int(payload.get("numPegs", 4))
    allow_duplicates = bool(payload.get("allowDuplicates", True))
    allowed_colors = validate_config(num_colors, pegs, allow_duplicates)
    secret = validate_combination(payload["secret"], allowed_colors, pegs, allow_duplicates, "secret")
    guess = validate_combination(payload["guess"], allowed_colors, pegs, allow_duplicates, "guess")
    black, white = calculate_feedback(secret, guess, colors=allowed_colors)

    exact_positions = [i for i, (s, g) in enumerate(zip(secret, guess)) if s == g]
    remaining_secret = [s for i, s in enumerate(secret) if i not in exact_positions]
    remaining_guess = [g for i, g in enumerate(guess) if i not in exact_positions]
    color_matches = []
    for color in allowed_colors:
        sc = remaining_secret.count(color)
        gc = remaining_guess.count(color)
        m = min(sc, gc)
        if m > 0:
            color_matches.append({"color": color, "secretCount": sc, "guessCount": gc, "white": m})

    return {
        "black": black,
        "white": white,
        "exactPositions": exact_positions,
        "remainingSecret": remaining_secret,
        "remainingGuess": remaining_guess,
        "colorMatches": color_matches,
    }


def generate_random_secret(payload):
    num_colors = int(payload.get("numColors", 6))
    pegs = int(payload.get("numPegs", 4))
    allow_duplicates = bool(payload.get("allowDuplicates", True))
    allowed_colors = validate_config(num_colors, pegs, allow_duplicates)
    if allow_duplicates:
        secret = [random.choice(allowed_colors) for _ in range(pegs)]
    else:
        secret = random.sample(allowed_colors, pegs)
    return {
        "secret": secret,
        "config": {
            "numColors": num_colors,
            "numPegs": pegs,
            "allowDuplicates": allow_duplicates,
            "colors": allowed_colors,
            "searchSpace": total_search_space(num_colors, pegs, allow_duplicates),
        },
    }


def main():
    try:
        raw = sys.stdin.read()
        req = json.loads(raw) if raw.strip() else {}
        action = req.get("action")
        payload = req.get("payload", {})

        if action == "trace":
            data = run_single_trace(payload)
        elif action == "compare":
            data = run_comparison(payload)
        elif action == "remaining":
            data = count_remaining_candidates(payload)
        elif action == "feedback":
            data = compute_feedback(payload)
        elif action == "random_secret":
            data = generate_random_secret(payload)
        else:
            raise ValueError(f"Unknown action: {action}")

        sys.stdout.write(json.dumps({"ok": True, "data": data}))
    except Exception as exc:
        sys.stdout.write(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(1)


if __name__ == "__main__":
    main()
