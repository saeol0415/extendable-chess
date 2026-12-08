from __future__ import annotations
from enum import Enum
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import NamedTuple


class Position(NamedTuple):
    file: int
    rank: int


@dataclass
class MoveRecord:
    """Everything needed to undo a move. Hooks may adjust captured/captured_pos
    (e.g. en passant captures a pawn that is not on the destination square)."""
    src: Position
    dest: Position
    captured: Piece | None
    captured_pos: Position
    had_moved: bool
    prev_en_passant: Position | None


class Color(Enum):
    WHITE = "White"
    BLACK = "Black"

    @property
    def opposite(self) -> Color:
        return Color.WHITE if self == Color.BLACK else Color.BLACK


class Piece(ABC):
    SYMBOL = "?"
    PROMOTION_TARGET = False  # True if a pawn may promote into this piece

    def __init__(self, color: Color):
        self.color = color
        self._has_moved = False

    @property
    def has_moved(self) -> bool:
        """Read-only from outside: use mark_moved()/restore_moved() to change it."""
        return self._has_moved

    def mark_moved(self) -> None:
        self._has_moved = True

    def restore_moved(self, had_moved: bool) -> None:
        """Used when a move is undone."""
        self._has_moved = had_moved

    @classmethod
    def promotion_options(cls) -> list[type[Piece]]:
        """All piece classes a pawn may promote into (PROMOTION_TARGET = True),
        found automatically, so new piece classes need no registration."""
        found, seen = [], set()
        pending = list(Piece.__subclasses__())
        while pending:
            sub = pending.pop(0)
            if sub in seen:  # multiple inheritance can reach a class twice
                continue
            seen.add(sub)
            if sub.PROMOTION_TARGET:
                found.append(sub)
            pending.extend(sub.__subclasses__())
        return found

    @abstractmethod
    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        raise NotImplementedError

    def attacked_squares(self, board: Board, pos: Position) -> list[Position]:
        """Squares this piece threatens. Defaults to pseudo_legal_moves,
        override when moves and attacks diverge (e.g. Pawn)."""
        return self.pseudo_legal_moves(board, pos)
    
    def on_move(self, board: Board, move: MoveRecord) -> None:
        """Hook called right after this piece moved. Override for side effects
        (e.g. King moves the rook when castling)."""

    def on_undo(self, board: Board, move: MoveRecord) -> None:
        """Hook that reverses on_move."""

    def promotes_at(self, dest: Position) -> bool:
        """Whether reaching dest triggers promotion. Only Pawn overrides."""
        return False

    def _sliding_moves(self, board: Board, pos: Position, directions: list[tuple[int, int]]) -> list[Position]:
        moves = []
        for df, dr in directions:
            f, r = pos.file + df, pos.rank + dr
            target = Position(f, r)
            while board.is_on_board(target):
                occupant = board.get_piece(target)
                if occupant is None or occupant.color == self.color.opposite:
                    moves.append(target)
                if occupant is not None:
                    break
                f, r = f + df, r + dr
                target = Position(f, r)
        return moves
    
    def _leaping_moves(self, board: Board, pos: Position, offsets: list[tuple[int, int]]) -> list[Position]:
        moves = []
        for df, dr in offsets:
            target = Position(pos.file + df, pos.rank + dr)
            if not board.is_on_board(target):
                continue
            occupant = board.get_piece(target)
            if occupant is None or occupant.color == self.color.opposite:
                moves.append(target)
        return moves


