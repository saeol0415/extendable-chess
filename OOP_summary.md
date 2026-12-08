# 체스 프로젝트의 객체지향 요소 정리

파일 구성: `pieces.py`(말·보드·규칙), `game.py`(게임 진행), `gui.py`(tkinter 화면), `main.py`(텍스트 콘솔)

---

## 1. 전체 구조 한눈에 보기

```
ChessGUI ──has-a──▶ Game ──has-a──▶ Board ──has-a──▶ Piece (여러 개)
main()   ──uses───▶ Game

Piece (ABC, 추상 클래스)
├── Pawn
├── Knight
├── Bishop
├── Rook
├── Queen
└── King
```

| 클래스 | 책임 (무엇을 담당하나) |
|---|---|
| `Position` | 칸 좌표 (file, rank) |
| `Color` | 흰색/검은색, 상대 색 구하기 |
| `MoveRecord` | 한 수를 되돌리는 데 필요한 정보 |
| `Piece`와 자식들 | 각 말이 어디로 움직이고 어디를 공격하는지 |
| `Board` | 말 배치, 체크 판정, 합법 수 계산, 수 두기 |
| `GameState` | 진행 중 / 체크 / 체크메이트 / 스테일메이트 |
| `Game` | 차례 관리, 수 검증, 상태 계산 (UI가 대화하는 유일한 객체) |
| `ChessGUI` | 클릭 처리, 그리기 |

**책임 분리(Lecture 04):** Lecture 04의 큰 `Game` 클래스 예시와 달리, 각 클래스가 한 가지 일만 맡습니다. 그래서 GUI는 체스 규칙을 전혀 모르고, `Board`는 화면을 전혀 모릅니다.

---

## 2. 클래스와 객체 (Lecture 03)

- `Board()`를 부를 때마다 독립된 보드 객체가 만들어집니다. 그래서 `restart()`는 `Game(self.board_factory())`로 새 게임을 시작할 수 있습니다.
- 말도 각각 객체입니다. 흰 폰 8개는 같은 `Pawn` 클래스의 서로 다른 인스턴스이고, 각자 `color`와 `_has_moved` 상태를 가집니다.

### 클래스 속성 vs 인스턴스 속성

| 종류 | 예시 | 의미 |
|---|---|---|
| 클래스 속성 | `SYMBOL`, `PROMOTION_TARGET`, `DIRECTIONS`, `OFFSETS`, `Board.FILES`, `DEFAULT_BACK_RANK` | 그 클래스의 모든 객체가 공유하는 값 |
| 인스턴스 속성 | `self.color`, `self._has_moved`, `self._squares`, `self._turn` | 객체마다 다른 상태 |

`Knight.OFFSETS`, `Rook.DIRECTIONS`처럼 이동 규칙을 클래스 속성(데이터)으로 두었기 때문에 다른 클래스도 이 값을 재사용할 수 있습니다. 예를 들어 Archbishop은 `Bishop.DIRECTIONS`와 `Knight.OFFSETS`를 가져다 씁니다.

---

## 3. 추상화 (Abstraction)

**사용하는 쪽은 "무엇을 하는지"만 알면 되고, "어떻게 하는지"는 몰라도 됩니다.**

`main.py`의 핵심 흐름:

```python
game = Game()
state = game.state()
game.make_move(src, dest, promotion)
```

`main()`을 쓰는 사람은 다음 내용을 몰라도 됩니다.

- 체크 여부를 확인하려고 수를 실제로 뒀다가 되돌리는 시뮬레이션 (`_move` → `is_in_check` → `_undo_move`)
- 앙파상으로 잡히는 폰이 도착 칸이 아니라 옆 칸에 있다는 사실
- 캐슬링할 때 룩도 같이 움직여야 한다는 사실
- 체크메이트와 스테일메이트를 어떻게 구분하는지

### 추상 클래스 `Piece`

```python
class Piece(ABC):
    @abstractmethod
    def pseudo_legal_moves(self, board, pos) -> list[Position]: ...
```

- `ABC`와 `@abstractmethod`로 "모든 말은 반드시 이동 규칙을 가져야 한다"는 약속을 강제합니다.
- `Piece(Color.WHITE)`처럼 추상 클래스를 직접 만들거나, `pseudo_legal_moves`를 구현하지 않은 자식을 만들면 `TypeError`가 납니다.
- Lecture 04의 `raise NotImplementedError` 방식보다 오류를 더 일찍(객체 생성 시점에) 잡아 줍니다.

