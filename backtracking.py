import math
import random

# Mastermind game settings (defaults matching the original case study)
COLORS = ["R", "G", "B", "Y", "O", "P"]
PEGS = 4


# Calculate black and white feedback
def calculate_feedback(secret, guess, colors=None):
    active_colors = colors if colors is not None else list(dict.fromkeys(list(secret) + list(guess)))
    black = 0
    remaining_secret = []
    remaining_guess = []

    for s, g in zip(secret, guess):
        if s == g:
            black += 1
        else:
            remaining_secret.append(s)
            remaining_guess.append(g)

    white = 0
    for color in active_colors:
        white += min(
            remaining_secret.count(color),
            remaining_guess.count(color),
        )

    return black, white


def _count_subtree_leaves(depth, pegs, num_colors, allow_duplicates):
    remaining = pegs - depth
    if remaining <= 0:
        return 1
    if allow_duplicates:
        return num_colors ** remaining
    available = num_colors - depth
    if available < remaining:
        return 0
    return math.perm(available, remaining)


def evaluate_prefix_consistency(current, history, pegs=PEGS, colors=None):
    """Evaluate backtracking's prefix consistency checks with detailed values.

    Preserves the exact two conditions from the original backtracking.py:
      1. prefix_matches > old_black -> invalid
      2. max_shared > old_black + old_white -> invalid
    """
    length = len(current)
    evaluations = []
    overall_valid = True
    first_failed_bound = None

    for idx, (old_guess, old_black, old_white) in enumerate(history):
        prefix_matches = sum(
            1 for i in range(length) if current[i] == old_guess[i]
        )
        exact_positions = [i for i in range(length) if current[i] == old_guess[i]]
        bound1_pass = prefix_matches <= old_black

        # Total shared colors (ignoring position) cannot exceed old_black + old_white
        shared_breakdown = {}
        max_shared = 0
        for c in set(current):
            c_cur = current.count(c)
            c_old = old_guess.count(c)
            contrib = min(c_cur, c_old)
            if contrib > 0:
                shared_breakdown[c] = {"current": c_cur, "guess": c_old, "shared": contrib}
            max_shared += contrib

        total_feedback = old_black + old_white
        bound2_pass = max_shared <= total_feedback

        failed_bound = None
        if not bound1_pass:
            failed_bound = "bound1"
        elif not bound2_pass:
            failed_bound = "bound2"

        evaluations.append({
            "guessIndex": idx,
            "guess": list(old_guess),
            "oldBlack": old_black,
            "oldWhite": old_white,
            "totalFeedback": total_feedback,
            "prefixBlack": prefix_matches,
            "exactPositions": exact_positions,
            "bound1Pass": bound1_pass,
            "shared": max_shared,
            "sharedBreakdown": shared_breakdown,
            "bound2Pass": bound2_pass,
            "remainingPositions": pegs - length,
            "maxBlack": prefix_matches + (pegs - length),
            "bound3Pass": None,  # Backtracking does NOT evaluate Bound 3
            "failedBound": failed_bound,
        })

        if failed_bound is not None and overall_valid:
            overall_valid = False
            first_failed_bound = failed_bound

    return overall_valid, first_failed_bound, evaluations


# Prune partial prefixes that already violate past feedback
def is_prefix_consistent(current, history):
    length = len(current)

    for old_guess, old_black, old_white in history:
        prefix_matches = sum(
            1 for i in range(length) if current[i] == old_guess[i]
        )
        if prefix_matches > old_black:
            return False

        # Total shared colors (ignoring position) cannot exceed old_black + old_white
        max_shared = sum(
            min(current.count(c), old_guess.count(c)) for c in set(current)
        )
        if max_shared > old_black + old_white:
            return False

    return True


