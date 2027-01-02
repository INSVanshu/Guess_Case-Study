
import random

# Mastermind game settings
COLORS = ["R", "G", "B", "Y", "O", "P"]
PEGS = 4


# Calculate black and white feedback
def calculate_feedback(secret, guess):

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

    for color in COLORS:
        white += min(
            remaining_secret.count(color),
            remaining_guess.count(color)
        )

    return black, white


# Branch and Bound feasibility check
def is_promising(current, history):

    length = len(current)

    for old_guess, old_black, old_white in history:

        # Bound 1: Current exact matches cannot exceed
        # the total black matches of the old guess
        prefix_black = sum(
            current[i] == old_guess[i]
            for i in range(length)
        )

        if prefix_black > old_black:
            return False

        # Bound 2: Shared colors cannot exceed
        # total black + white feedback
        shared = sum(
            min(current.count(c), old_guess.count(c))
            for c in COLORS
        )

        if shared > old_black + old_white:
            return False

        # Bound 3: Even if all remaining positions match,
        # black matches must be capable of reaching old_black
        max_black = prefix_black + (PEGS - length)

        if max_black < old_black:
            return False

    return True


# Branch and Bound algorithm
def branch_and_bound(history):

    best_solution = None

    def search(current):

        nonlocal best_solution

        # Bound: Prune impossible branches
        if not is_promising(current, history):
            return

        # Complete combination
        if len(current) == PEGS:

            for old_guess, old_black, old_white in history:

                black, white = calculate_feedback(
                    current, old_guess
                )

                if black != old_black or white != old_white:
                    return

            best_solution = current.copy()
            return

        # Branch: Try every available color
        for color in COLORS:

            current.append(color)

            search(current)

            current.pop()

            if best_solution is not None:
                return

    search([])

    return best_solution


# Main game
def play_game():

    secret = [
        random.choice(COLORS)
        for _ in range(PEGS)
    ]

    history = []
    attempts = 0

    print("\n========== MASTERMIND GAME ==========")
    print("Available colours:", COLORS)
    print("Find the secret combination of 4 pegs.")
    print("=====================================")

    while True:

        attempts += 1

        if not history:

            guess = [
                random.choice(COLORS)
                for _ in range(PEGS)
            ]

        else:

            guess = branch_and_bound(history)

        if guess is None:

            print("No valid combination found!")
            break

        black, white = calculate_feedback(secret, guess)

        print("\nAttempt:", attempts)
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