---

## 4. 캡슐화 (Encapsulation, Lecture 03)

**객체 내부 상태는 숨기고, 정해진 메서드로만 바꾸게 합니다.**

### `_` 접두사로 내부용 표시

| 숨긴 것 | 위치 | 숨긴 이유 |
|---|---|---|
| `_squares` | `Board` | 바깥에서 딕셔너리를 직접 고치면 규칙이 깨질 수 있음 |
| `_move`, `_undo_move`, `_is_move_safe` | `Board` | 체크 검사용 시뮬레이션 도구일 뿐 공개 기능이 아님 |
| `_en_passant` | `Board` | 폰만 설정해야 하는 값 |
| `_board`, `_turn`, `_state` | `Game` | UI가 보드를 직접 건드리지 못하게 함 |
| `_compute_state` | `Game` | 내부 계산 |
| `_sliding_moves`, `_leaping_moves` | `Piece` | 자식 클래스용 도우미 |
| `_forward_moves`, `_direction` | `Pawn` | 폰 내부 계산 |
| `_basic_moves`, `_castling_moves`, `_castling_rook_files` | `King` | 킹 내부 계산 |

### 읽기 전용 property

```python
@property
def has_moved(self) -> bool:      # Piece
    return self._has_moved

@property
def en_passant(self) -> Position | None:   # Board
    return self._en_passant

@property
def turn(self) -> Color:          # Game
    return self._turn
```

- 바깥에서는 값을 읽을 수만 있고, `piece.has_moved = True`처럼 직접 바꿀 수는 없습니다.
- 값을 바꾸는 길은 의도가 드러나는 메서드 하나뿐입니다. `mark_moved()`, `restore_moved()`, `set_en_passant()`가 여기에 해당합니다.

### Game을 유일한 창구로

`gui.py`와 `main.py`는 `game.board`에 접근하지 않고 `Game`의 공개 메서드만 씁니다.

| 공개 메서드 | 하는 일 |
|---|---|
| `turn` | 누구 차례인지 |
| `state()` | 게임 상태 |
| `piece_at(pos)` | 그 칸의 말 |
| `legal_moves(pos)` | 갈 수 있는 칸 (자기 차례가 아니면 빈 목록) |
| `needs_promotion(src, dest)` | 프로모션 창을 띄워야 하는지 |
| `make_move(src, dest, promotion)` | 수 두기 (불법이면 `False`) |

이렇게 하면 `Board` 내부를 바꿔도 GUI와 main은 고칠 필요가 없습니다.

---

## 5. 컴포지션 (Composition, has-a, Lecture 04)

| 관계 | 코드 |
|---|---|
| `ChessGUI` has a `Game` | `self.game = Game(board_factory())` |
| `Game` has a `Board` | `self._board = board if board is not None else Board()` |
| `Board` has many `Piece`s | `self._squares: dict[Position, Piece]` |

`Board`가 `Piece`를 상속하지 않고 "가지고 있는" 이유는, 보드는 말이 **아니기** 때문입니다(is-a가 아니라 has-a).

### 객체끼리의 상호작용

- `Piece.pseudo_legal_moves(board, pos)`: 말이 보드에 "이 칸 비었어?"라고 묻습니다(`board.get_piece`).
- `King.on_move(board, move)`: 킹이 캐슬링할 때 보드에 룩을 옮겨 달라고 요청합니다(`board.set_piece`).
- `Pawn.on_move(board, move)`: 폰이 두 칸 전진하면 보드에 앙파상 칸을 알립니다(`board.set_en_passant`).

---

## 6. 상속 (Inheritance, is-a, Lecture 04)

Pawn, Knight, Bishop, Rook, Queen, King은 모두 `Piece`입니다(is-a). 부모에서 물려받는 것:

| 물려받는 것 | 내용 |
|---|---|
| `__init__` | `color`, `_has_moved` 초기화 |
| `has_moved`, `mark_moved()`, `restore_moved()` | 움직임 기록 |
| `attacked_squares()` 기본 구현 | 대부분의 말은 "갈 수 있는 칸 = 공격하는 칸" |
| `on_move()`, `on_undo()`, `promotes_at()` 기본 구현 | 아무것도 안 함 / `False` |
| `_sliding_moves()`, `_leaping_moves()` | 코드 재사용 도우미 |
| `promotion_options()` | 프로모션 가능한 클래스 찾기 |

