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
            remaining_guess.count(color),
        )

    return black, white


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
def backtracking(history, color_order=None):
    if color_order is None:
        color_order = COLORS

    def search(current):
        if not is_prefix_consistent(current, history):
            return None

        if len(current) == PEGS:
            for old_guess, old_black, old_white in history:
                black, white = calculate_feedback(current, old_guess)
                if black != old_black or white != old_white:
                    return None
            return current.copy()

        for color in color_order:
            current.append(color)
            result = search(current)
            if result is not None:
                return result
            current.pop()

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
