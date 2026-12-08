from __future__ import annotations
import tkinter as tk
from typing import Callable

from game import Game, GameState
from pieces import Position, Color, Board, Piece, Queen

SQUARE = 72
LIGHT, DARK = "#f0d9b5", "#b58863"
SELECTED, LAST_MOVE = "#f6f669", "#cdd26a"
HINT = "#5a8f4a"

# Solid glyphs keyed by Piece.SYMBOL. An unknown piece (e.g. a new
# Archbishop) falls back to drawing its SYMBOL letter, so the GUI needs no
# change when new piece classes are added.
GLYPHS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}


class ChessGUI:
    def __init__(self, board_factory: Callable[[], Board] = Board):
        self.board_factory = board_factory
        self.game = Game(board_factory())
        self.selected: Position | None = None
        self.targets: list[Position] = []
        self.last_move: tuple[Position, Position] | None = None

        self.window = tk.Tk()
        self.window.title("Chess")
        self.window.resizable(False, False)

        self.canvas = tk.Canvas(self.window, width=Board.FILES * SQUARE, height=Board.RANKS * SQUARE, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)

        bar = tk.Frame(self.window)
        bar.pack(fill="x", padx=8, pady=6)
        self.status = tk.Label(bar, font=("Arial", 14), anchor="w")
        self.status.pack(side="left")
        tk.Button(bar, text="New game", command=self.restart).pack(side="right")
        self.window.bind("r", lambda event: self.restart())

        self.draw()

    # ---------- coordinates ----------
    @staticmethod
    def to_pixel(pos: Position) -> tuple[int, int]:
        """Top-left pixel of a square (rank 8 is drawn at the top)."""
        return (pos.file - 1) * SQUARE, (Board.RANKS - pos.rank) * SQUARE

    @staticmethod
    def to_position(x: int, y: int) -> Position:
        return Position(x // SQUARE + 1, Board.RANKS - y // SQUARE)

    # ---------- events ----------
    def on_click(self, event):
        pos = self.to_position(event.x, event.y)
        if not Board.is_on_board(pos) or self.game.state().is_over:
            return

        if self.selected is not None and pos in self.targets:
            self.try_move(self.selected, pos)
            return

        piece = self.game.piece_at(pos)
        if piece is not None and piece.color == self.game.turn:
            self.selected = pos
            self.targets = self.game.legal_moves(pos)
        else:
            self.selected, self.targets = None, []
        self.draw()

    def try_move(self, src: Position, dest: Position):
        promotion = self.ask_promotion() if self.game.needs_promotion(src, dest) else Queen
        if self.game.make_move(src, dest, promotion):
            self.last_move = (src, dest)
        self.selected, self.targets = None, []
        self.draw()

    def ask_promotion(self):
        """Small modal window; returns the chosen piece class."""
        choice = [Queen]
        dialog = tk.Toplevel(self.window)
        dialog.title("Promote to")
        dialog.transient(self.window)
        dialog.resizable(False, False)

        def pick(cls):
            choice[0] = cls
            dialog.destroy()

        for cls in Piece.promotion_options():
            tk.Button(dialog, text=cls.__name__, width=10, command=lambda c=cls: pick(c)).pack(padx=10, pady=3)
        dialog.grab_set()
        self.window.wait_window(dialog)
        return choice[0]

    def restart(self):
        self.game = Game(self.board_factory())
        self.selected, self.targets, self.last_move = None, [], None
        self.draw()

    # ---------- state ----------
    def status_text(self) -> str:
        color, state = self.game.turn, self.game.state()
        if state == GameState.CHECKMATE:
            return f"Checkmate! {color.opposite.value} wins. (R to restart)"
        if state == GameState.STALEMATE:
            return "Stalemate! Draw. (R to restart)"
        text = f"{color.value} to move"
        return text + " - Check!" if state == GameState.CHECK else text

    # ---------- drawing ----------
    def draw(self):
        self.canvas.delete("all")
        for file in range(1, Board.FILES + 1):
            for rank in range(1, Board.RANKS + 1):
                self.draw_square(Position(file, rank))
        self.status.config(text=self.status_text())

    def draw_square(self, pos: Position):
        x, y = self.to_pixel(pos)
        color = LIGHT if (pos.file + pos.rank) % 2 == 1 else DARK
        if self.last_move and pos in self.last_move:
            color = LAST_MOVE
        if pos == self.selected:
            color = SELECTED
        self.canvas.create_rectangle(x, y, x + SQUARE, y + SQUARE, fill=color, outline="")

        piece = self.game.piece_at(pos)
        if piece is not None:
            self.draw_piece(piece, x, y)

        if pos in self.targets:
            cx, cy = x + SQUARE // 2, y + SQUARE // 2
            if piece is None:
                r = SQUARE // 8
                self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=HINT, outline="")
            else:
                r = SQUARE // 2 - 4
                self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=HINT, width=4)

    def draw_piece(self, piece: Piece, x: int, y: int):
        glyph = GLYPHS.get(piece.SYMBOL, piece.SYMBOL)
        fill, edge = ("#ffffff", "#000000") if piece.color == Color.WHITE else ("#111111", "#ffffff")
        cx, cy = x + SQUARE // 2, y + SQUARE // 2
        font = ("Segoe UI Symbol", 40)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # thin outline
            self.canvas.create_text(cx + dx, cy + dy, text=glyph, font=font, fill=edge)
        self.canvas.create_text(cx, cy, text=glyph, font=font, fill=fill)

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    ChessGUI().run()