# Generate a valid guess using backtracking with prefix pruning
def backtracking(
    history,
    color_order=None,
    pegs=PEGS,
    allow_duplicates=True,
    recorder=None,
):
    if color_order is None:
        color_order = list(COLORS)
    else:
        color_order = list(color_order)

    num_colors = len(color_order)
    node_counter = 0

    def next_node_id():
        nonlocal node_counter
        nid = node_counter
        node_counter += 1
        return nid

    def search(current, parent_id=None, placed_color=None):
        node_id = next_node_id()
        depth = len(current)

        if recorder is not None:
            recorder.on_visit(
                node_id=node_id,
                parent_id=parent_id,
                candidate=current,
                depth=depth,
                position=depth - 1 if depth > 0 else 0,
                color=placed_color,
                line=2,
            )

        if recorder is None:
            if not is_prefix_consistent(current, history):
                return None
        else:
            is_valid, failed_bound, evals = evaluate_prefix_consistency(
                current, history, pegs=pegs, colors=color_order
            )
            if history:
                recorder.on_check(
                    node_id=node_id,
                    parent_id=parent_id,
                    candidate=current,
                    depth=depth,
                    position=depth - 1 if depth > 0 else 0,
                    color=placed_color,
                    valid=is_valid,
                    bound_evaluations=evals,
                    failed_bound=failed_bound,
                    line=2,
                )
            if not is_valid:
                skipped = _count_subtree_leaves(depth, pegs, num_colors, allow_duplicates)
                recorder.on_prune(
                    node_id=node_id,
                    parent_id=parent_id,
                    candidate=current,
                    depth=depth,
                    position=depth - 1 if depth > 0 else 0,
                    color=placed_color,
                    bound_evaluations=evals,
                    failed_bound=failed_bound,
                    skipped_leaves=skipped,
                    line=3,
                )
                return None

        if len(current) == pegs:
            leaf_checks = []
            for idx, (old_guess, old_black, old_white) in enumerate(history):
                black, white = calculate_feedback(current, old_guess, colors=color_order)
                matched = (black == old_black and white == old_white)
                leaf_checks.append({
                    "guessIndex": idx,
                    "guess": list(old_guess),
                    "expectedBlack": old_black,
                    "expectedWhite": old_white,
                    "actualBlack": black,
                    "actualWhite": white,
                    "matched": matched,
                })
                if not matched:
                    if recorder is not None:
                        recorder.on_leaf_reject(
                            node_id=node_id,
                            parent_id=parent_id,
                            candidate=current,
                            depth=depth,
                            position=pegs - 1,
                            color=placed_color,
                            leaf_checks=leaf_checks,
                            line=6,
                        )
                    return None

            if recorder is not None:
                recorder.on_accept(
                    node_id=node_id,
                    parent_id=parent_id,
                    candidate=current,
                    depth=depth,
                    position=pegs - 1,
                    color=placed_color,
                    leaf_checks=leaf_checks,
                    line=7,
                )
            return current.copy()

        for color in color_order:
            if not allow_duplicates and color in current:
                continue

            current.append(color)
            if recorder is not None:
                recorder.on_choose_color(
                    node_id=node_id,
                    parent_id=parent_id,
                    candidate=current[:-1],
                    depth=depth,
                    position=depth,
                    color=color,
                    line=9,
                )

            result = search(current, parent_id=node_id, placed_color=color)
            if result is not None:
                return result

            popped = current.pop()
            if recorder is not None:
                recorder.on_backtrack(
                    node_id=node_id,
                    parent_id=parent_id,
                    candidate=current,
                    depth=depth,
                    position=depth,
                    color=popped,
                    line=11,
                )

        return None

    return search([])


def play_game():
    secret = [random.choice(COLORS) for _ in range(PEGS)]
    history = []
    attempts = 0

    print("\n========== MASTERMIND GAME ==========")
    print("Available colours:", COLORS)
    print("Find the secret combination of 4 pegs.")
    print("=====================================")

    while True:
        attempts += 1

        if not history:
            guess = [random.choice(COLORS) for _ in range(PEGS)]
        else:
            shuffled_colors = COLORS.copy()
            random.shuffle(shuffled_colors)
            guess = backtracking(history, shuffled_colors)

        if guess is None:
            print("No valid combination found! (Check history for contradictions.)")
            break

        black, white = calculate_feedback(secret, guess)

        print(f"\nAttempt: {attempts}")
        print("Computer guess:", " ".join(guess))
        print("Black pegs:", black)
        print("White pegs:", white)

        if black == PEGS:
            print("\nPUZZLE SOLVED!")
            print("Secret combination:", " ".join(secret))
            print("Total attempts:", attempts)
            break

        history.append((guess, black, white))


if __name__ == "__main__":
    play_game()
