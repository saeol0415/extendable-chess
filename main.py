from __future__ import annotations
from game import Game, GameState
from pieces import Position, Queen, Piece


def parse_square(text: str) -> Position | None:
    """'e2' -> Position(5, 2). Returns None if invalid."""
    if len(text) != 2 or text[0] not in "abcdefgh" or text[1] not in "12345678":
        return None
    return Position("abcdefgh".index(text[0]) + 1, int(text[1]))


def parse_move(line: str) -> tuple[Position, Position, type[Piece]] | None:
    """'e2 e4' or 'e7 e8 q' -> (src, dest, promotion_cls). None if invalid."""
    parts = line.lower().split()
    if len(parts) not in (2, 3):
        return None
    src, dest = parse_square(parts[0]), parse_square(parts[1])
    if src is None or dest is None:
        return None
    if len(parts) == 2:
        return src, dest, Queen
    # Letters come from each promotable piece's SYMBOL, so new pieces work automatically.
    options = {cls.SYMBOL.lower(): cls for cls in Piece.promotion_options()}
    promotion = options.get(parts[2])
    if promotion is None:
        return None  # unknown promotion letter
    return src, dest, promotion


def main():
    game = Game()
    print("Chess! Enter moves like 'e2 e4' (add a piece letter, e.g. n/b/r/q, to choose a promotion). 'quit' to exit.\n")

    while True:
        print(game, "\n")
        state = game.state()
        if state == GameState.CHECKMATE:
            print(f"Checkmate! {game.turn.opposite.value} wins.")
            break
        if state == GameState.STALEMATE:
            print("Stalemate! Draw.")
            break
        if state == GameState.CHECK:
            print("Check!")

        line = input(f"{game.turn.value} to move: ").strip()
        if line.lower() in ("quit", "exit"):
            break
        parsed = parse_move(line)
        if parsed is None:
            print("Invalid format. Example: e2 e4 (promotion: e7 e8 q)\n")
            continue
        if not game.make_move(*parsed):
            print("Illegal move.\n")


if __name__ == "__main__":
    main()