class Pawn(Piece):
    SYMBOL = "P"

    @property
    def _direction(self) -> int:
        return 1 if self.color == Color.WHITE else -1

    def _forward_moves(self, board: Board, pos: Position) -> list[Position]:
        moves = []
        one_step = Position(pos.file, pos.rank + self._direction)
        two_step = Position(pos.file, pos.rank + 2 * self._direction)

        if board.is_on_board(one_step) and board.get_piece(one_step) is None:
            moves.append(one_step)
            if not self.has_moved and board.is_on_board(two_step) and board.get_piece(two_step) is None:
                moves.append(two_step)
        return moves

    def promotes_at(self, dest: Position) -> bool:
        return dest.rank == (Board.RANKS if self.color == Color.WHITE else 1)

    def attacked_squares(self, board: Board, pos: Position) -> list[Position]:
        squares = []
        for df in (-1, 1):
            target = Position(pos.file + df, pos.rank + self._direction)
            if board.is_on_board(target):
                squares.append(target)
        return squares
    
    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        moves = self._forward_moves(board, pos)
        for target in self.attacked_squares(board, pos):
            occupant = board.get_piece(target)
            if occupant is not None and occupant.color == self.color.opposite:
                moves.append(target)
            elif occupant is None and target == board.en_passant:
                moves.append(target)  # en passant capture
        return moves

    def on_move(self, board: Board, move: MoveRecord) -> None:
        src, dest = move.src, move.dest
        if abs(dest.rank - src.rank) == 2:
            # Double step: the skipped square can be captured en passant next turn.
            board.set_en_passant(Position(src.file, (src.rank + dest.rank) // 2))
        elif src.file != dest.file and dest == move.prev_en_passant:
            # En passant: the captured pawn sits beside us, not on dest.
            victim_pos = Position(dest.file, src.rank)
            move.captured_pos = victim_pos
            move.captured = board.get_piece(victim_pos)
            board.set_piece(victim_pos, None)


class Knight(Piece):
    SYMBOL = "N"
    PROMOTION_TARGET = True

    OFFSETS = [
        (1, 2), (-1, 2), (-1, -2), (1, -2),
        (2, 1), (-2, 1), (-2, -1), (2, -1)
    ]

    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._leaping_moves(board, pos, self.OFFSETS)
    

class Bishop(Piece):
    SYMBOL = "B"
    PROMOTION_TARGET = True

    DIRECTIONS = [(1, 1), (-1, 1), (-1, -1), (1, -1)]

    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._sliding_moves(board, pos, self.DIRECTIONS)


class Rook(Piece):
    SYMBOL = "R"
    PROMOTION_TARGET = True

    DIRECTIONS = [(1, 0), (0, 1), (-1, 0), (0, -1)]

    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._sliding_moves(board, pos, self.DIRECTIONS)
        

class Queen(Piece):
    SYMBOL = "Q"
    PROMOTION_TARGET = True

    DIRECTIONS = [
        (1, 0), (0, 1), (-1, 0), (0, -1),
        (1, 1), (-1, 1), (-1, -1), (1, -1)
    ]

    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._sliding_moves(board, pos, self.DIRECTIONS)


class King(Piece):
    SYMBOL = "K"

    OFFSETS = [
        (1, 0), (0, 1), (-1, 0), (0, -1),
        (1, 1), (-1, 1), (-1, -1), (1, -1)
    ]
    
    def _basic_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._leaping_moves(board, pos, self.OFFSETS)

    def attacked_squares(self, board: Board, pos: Position) -> list[Position]:
        return self._basic_moves(board, pos)

    def _castling_moves(self, board: Board, pos: Position) -> list[Position]:
        if self.has_moved or board.is_square_attacked(pos, self.color.opposite):
            return []
        rank = pos.rank
        moves = []
        for rook_file, king_dest_file, empty_files, path_files in (
            (8, 7, [6, 7], [6, 7]),     # Kingside
            (1, 3, [2, 3, 4], [3, 4])   # Queenside
        ):
            rook_pos = Position(rook_file, rank)
            rook = board.get_piece(rook_pos)
            if (
                    isinstance(rook, Rook)
                and rook.color == self.color
                and not rook.has_moved
                and all(board.get_piece(Position(f, rank)) is None for f in empty_files)
                and not any(board.is_square_attacked(Position(f, rank), self.color.opposite) for f in path_files)
            ):
                moves.append(Position(king_dest_file, rank))
        return moves

    def pseudo_legal_moves(self, board: Board, pos: Position) -> list[Position]:
        return self._basic_moves(board, pos) + self._castling_moves(board, pos)

    @staticmethod
    def _castling_rook_files(src: Position, dest: Position) -> tuple[int, int] | None:
        """(rook_src_file, rook_dest_file) if this king move is a castle."""
        if abs(src.file - dest.file) != 2:
            return None
        return (1, 4) if dest.file < src.file else (8, 6)

    def on_move(self, board: Board, move: MoveRecord) -> None:
        src, dest = move.src, move.dest
        files = self._castling_rook_files(src, dest)
        if files is None:
            return
        rook_src, rook_dest = Position(files[0], src.rank), Position(files[1], src.rank)
        rook = board.get_piece(rook_src)
        board.set_piece(rook_dest, rook)
        board.set_piece(rook_src, None)
        rook.mark_moved()

    def on_undo(self, board: Board, move: MoveRecord) -> None:
        src, dest = move.src, move.dest
        files = self._castling_rook_files(src, dest)
        if files is None:
            return
        rook_src, rook_dest = Position(files[0], src.rank), Position(files[1], src.rank)
        rook = board.get_piece(rook_dest)
        board.set_piece(rook_src, rook)
        board.set_piece(rook_dest, None)
        rook.restore_moved(False)


class Board:
    """Stores pieces and enforces chess rules.

    Public interface: get_piece, legal_moves, play, is_in_check, ...
    Hidden details: the square dictionary, en passant bookkeeping, and the
    move/undo simulation used to reject moves that leave the king in check."""
    FILES = 8
    RANKS = 8

    DEFAULT_BACK_RANK = [Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook]

    def __init__(self, back_rank: list[type[Piece]] | None = None):
        self._back_rank = back_rank or self.DEFAULT_BACK_RANK
        self.reset()

    def reset(self) -> None:
        self._squares: dict[Position, Piece] = {}
        self._en_passant: Position | None = None  # square a pawn may capture onto en passant
        for file, piece_cls in enumerate(self._back_rank, start=1):
            self.set_piece(Position(file, 1), piece_cls(Color.WHITE))
            self.set_piece(Position(file, 2), Pawn(Color.WHITE))
            self.set_piece(Position(file, 7), Pawn(Color.BLACK))
            self.set_piece(Position(file, 8), piece_cls(Color.BLACK))

    # ---------- squares ----------
    def get_piece(self, pos: Position) -> Piece | None:
        return self._squares.get(pos)

    def set_piece(self, pos: Position, piece: Piece | None) -> None:
        if piece is None:
            self._squares.pop(pos, None)
        else:
            self._squares[pos] = piece

    @classmethod
    def is_on_board(cls, pos: Position) -> bool:
        return 1 <= pos.file <= cls.FILES and 1 <= pos.rank <= cls.RANKS

    def pieces_of(self, color: Color) -> list[tuple[Position, Piece]]:
        """Snapshot of (position, piece) pairs for one side."""
        return [(pos, p) for pos, p in self._squares.items() if p.color == color]

    # ---------- en passant ----------
    @property
    def en_passant(self) -> Position | None:
        """Square a pawn may capture onto en passant this turn (read-only)."""
        return self._en_passant

    def set_en_passant(self, pos: Position | None) -> None:
        """Called by Pawn.on_move after a double step."""
        self._en_passant = pos

    # ---------- attacks and check ----------
    def find_king(self, color: Color) -> Position | None:
        for piece_pos, piece in self._squares.items():
            if piece.color == color and isinstance(piece, King):
                return piece_pos
        return None

    def is_square_attacked(self, pos: Position, by_color: Color) -> bool:
        for piece_pos, piece in self._squares.items():
            if piece.color == by_color and pos in piece.attacked_squares(self, piece_pos):
                return True
        return False

    def is_in_check(self, color: Color) -> bool:
        king_pos = self.find_king(color)
        return king_pos is not None and self.is_square_attacked(king_pos, color.opposite)

    # ---------- moves ----------
    def legal_moves(self, pos: Position) -> list[Position]:
        piece = self.get_piece(pos)
        if piece is None:
            return []
        return [dest for dest in piece.pseudo_legal_moves(self, pos) if self._is_move_safe(pos, dest)]

    def play(self, src: Position, dest: Position, promotion: type[Piece] = Queen) -> None:
        """Plays a move (assumed legal), including promotion."""
        piece = self.get_piece(src)
        self._move(src, dest)
        if piece.promotes_at(dest):
            if not promotion.PROMOTION_TARGET:
                promotion = Queen
            promoted = promotion(piece.color)
            promoted.mark_moved()
            self.set_piece(dest, promoted)

    def _move(self, src: Position, dest: Position) -> MoveRecord:
        """Moves a piece and returns a record that _undo_move() can reverse."""
        piece = self.get_piece(src)
        if piece is None:
            raise ValueError(f"No piece at {src}")
        record = MoveRecord(
            src, dest,
            captured=self.get_piece(dest), captured_pos=dest,
            had_moved=piece.has_moved, prev_en_passant=self._en_passant,
        )
        self._en_passant = None  # a pawn's on_move may set it again
        self.set_piece(dest, piece)
        self.set_piece(src, None)
        piece.mark_moved()
        piece.on_move(self, record)
        return record

    def _undo_move(self, move: MoveRecord) -> None:
        piece = self.get_piece(move.dest)
        self.set_piece(move.src, piece)
        self.set_piece(move.dest, None)
        if move.captured is not None:
            self.set_piece(move.captured_pos, move.captured)
        piece.restore_moved(move.had_moved)
        piece.on_undo(self, move)
        self._en_passant = move.prev_en_passant

    def _is_move_safe(self, src: Position, dest: Position) -> bool:
        """Try the move, see if our king is attacked, then take it back."""
        color = self.get_piece(src).color
        record = self._move(src, dest)
        safe = not self.is_in_check(color)
        self._undo_move(record)
        return safe

    def __str__(self):
        lines = []
        for rank in range(self.RANKS, 0, -1):
            row = []
            for file in range(1, self.FILES + 1):
                piece = self.get_piece(Position(file, rank))
                if piece is None:
                    row.append(".")
                else:
                    symbol = piece.SYMBOL
                    row.append(symbol if piece.color == Color.WHITE else symbol.lower())
            lines.append(f"{rank}  {' '.join(row)}")
        lines.append("   " + " ".join("abcdefgh"[:self.FILES]))
        return "\n".join(lines)

if __name__ == "__main__":
    board = Board()
    print(board)