### 중복 제거 효과

- Bishop, Rook, Queen은 `_sliding_moves`에 방향만 다르게 넘깁니다.
- Knight와 King은 `_leaping_moves`에 오프셋만 다르게 넘깁니다.
- 그래서 각 말 클래스는 3~5줄 정도로 짧습니다.

---

## 7. 메서드 오버라이딩과 다형성 (Polymorphism, Lecture 04)

**같은 메서드 이름을 불러도, 실제 객체에 따라 다른 동작이 실행됩니다.**

| 메서드 | 기본(Piece) | 오버라이드한 클래스 |
|---|---|---|
| `pseudo_legal_moves` | 추상 메서드 | 모든 말 (각자 이동 규칙) |
| `attacked_squares` | `pseudo_legal_moves`와 같음 | `Pawn` (대각선만 공격), `King` (캐슬링 제외) |
| `on_move` / `on_undo` | 아무것도 안 함 | `Pawn` (앙파상), `King` (캐슬링 시 룩 이동) |
| `promotes_at` | `False` | `Pawn` (마지막 랭크) |

### 다형성이 실제로 쓰이는 곳

```python
# Board.is_square_attacked — 어떤 말인지 묻지 않는다
for piece_pos, piece in self._squares.items():
    if piece.color == by_color and pos in piece.attacked_squares(self, piece_pos):
        return True
```

```python
# Board._move — 특수 규칙이 있는지 묻지 않는다
piece.on_move(self, record)
```

```python
# Board.play — 폰인지 묻지 않는다
if piece.promotes_at(dest): ...
```

`Board`에는 `if isinstance(piece, Pawn): ... elif isinstance(piece, King): ...` 같은 분기가 없습니다. Lecture 04의 "타입 검사 대신 다형성" 슬라이드와 같은 원리입니다. 그래서 새 말을 추가해도 `Board`를 고칠 필요가 없습니다.

> 예외: `find_king`과 캐슬링의 `isinstance(rook, Rook)`은 "킹/룩이라는 특정 말을 찾는" 체스 규칙 자체라서 타입 검사가 자연스럽습니다.

### 오리 타이핑 (Duck typing)

`gui.py`의 `GLYPHS.get(piece.SYMBOL, piece.SYMBOL)`은 어떤 객체든 `SYMBOL`만 있으면 그릴 수 있습니다. 모르는 말이면 글자를 그대로 그립니다.

---

## 8. 디자인 패턴과 확장 지점 (Lecture 05)

### 훅 메서드 / 템플릿 메서드

`Board._move()`가 전체 흐름(기록 → 이동 → 표시 → 훅 호출)을 정하고, 자식 클래스는 `on_move` / `on_undo`라는 정해진 지점만 채웁니다. Lecture 04 `Question.ask()`가 `check_answer()`를 부르는 구조와 같습니다.

### 팩토리 주입 (Factory)

```python
class ChessGUI:
    def __init__(self, board_factory: Callable[[], Board] = Board): ...
    def restart(self):
        self.game = Game(self.board_factory())
```

GUI는 보드를 **어떻게 만드는지** 모르고, 넘겨받은 함수를 부르기만 합니다. Lecture 05에서 말한 "injected factory function"에 해당합니다. 그래서 다른 배치의 보드도 GUI 수정 없이 쓸 수 있습니다.

```python
ChessGUI(lambda: Board([Rook, Knight, Archbishop, Queen, King, Bishop, Knight, Rook])).run()
```

### 의존성 주입 (Dependency injection)

- `Game(board)`: 바깥에서 보드를 넣어 줄 수 있습니다(테스트하기 쉬움).
- `Board(back_rank)`: 첫 줄 배치를 바깥에서 정할 수 있습니다.

### 등록 없는 자동 탐색 (`__subclasses__`)

```python
@classmethod
def promotion_options(cls) -> list[type[Piece]]:
    pending = list(Piece.__subclasses__())
    ...
```

새 말 클래스에 `PROMOTION_TARGET = True`만 쓰면 다음 세 곳에 자동으로 반영됩니다. 따로 목록에 등록할 필요가 없습니다.

- GUI 프로모션 창의 버튼
- `main.py`의 프로모션 글자(`SYMBOL`에서 가져옴)
- `Game`의 프로모션 검증

