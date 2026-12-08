from __future__ import annotations
from enum import Enum
from pieces import Position, Color, Piece, Board, Queen


class GameState(Enum):
    ONGOING = "ongoing"
    CHECK = "check"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"

    @property
    def is_over(self) -> bool:
        return self in (GameState.CHECKMATE, GameState.STALEMATE)


class Game:
    """The one object a user interface talks to.

    Hides the Board: callers never touch squares, en passant, or the
    move/undo simulation used for check detection."""

    def __init__(self, board: Board | None = None):
        self._board = board if board is not None else Board()
        self._turn = Color.WHITE
        self._state = self._compute_state()

    # ---------- queries ----------
    @property
    def turn(self) -> Color:
        return self._turn

    def state(self) -> GameState:
        """State of the side to move. Computed once per move, not on every call."""
        return self._state

    def piece_at(self, pos: Position) -> Piece | None:
        return self._board.get_piece(pos)

    def legal_moves(self, pos: Position) -> list[Position]:
        """Legal destinations for the piece at pos; empty if it is not that side's turn."""
        piece = self._board.get_piece(pos)
        if piece is None or piece.color != self._turn or self._state.is_over:
            return []
        return self._board.legal_moves(pos)

    def needs_promotion(self, src: Position, dest: Position) -> bool:
        piece = self._board.get_piece(src)
        return piece is not None and piece.promotes_at(dest)

    # ---------- commands ----------
    def make_move(self, src: Position, dest: Position, promotion: type[Piece] = Queen) -> bool:
        """Plays the move if legal. Returns whether it was played."""
        if dest not in self.legal_moves(src):
            return False
        self._board.play(src, dest, promotion)
        self._turn = self._turn.opposite
        self._state = self._compute_state()
        return True

    # ---------- internals ----------
    def _compute_state(self) -> GameState:
        in_check = self._board.is_in_check(self._turn)
        has_moves = any(self._board.legal_moves(pos) for pos, _ in self._board.pieces_of(self._turn))
        if has_moves:
            return GameState.CHECK if in_check else GameState.ONGOING
        return GameState.CHECKMATE if in_check else GameState.STALEMATE

    def __str__(self) -> str:
        return str(self._board)