`seen` 집합으로 중복을 걸러서, 다중 상속(`class Archbishop(Bishop, Knight)`)처럼 같은 클래스에 두 경로로 도달해도 한 번만 들어갑니다(Lecture 04 다이아몬드 문제).

### 메멘토 비슷한 되돌리기 기록 (`MoveRecord`)

수를 두기 전 상태(잡힌 말, 움직였는지 여부, 이전 앙파상 칸)를 객체에 담아 두고, `_undo_move`가 그대로 복원합니다. 훅(`Pawn.on_move`)이 기록을 고칠 수도 있습니다. 앙파상에서는 `captured_pos`를 옆 칸으로 바꿉니다.

---

## 9. 파이썬 OOP 문법 요소

| 문법 | 위치 | 용도 |
|---|---|---|
| `@dataclass` | `MoveRecord` | `__init__` 자동 생성 (Lecture 05) |
| `NamedTuple` | `Position` | 불변 좌표, 딕셔너리 키로 사용 가능, `==` 비교 자동 |
| `Enum` | `Color`, `GameState` | 정해진 값만 허용 |
| Enum 안의 `@property` | `Color.opposite`, `GameState.is_over` | 값에 행동 붙이기 |
| `@property` | `has_moved`, `en_passant`, `turn`, `Pawn._direction` | 읽기 전용 / 계산된 속성 |
| `@classmethod` | `promotion_options`, `Board.is_on_board` | 객체 없이 클래스 단위로 동작 |
| `@staticmethod` | `King._castling_rook_files`, `ChessGUI.to_pixel`, `to_position` | 객체 상태가 필요 없는 계산 |
| `ABC`, `@abstractmethod` | `Piece` | 추상 클래스 |
| `__str__` | `Board`, `Game` | `print(game)`으로 보드 출력 |
| 타입 힌트 | 전 파일 | 인터페이스 문서화 (Lecture 05) |
| `from __future__ import annotations` | 전 파일 | 아직 정의되지 않은 클래스(`Board` 등)를 힌트에 사용 |
| `type[Piece]` | `promotion` 인자 | "객체"가 아니라 "클래스"를 넘긴다는 표시 |

---

## 10. 확장성 데모: Archbishop 추가 (라이브 코딩용)

**새로 쓰는 코드 (`pieces.py` 끝, `Board` 앞이나 뒤 어디든):**

```python
class Archbishop(Piece):
    SYMBOL = "A"
    PROMOTION_TARGET = True

    def pseudo_legal_moves(self, board, pos):
        return (self._sliding_moves(board, pos, Bishop.DIRECTIONS)
                + self._leaping_moves(board, pos, Knight.OFFSETS))
```

**기존 코드 수정 (`gui.py` 마지막 줄 하나):**

```python
ChessGUI(lambda: Board([Rook, Knight, Archbishop, Queen, King, Bishop, Knight, Rook])).run()
```

**아무것도 안 고쳤는데 자동으로 되는 것:**

| 기능 | 이유 |
|---|---|
| 화면에 "A"로 그려짐 | GLYPHS fallback (오리 타이핑) |
| 이동 / 잡기 | `pseudo_legal_moves` 오버라이드 (다형성) |
| 상대 킹 체크 판정 | `attacked_squares` 기본 구현 상속 |
| 자기 킹을 위험하게 하는 수 금지 | `Board._is_move_safe`가 어떤 말이든 같은 방식으로 검사 |
| 프로모션 창에 등장 | `promotion_options()` 자동 탐색 |
| `main.py`에서 `e7 e8 a` 입력 | `SYMBOL`에서 글자를 가져옴 |
| 새 게임(R) 시 같은 배치 | 팩토리 주입 |

**다중 상속 버전 (Lecture 04 연결용):**

```python
class Archbishop(Bishop, Knight):
    SYMBOL = "A"

    def pseudo_legal_moves(self, board, pos):
        return Bishop.pseudo_legal_moves(self, board, pos) + Knight.pseudo_legal_moves(self, board, pos)
```

"Archbishop은 Bishop이면서 Knight이다(is-a)"를 보여 줄 수 있습니다. `PROMOTION_TARGET`도 부모에게서 물려받습니다. 다만 이 경우 `isinstance(archbishop, Bishop)`도 `True`가 된다는 점은 알고 있어야 합니다.