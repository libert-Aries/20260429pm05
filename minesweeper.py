import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import random
import json
import os
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any


class Difficulty(Enum):
    EASY = {"rows": 9, "cols": 9, "mines": 10, "name": "简单", "base_time": 100}
    MEDIUM = {"rows": 16, "cols": 16, "mines": 40, "name": "中等", "base_time": 200}
    HARD = {"rows": 16, "cols": 30, "mines": 99, "name": "困难", "base_time": 400}


class CellState(Enum):
    HIDDEN = 0
    REVEALED = 1
    FLAGGED = 2


class GameMode(Enum):
    NORMAL = "normal"
    ENDLESS = "endless"
    PUZZLE = "puzzle"


class Cell:
    def __init__(self):
        self.is_mine = False
        self.state = CellState.HIDDEN
        self.adjacent_mines = 0


class PuzzleData:
    def __init__(
        self,
        name: str,
        difficulty: str,
        rows: int,
        cols: int,
        mines_count: int,
        mines: List[Tuple[int, int]],
        revealed: Optional[List[Tuple[int, int]]] = None,
        flagged: Optional[List[Tuple[int, int]]] = None,
        created_at: Optional[str] = None
    ):
        self.name = name
        self.difficulty = difficulty
        self.rows = rows
        self.cols = cols
        self.mines_count = mines_count
        self.mines = mines
        self.revealed = revealed if revealed else []
        self.flagged = flagged if flagged else []
        self.created_at = created_at if created_at else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "difficulty": self.difficulty,
            "rows": self.rows,
            "cols": self.cols,
            "mines_count": self.mines_count,
            "mines": self.mines,
            "revealed": self.revealed,
            "flagged": self.flagged,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PuzzleData":
        return cls(
            name=data["name"],
            difficulty=data["difficulty"],
            rows=data["rows"],
            cols=data["cols"],
            mines_count=data["mines_count"],
            mines=[tuple(m) for m in data["mines"]],
            revealed=[tuple(r) for r in data.get("revealed", [])],
            flagged=[tuple(f) for f in data.get("flagged", [])],
            created_at=data.get("created_at")
        )
    
    @classmethod
    def from_game_state(
        cls,
        name: str,
        board: List[List[Cell]],
        rows: int,
        cols: int,
        difficulty: str
    ) -> "PuzzleData":
        mines: List[Tuple[int, int]] = []
        revealed: List[Tuple[int, int]] = []
        flagged: List[Tuple[int, int]] = []
        mines_count = 0
        
        for r in range(rows):
            for c in range(cols):
                cell = board[r][c]
                if cell.is_mine:
                    mines.append((r, c))
                    mines_count += 1
                if cell.state == CellState.REVEALED:
                    revealed.append((r, c))
                elif cell.state == CellState.FLAGGED:
                    flagged.append((r, c))
        
        return cls(
            name=name,
            difficulty=difficulty,
            rows=rows,
            cols=cols,
            mines_count=mines_count,
            mines=mines,
            revealed=revealed,
            flagged=flagged
        )


class GameRecord:
    def __init__(
        self,
        difficulty: str,
        won: bool,
        time_seconds: int,
        score: int,
        timestamp: Optional[str] = None,
        game_mode: str = "normal"
    ):
        self.difficulty = difficulty
        self.won = won
        self.time_seconds = time_seconds
        self.score = score
        self.timestamp = timestamp if timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.game_mode = game_mode
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "difficulty": self.difficulty,
            "won": self.won,
            "time_seconds": self.time_seconds,
            "score": self.score,
            "timestamp": self.timestamp,
            "game_mode": self.game_mode
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameRecord":
        return cls(
            difficulty=data["difficulty"],
            won=data["won"],
            time_seconds=data["time_seconds"],
            score=data["score"],
            timestamp=data["timestamp"],
            game_mode=data.get("game_mode", "normal")
        )


class EndlessRecord:
    def __init__(
        self,
        difficulty: str,
        consecutive_wins: int,
        best_streak: int,
        total_games: int,
        total_wins: int,
        last_played: Optional[str] = None
    ):
        self.difficulty = difficulty
        self.consecutive_wins = consecutive_wins
        self.best_streak = best_streak
        self.total_games = total_games
        self.total_wins = total_wins
        self.last_played = last_played if last_played else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "difficulty": self.difficulty,
            "consecutive_wins": self.consecutive_wins,
            "best_streak": self.best_streak,
            "total_games": self.total_games,
            "total_wins": self.total_wins,
            "last_played": self.last_played
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EndlessRecord":
        return cls(
            difficulty=data["difficulty"],
            consecutive_wins=data["consecutive_wins"],
            best_streak=data["best_streak"],
            total_games=data["total_games"],
            total_wins=data["total_wins"],
            last_played=data.get("last_played")
        )


class ScoreManager:
    DATA_FILE = "minesweeper_data.json"
    PUZZLES_DIR = "puzzles"
    
    def __init__(self):
        self.records: List[GameRecord] = []
        self.high_scores: Dict[str, GameRecord] = {}
        self.endless_records: Dict[str, EndlessRecord] = {}
        self._load_data()
    
    def _get_data_path(self) -> Path:
        home = Path.home()
        app_dir = home / ".minesweeper"
        app_dir.mkdir(exist_ok=True)
        return app_dir / self.DATA_FILE
    
    def _get_puzzles_dir(self) -> Path:
        home = Path.home()
        puzzles_dir = home / ".minesweeper" / self.PUZZLES_DIR
        puzzles_dir.mkdir(exist_ok=True, parents=True)
        return puzzles_dir
    
    def _load_data(self):
        try:
            data_path = self._get_data_path()
            if data_path.exists():
                with open(data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                self.records = [GameRecord.from_dict(r) for r in data.get("records", [])]
                
                high_scores_data = data.get("high_scores", {})
                for diff, record_data in high_scores_data.items():
                    self.high_scores[diff] = GameRecord.from_dict(record_data)
                
                endless_data = data.get("endless_records", {})
                for diff, record_data in endless_data.items():
                    self.endless_records[diff] = EndlessRecord.from_dict(record_data)
        except (json.JSONDecodeError, KeyError, IOError):
            self.records = []
            self.high_scores = {}
            self.endless_records = {}
    
    def _save_data(self):
        try:
            data_path = self._get_data_path()
            data = {
                "records": [r.to_dict() for r in self.records],
                "high_scores": {k: v.to_dict() for k, v in self.high_scores.items()},
                "endless_records": {k: v.to_dict() for k, v in self.endless_records.items()}
            }
            with open(data_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"保存数据失败: {e}")
    
    def add_record(self, record: GameRecord) -> bool:
        self.records.append(record)
        
        if record.won and record.game_mode == "normal":
            diff = record.difficulty
            if diff not in self.high_scores or record.score > self.high_scores[diff].score:
                self.high_scores[diff] = record
                self._save_data()
                return True
        
        self._save_data()
        return False
    
    def get_high_score(self, difficulty: str) -> Optional[GameRecord]:
        return self.high_scores.get(difficulty)
    
    def get_all_records(self, difficulty: Optional[str] = None) -> List[GameRecord]:
        if difficulty:
            return [r for r in self.records if r.difficulty == difficulty]
        return self.records.copy()
    
    def get_records_limit(self, difficulty: Optional[str] = None, limit: int = 20) -> List[GameRecord]:
        records = self.get_all_records(difficulty)
        records.sort(key=lambda r: r.timestamp, reverse=True)
        return records[:limit]
    
    def get_endless_record(self, difficulty: str) -> EndlessRecord:
        if difficulty not in self.endless_records:
            self.endless_records[difficulty] = EndlessRecord(
                difficulty=difficulty,
                consecutive_wins=0,
                best_streak=0,
                total_games=0,
                total_wins=0
            )
        return self.endless_records[difficulty]
    
    def update_endless_win(self, difficulty: str):
        record = self.get_endless_record(difficulty)
        record.consecutive_wins += 1
        record.total_games += 1
        record.total_wins += 1
        record.last_played = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if record.consecutive_wins > record.best_streak:
            record.best_streak = record.consecutive_wins
        
        self._save_data()
    
    def update_endless_loss(self, difficulty: str):
        record = self.get_endless_record(difficulty)
        record.consecutive_wins = 0
        record.total_games += 1
        record.last_played = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._save_data()
    
    def reset_endless_streak(self, difficulty: str):
        record = self.get_endless_record(difficulty)
        record.consecutive_wins = 0
        self._save_data()
    
    def save_puzzle(self, puzzle: PuzzleData, filename: Optional[str] = None) -> Path:
        puzzles_dir = self._get_puzzles_dir()
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = "".join(c if c.isalnum() else "_" for c in puzzle.name)
            filename = f"{safe_name}_{timestamp}.json"
        
        filepath = puzzles_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(puzzle.to_dict(), f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def load_puzzle(self, filepath: Path) -> Optional[PuzzleData]:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return PuzzleData.from_dict(data)
        except (json.JSONDecodeError, KeyError, IOError):
            return None
    
    def get_saved_puzzles(self) -> List[Tuple[str, Path]]:
        puzzles_dir = self._get_puzzles_dir()
        puzzles: List[Tuple[str, Path]] = []
        
        for filepath in puzzles_dir.glob("*.json"):
            try:
                puzzle = self.load_puzzle(filepath)
                if puzzle:
                    puzzles.append((puzzle.name, filepath))
            except Exception:
                continue
        
        return puzzles
    
    def generate_random_puzzle(self, difficulty: Difficulty) -> PuzzleData:
        rows = difficulty.value["rows"]
        cols = difficulty.value["cols"]
        mines_count = difficulty.value["mines"]
        diff_name = difficulty.value["name"]
        
        mines: List[Tuple[int, int]] = []
        available_positions = [(r, c) for r in range(rows) for c in range(cols)]
        random.shuffle(available_positions)
        mines = available_positions[:mines_count]
        
        board = [[0 for _ in range(cols)] for _ in range(rows)]
        for r, c in mines:
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in mines:
                        board[nr][nc] += 1
        
        revealed: List[Tuple[int, int]] = []
        zeros = [(r, c) for r in range(rows) for c in range(cols) if board[r][c] == 0 and (r, c) not in mines]
        
        if zeros:
            start = random.choice(zeros)
            stack = [start]
            visited = set()
            
            while stack:
                r, c = stack.pop()
                if (r, c) in visited:
                    continue
                visited.add((r, c))
                revealed.append((r, c))
                
                if board[r][c] == 0:
                    for dr in range(-1, 2):
                        for dc in range(-1, 2):
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in visited:
                                stack.append((nr, nc))
        else:
            non_mine = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in mines]
            if non_mine:
                revealed = [random.choice(non_mine)]
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return PuzzleData(
            name=f"随机残局_{timestamp}",
            difficulty=diff_name,
            rows=rows,
            cols=cols,
            mines_count=mines_count,
            mines=mines,
            revealed=revealed,
            flagged=[]
        )


class MinesweeperGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("扫雷游戏")
        self.root.resizable(False, False)
        
        self.current_difficulty = Difficulty.EASY
        self.rows = 0
        self.cols = 0
        self.mines_count = 0
        self.flags_count = 0
        self.board: List[List[Cell]] = []
        self.first_click = True
        self.game_over = False
        self.start_time: Optional[datetime] = None
        self.timer_running = False
        self.elapsed_seconds = 0
        
        self.game_mode = GameMode.NORMAL
        self.current_puzzle: Optional[PuzzleData] = None
        
        self.score_manager = ScoreManager()
        
        self.create_menu()
        self.create_status_bar()
        self.new_game()
    
    def create_menu(self):
        menu_bar = tk.Menu(self.root)
        self.root.config(menu=menu_bar)
        
        game_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="游戏", menu=game_menu)
        game_menu.add_command(label="新游戏", command=self.new_game, accelerator="F2")
        self.root.bind("<F2>", lambda e: self.new_game())
        
        game_menu.add_separator()
        
        self.difficulty_var = tk.StringVar(value="简单")
        game_menu.add_radiobutton(
            label="简单 (9×9, 10雷)",
            variable=self.difficulty_var,
            value="简单",
            command=lambda: self.set_difficulty("简单")
        )
        game_menu.add_radiobutton(
            label="中等 (16×16, 40雷)",
            variable=self.difficulty_var,
            value="中等",
            command=lambda: self.set_difficulty("中等")
        )
        game_menu.add_radiobutton(
            label="困难 (16×30, 99雷)",
            variable=self.difficulty_var,
            value="困难",
            command=lambda: self.set_difficulty("困难")
        )
        
        game_menu.add_separator()
        
        puzzle_menu = tk.Menu(game_menu, tearoff=0)
        puzzle_menu.add_command(label="导入残局", command=self.import_puzzle)
        puzzle_menu.add_command(label="保存当前残局", command=self.save_current_puzzle)
        puzzle_menu.add_command(label="选择已保存残局", command=self.select_saved_puzzle)
        game_menu.add_cascade(label="残局模式", menu=puzzle_menu)
        
        endless_menu = tk.Menu(game_menu, tearoff=0)
        endless_menu.add_command(label="开始无尽模式", command=self.start_endless_mode)
        endless_menu.add_command(label="查看连胜记录", command=self.show_endless_records)
        game_menu.add_cascade(label="无尽模式", menu=endless_menu)
        
        game_menu.add_separator()
        game_menu.add_command(label="历史记录", command=self.show_history)
        game_menu.add_command(label="最高分", command=self.show_high_scores)
        
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="游戏说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_status_bar(self):
        self.status_frame = tk.Frame(self.root)
        self.status_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.mode_label = tk.Label(self.status_frame, text="模式: 普通", font=("Arial", 10), fg="blue")
        self.mode_label.pack(side=tk.LEFT, padx=5)
        
        self.mines_label = tk.Label(self.status_frame, text="剩余雷数: 0", font=("Arial", 12))
        self.mines_label.pack(side=tk.LEFT, padx=10)
        
        self.time_label = tk.Label(self.status_frame, text="时间: 0s", font=("Arial", 12))
        self.time_label.pack(side=tk.LEFT, padx=10)
        
        self.high_score_label = tk.Label(self.status_frame, text="最高分: -", font=("Arial", 10), fg="red")
        self.high_score_label.pack(side=tk.LEFT, padx=10)
        
        self.streak_label = tk.Label(self.status_frame, text="", font=("Arial", 10), fg="purple")
        self.streak_label.pack(side=tk.LEFT, padx=10)
        
        self.reset_button = tk.Button(
            self.status_frame,
            text="😊",
            font=("Arial", 14),
            width=3,
            command=self.reset_current_mode
        )
        self.reset_button.pack(side=tk.LEFT, padx=10)
        
        self.info_label = tk.Label(self.status_frame, text="左键翻开 | 右键标记", font=("Arial", 10))
        self.info_label.pack(side=tk.RIGHT, padx=10)
    
    def set_difficulty(self, level: str):
        if level == "简单":
            self.current_difficulty = Difficulty.EASY
        elif level == "中等":
            self.current_difficulty = Difficulty.MEDIUM
        else:
            self.current_difficulty = Difficulty.HARD
        
        if self.game_mode == GameMode.ENDLESS:
            self.score_manager.reset_endless_streak(self.current_difficulty.value["name"])
        
        self.game_mode = GameMode.NORMAL
        self.current_puzzle = None
        self.update_mode_display()
        self.new_game()
    
    def update_mode_display(self):
        if self.game_mode == GameMode.NORMAL:
            self.mode_label.config(text="模式: 普通", fg="blue")
            self.streak_label.config(text="")
        elif self.game_mode == GameMode.ENDLESS:
            diff_name = self.current_difficulty.value["name"]
            record = self.score_manager.get_endless_record(diff_name)
            self.mode_label.config(text="模式: 无尽", fg="purple")
            self.streak_label.config(text=f"连胜: {record.consecutive_wins} 局 (最高: {record.best_streak})")
        elif self.game_mode == GameMode.PUZZLE:
            self.mode_label.config(text=f"模式: 残局", fg="green")
            self.streak_label.config(text="")
    
    def new_game(self):
        self.stop_timer()
        
        self.rows = self.current_difficulty.value["rows"]
        self.cols = self.current_difficulty.value["cols"]
        self.mines_count = self.current_difficulty.value["mines"]
        self.flags_count = 0
        self.first_click = True
        self.game_over = False
        self.elapsed_seconds = 0
        
        self.reset_button.config(text="😊")
        self.update_mines_label()
        self.update_time_label()
        self.update_high_score_label()
        self.update_mode_display()
        
        if hasattr(self, "board_frame"):
            self.board_frame.destroy()
        
        self.board_frame = tk.Frame(self.root)
        self.board_frame.pack(padx=5, pady=5)
        
        self.init_board()
        self.create_buttons()
    
    def init_board(self):
        self.board = []
        for _ in range(self.rows):
            row = []
            for _ in range(self.cols):
                row.append(Cell())
            self.board.append(row)
    
    def create_buttons(self):
        self.buttons: List[List[tk.Button]] = []
        for r in range(self.rows):
            row_buttons = []
            for c in range(self.cols):
                btn = tk.Button(
                    self.board_frame,
                    width=2,
                    height=1,
                    font=("Arial", 10, "bold"),
                    bg="#c0c0c0",
                    relief=tk.RAISED
                )
                btn.grid(row=r, column=c, padx=1, pady=1)
                btn.bind("<Button-1>", lambda e, r=r, c=c: self.on_left_click(r, c))
                btn.bind("<Button-3>", lambda e, r=r, c=c: self.on_right_click(r, c))
                row_buttons.append(btn)
            self.buttons.append(row_buttons)
    
    def start_timer(self):
        if not self.timer_running:
            self.start_time = datetime.now()
            self.timer_running = True
            self.update_timer()
    
    def stop_timer(self):
        self.timer_running = False
    
    def update_timer(self):
        if self.timer_running:
            now = datetime.now()
            self.elapsed_seconds = int((now - self.start_time).total_seconds())
            self.update_time_label()
            self.root.after(1000, self.update_timer)
    
    def update_time_label(self):
        self.time_label.config(text=f"时间: {self.elapsed_seconds}s")
    
    def place_mines(self, first_r: int, first_c: int):
        mines_placed = 0
        safe_cells = set()
        
        for dr in range(-1, 2):
            for dc in range(-1, 2):
                nr, nc = first_r + dr, first_c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    safe_cells.add((nr, nc))
        
        while mines_placed < self.mines_count:
            r = random.randint(0, self.rows - 1)
            c = random.randint(0, self.cols - 1)
            
            if not self.board[r][c].is_mine and (r, c) not in safe_cells:
                self.board[r][c].is_mine = True
                mines_placed += 1
        
        self.calculate_adjacent_mines()
    
    def calculate_adjacent_mines(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if not self.board[r][c].is_mine:
                    count = 0
                    for dr in range(-1, 2):
                        for dc in range(-1, 2):
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                                if self.board[nr][nc].is_mine:
                                    count += 1
                    self.board[r][c].adjacent_mines = count
    
    def on_left_click(self, r: int, c: int):
        if self.game_over:
            return
        
        cell = self.board[r][c]
        
        if cell.state == CellState.FLAGGED or cell.state == CellState.REVEALED:
            return
        
        if self.first_click:
            if self.game_mode in [GameMode.NORMAL, GameMode.ENDLESS]:
                self.place_mines(r, c)
            self.first_click = False
            self.start_timer()
        
        if cell.is_mine:
            self.stop_timer()
            self.reveal_all_mines()
            self.game_over = True
            self.reset_button.config(text="😵")
            self.handle_game_end(won=False)
        else:
            self.reveal_cell(r, c)
            self.check_win()
    
    def on_right_click(self, r: int, c: int):
        if self.game_over:
            return
        
        cell = self.board[r][c]
        btn = self.buttons[r][c]
        
        if cell.state == CellState.REVEALED:
            return
        
        if cell.state == CellState.HIDDEN:
            cell.state = CellState.FLAGGED
            self.flags_count += 1
            btn.config(text="🚩", bg="#ffcccc")
        else:
            cell.state = CellState.HIDDEN
            self.flags_count -= 1
            btn.config(text="", bg="#c0c0c0")
        
        self.update_mines_label()
    
    def reveal_cell(self, r: int, c: int):
        cell = self.board[r][c]
        btn = self.buttons[r][c]
        
        if cell.state == CellState.REVEALED or cell.state == CellState.FLAGGED:
            return
        
        cell.state = CellState.REVEALED
        btn.config(relief=tk.SUNKEN, bg="#e0e0e0")
        
        if cell.adjacent_mines > 0:
            colors = {
                1: "blue",
                2: "green",
                3: "red",
                4: "darkblue",
                5: "darkred",
                6: "teal",
                7: "black",
                8: "gray"
            }
            btn.config(text=str(cell.adjacent_mines), fg=colors.get(cell.adjacent_mines, "black"))
        else:
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        self.reveal_cell(nr, nc)
    
    def reveal_all_mines(self):
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.board[r][c]
                btn = self.buttons[r][c]
                if cell.is_mine:
                    if cell.state == CellState.FLAGGED:
                        btn.config(text="✓", bg="#90ee90")
                    else:
                        btn.config(text="💣", bg="#ff6666", relief=tk.SUNKEN)
                elif cell.state == CellState.FLAGGED:
                    btn.config(text="❌", bg="#ffcccc")
    
    def check_win(self):
        revealed_count = 0
        total_cells = self.rows * self.cols
        
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.board[r][c]
                if cell.state == CellState.REVEALED:
                    revealed_count += 1
        
        if revealed_count == total_cells - self.mines_count:
            self.stop_timer()
            self.game_over = True
            self.reset_button.config(text="😎")
            self.handle_game_end(won=True)
    
    def handle_game_end(self, won: bool):
        score = self.calculate_score() if won else 0
        diff_name = self.current_difficulty.value["name"]
        
        if self.game_mode == GameMode.ENDLESS:
            if won:
                self.score_manager.update_endless_win(diff_name)
            else:
                self.score_manager.update_endless_loss(diff_name)
            self.update_mode_display()
        
        record = GameRecord(
            difficulty=diff_name,
            won=won,
            time_seconds=self.elapsed_seconds,
            score=score,
            game_mode=self.game_mode.value
        )
        is_new_high = self.score_manager.add_record(record)
        self.update_high_score_label()
        
        if won:
            if self.game_mode == GameMode.ENDLESS:
                endless_record = self.score_manager.get_endless_record(diff_name)
                if is_new_high:
                    messagebox.showinfo(
                        "恭喜！新纪录！",
                        f"无尽模式 - 第 {endless_record.consecutive_wins} 局胜利！\n\n"
                        f"用时: {self.elapsed_seconds}秒\n"
                        f"得分: {score}分\n"
                        f"当前连胜: {endless_record.consecutive_wins} 局\n"
                        f"最高连胜: {endless_record.best_streak} 局\n\n"
                        f"🎉 新的最高分！"
                    )
                else:
                    high_score = self.score_manager.get_high_score(diff_name)
                    high_score_text = f"\n普通模式最高分: {high_score.score}分" if high_score else ""
                    messagebox.showinfo(
                        "恭喜！",
                        f"无尽模式 - 第 {endless_record.consecutive_wins} 局胜利！\n\n"
                        f"用时: {self.elapsed_seconds}秒\n"
                        f"得分: {score}分\n"
                        f"当前连胜: {endless_record.consecutive_wins} 局\n"
                        f"最高连胜: {endless_record.best_streak} 局{high_score_text}"
                    )
                
                if messagebox.askyesno("继续挑战", "是否继续挑战下一局？"):
                    self.next_endless_round()
            else:
                if is_new_high:
                    messagebox.showinfo(
                        "恭喜！新纪录！",
                        f"你赢了！\n\n用时: {self.elapsed_seconds}秒\n得分: {score}分\n\n🎉 新的最高分！"
                    )
                else:
                    high_score = self.score_manager.get_high_score(diff_name)
                    high_score_text = f"\n最高分: {high_score.score}分 (用时 {high_score.time_seconds}秒)" if high_score else ""
                    messagebox.showinfo(
                        "恭喜！",
                        f"你赢了！所有非雷格子已全部翻开！\n\n用时: {self.elapsed_seconds}秒\n得分: {score}分{high_score_text}"
                    )
        else:
            if self.game_mode == GameMode.ENDLESS:
                endless_record = self.score_manager.get_endless_record(diff_name)
                messagebox.showinfo(
                    "游戏结束",
                    f"你踩到雷了！游戏失败！\n\n"
                    f"连胜中断在第 {endless_record.consecutive_wins + 1} 局\n"
                    f"最高连胜: {endless_record.best_streak} 局"
                )
            else:
                messagebox.showinfo("游戏结束", "你踩到雷了！游戏失败！")
    
    def reset_current_mode(self):
        if self.game_mode == GameMode.ENDLESS:
            if messagebox.askyesno("确认", "重置当前连胜吗？这将重新开始无尽模式。"):
                self.score_manager.reset_endless_streak(self.current_difficulty.value["name"])
                self.start_endless_mode()
            else:
                self.new_game()
        else:
            self.new_game()
    
    def calculate_score(self) -> int:
        base_time = self.current_difficulty.value["base_time"]
        mines = self.current_difficulty.value["mines"]
        
        if self.elapsed_seconds <= 0:
            return 0
        
        time_factor = max(0, base_time - self.elapsed_seconds)
        score = int(mines * 100 + time_factor * 10)
        
        return max(100, score)
    
    def update_mines_label(self):
        remaining = self.mines_count - self.flags_count
        self.mines_label.config(text=f"剩余雷数: {remaining}")
    
    def update_high_score_label(self):
        diff_name = self.current_difficulty.value["name"]
        high_score = self.score_manager.get_high_score(diff_name)
        if high_score:
            self.high_score_label.config(text=f"最高分: {high_score.score}分")
        else:
            self.high_score_label.config(text="最高分: -")
    
    def import_puzzle(self):
        file_path = filedialog.askopenfilename(
            title="选择残局文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        if not file_path:
            return
        
        puzzle = self.score_manager.load_puzzle(Path(file_path))
        if puzzle:
            self.load_puzzle_game(puzzle)
        else:
            messagebox.showerror("错误", "无法加载残局文件，格式可能不正确。")
    
    def save_current_puzzle(self):
        if self.first_click and not self.current_puzzle:
            messagebox.showwarning("警告", "当前游戏尚未开始，无法保存残局。")
            return
        
        name = tk.simpledialog.askstring("保存残局", "请输入残局名称:")
        if not name:
            return
        
        puzzle = PuzzleData.from_game_state(
            name=name,
            board=self.board,
            rows=self.rows,
            cols=self.cols,
            difficulty=self.current_difficulty.value["name"]
        )
        
        try:
            filepath = self.score_manager.save_puzzle(puzzle)
            messagebox.showinfo("成功", f"残局已保存到:\n{filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {e}")
    
    def select_saved_puzzle(self):
        puzzles = self.score_manager.get_saved_puzzles()
        
        if not puzzles:
            messagebox.showinfo("提示", "没有保存的残局。先玩一局并保存吧！")
            return
        
        SelectPuzzleWindow(self.root, self.score_manager, self.load_puzzle_game)
    
    def load_puzzle_game(self, puzzle: PuzzleData):
        self.game_mode = GameMode.PUZZLE
        self.current_puzzle = puzzle
        
        for diff in Difficulty:
            if diff.value["name"] == puzzle.difficulty:
                self.current_difficulty = diff
                self.difficulty_var.set(puzzle.difficulty)
                break
        
        self.stop_timer()
        
        self.rows = puzzle.rows
        self.cols = puzzle.cols
        self.mines_count = puzzle.mines_count
        self.flags_count = 0
        self.first_click = False
        self.game_over = False
        self.elapsed_seconds = 0
        
        self.reset_button.config(text="😊")
        
        if hasattr(self, "board_frame"):
            self.board_frame.destroy()
        
        self.board_frame = tk.Frame(self.root)
        self.board_frame.pack(padx=5, pady=5)
        
        self.init_board()
        
        for r, c in puzzle.mines:
            self.board[r][c].is_mine = True
        
        self.calculate_adjacent_mines()
        
        for r, c in puzzle.revealed:
            self.board[r][c].state = CellState.REVEALED
        
        for r, c in puzzle.flagged:
            self.board[r][c].state = CellState.FLAGGED
            self.flags_count += 1
        
        self.create_buttons()
        self.apply_puzzle_state()
        
        self.update_mines_label()
        self.update_time_label()
        self.update_high_score_label()
        self.update_mode_display()
        
        self.start_timer()
    
    def apply_puzzle_state(self):
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.board[r][c]
                btn = self.buttons[r][c]
                
                if cell.state == CellState.REVEALED:
                    btn.config(relief=tk.SUNKEN, bg="#e0e0e0")
                    if cell.adjacent_mines > 0:
                        colors = {1: "blue", 2: "green", 3: "red", 4: "darkblue", 5: "darkred", 6: "teal", 7: "black", 8: "gray"}
                        btn.config(text=str(cell.adjacent_mines), fg=colors.get(cell.adjacent_mines, "black"))
                elif cell.state == CellState.FLAGGED:
                    btn.config(text="🚩", bg="#ffcccc")
    
    def start_endless_mode(self):
        self.game_mode = GameMode.ENDLESS
        self.current_puzzle = None
        
        diff_name = self.current_difficulty.value["name"]
        self.score_manager.reset_endless_streak(diff_name)
        
        self.start_next_endless_puzzle()
    
    def start_next_endless_puzzle(self):
        puzzle = self.score_manager.generate_random_puzzle(self.current_difficulty)
        self.load_puzzle_game(puzzle)
        self.game_mode = GameMode.ENDLESS
        self.update_mode_display()
    
    def next_endless_round(self):
        self.start_next_endless_puzzle()
    
    def show_history(self):
        HistoryWindow(self.root, self.score_manager)
    
    def show_high_scores(self):
        HighScoreWindow(self.root, self.score_manager)
    
    def show_endless_records(self):
        EndlessRecordsWindow(self.root, self.score_manager)
    
    def show_help(self):
        help_text = """
扫雷游戏说明

操作说明:
  - 左键点击: 翻开格子
  - 右键点击: 插旗标记/取消标记
  - 表情按钮: 重新开始游戏
  - F2键: 快速重新开始

游戏规则:
  1. 找出所有非雷格子即可获胜
  2. 点开雷则游戏结束
  3. 数字表示周围8个格子中的雷数
  4. 空白区域会自动翻开

游戏模式:
  - 普通模式: 正常游戏，记录最高分
  - 残局模式: 导入/保存/挑战自定义残局
  - 无尽模式: 连续随机残局挑战，记录连胜

计分规则:
  分数 = 雷数 × 100 + (基准时间 - 实际用时) × 10
  用时越短，分数越高！

难度说明:
  - 简单: 9×9, 10颗雷, 基准时间100秒
  - 中等: 16×16, 40颗雷, 基准时间200秒
  - 困难: 16×30, 99颗雷, 基准时间400秒
        """
        messagebox.showinfo("游戏说明", help_text.strip())
    
    def show_about(self):
        messagebox.showinfo(
            "关于",
            "扫雷游戏\n\n版本: 2.0\n\n功能特性:\n"
            "- 三种难度选择\n"
            "- 游戏计时与计分\n"
            "- 本地存储游戏记录\n"
            "- 最高分记录与挑战\n"
            "- 残局模式（导入/保存/挑战）\n"
            "- 无尽模式（连胜挑战）"
        )


class SelectPuzzleWindow:
    def __init__(self, parent: tk.Tk, score_manager: ScoreManager, load_callback):
        self.score_manager = score_manager
        self.load_callback = load_callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("选择残局")
        self.window.geometry("500x350")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        title_label = tk.Label(self.window, text="选择保存的残局", font=("Arial", 14, "bold"))
        title_label.pack(pady=10)
        
        columns = ("name", "difficulty", "created_at")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=12)
        
        self.tree.heading("name", text="残局名称")
        self.tree.heading("difficulty", text="难度")
        self.tree.heading("created_at", text="创建时间")
        
        self.tree.column("name", width=200, anchor="w")
        self.tree.column("difficulty", width=80, anchor="center")
        self.tree.column("created_at", width=150, anchor="center")
        
        scrollbar = ttk.Scrollbar(self.window, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
        
        puzzles = self.score_manager.get_saved_puzzles()
        self.puzzle_map: Dict[str, Path] = {}
        
        for name, filepath in puzzles:
            puzzle = self.score_manager.load_puzzle(filepath)
            if puzzle:
                item_id = self.tree.insert("", tk.END, values=(puzzle.name, puzzle.difficulty, puzzle.created_at))
                self.puzzle_map[item_id] = filepath
        
        self.tree.bind("<Double-1>", lambda e: self.on_double_click())
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(
            btn_frame,
            text="加载选中",
            command=self.load_selected,
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="删除选中",
            command=self.delete_selected,
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="关闭",
            command=self.window.destroy,
            width=15
        ).pack(side=tk.RIGHT, padx=5)
    
    def on_double_click(self):
        self.load_selected()
    
    def load_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一个残局。")
            return
        
        item_id = selected[0]
        if item_id in self.puzzle_map:
            puzzle = self.score_manager.load_puzzle(self.puzzle_map[item_id])
            if puzzle:
                self.load_callback(puzzle)
                self.window.destroy()
    
    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一个残局。")
            return
        
        if messagebox.askyesno("确认", "确定要删除选中的残局吗？"):
            item_id = selected[0]
            if item_id in self.puzzle_map:
                try:
                    self.puzzle_map[item_id].unlink()
                    self.tree.delete(item_id)
                    del self.puzzle_map[item_id]
                except Exception as e:
                    messagebox.showerror("错误", f"删除失败: {e}")


class HistoryWindow:
    def __init__(self, parent: tk.Tk, score_manager: ScoreManager):
        self.score_manager = score_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("历史记录")
        self.window.geometry("650x400")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        filter_frame = tk.Frame(self.window)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(filter_frame, text="筛选难度:", font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        
        self.filter_var = tk.StringVar(value="全部")
        filter_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_var,
            values=["全部", "简单", "中等", "困难"],
            state="readonly",
            width=10
        )
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_list())
        
        tk.Label(filter_frame, text="筛选模式:", font=("Arial", 10)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.mode_filter_var = tk.StringVar(value="全部")
        mode_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.mode_filter_var,
            values=["全部", "普通", "无尽", "残局"],
            state="readonly",
            width=10
        )
        mode_combo.pack(side=tk.LEFT, padx=5)
        mode_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_list())
        
        columns = ("timestamp", "difficulty", "mode", "result", "time", "score")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)
        
        self.tree.heading("timestamp", text="时间")
        self.tree.heading("difficulty", text="难度")
        self.tree.heading("mode", text="模式")
        self.tree.heading("result", text="结果")
        self.tree.heading("time", text="用时(秒)")
        self.tree.heading("score", text="得分")
        
        self.tree.column("timestamp", width=140, anchor="center")
        self.tree.column("difficulty", width=60, anchor="center")
        self.tree.column("mode", width=60, anchor="center")
        self.tree.column("result", width=60, anchor="center")
        self.tree.column("time", width=80, anchor="center")
        self.tree.column("score", width=80, anchor="center")
        
        scrollbar = ttk.Scrollbar(self.window, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(
            btn_frame,
            text="清空历史",
            command=self.clear_history,
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="关闭",
            command=self.window.destroy,
            width=15
        ).pack(side=tk.RIGHT, padx=5)
        
        self.refresh_list()
    
    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        filter_diff = self.filter_var.get()
        filter_mode = self.mode_filter_var.get()
        
        mode_map = {"普通": "normal", "无尽": "endless", "残局": "puzzle"}
        
        records = self.score_manager.get_records_limit(limit=100)
        
        if filter_diff != "全部":
            records = [r for r in records if r.difficulty == filter_diff]
        
        if filter_mode != "全部":
            mode_value = mode_map.get(filter_mode, filter_mode)
            records = [r for r in records if r.game_mode == mode_value]
        
        for record in records:
            result = "胜利" if record.won else "失败"
            mode_display = {"normal": "普通", "endless": "无尽", "puzzle": "残局"}.get(record.game_mode, "普通")
            self.tree.insert("", tk.END, values=(
                record.timestamp,
                record.difficulty,
                mode_display,
                result,
                record.time_seconds,
                record.score if record.won else "-"
            ))
    
    def clear_history(self):
        if messagebox.askyesno("确认", "确定要清空所有历史记录吗？"):
            self.score_manager.records = []
            self.score_manager._save_data()
            self.refresh_list()


class HighScoreWindow:
    def __init__(self, parent: tk.Tk, score_manager: ScoreManager):
        self.score_manager = score_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("最高分")
        self.window.geometry("400x280")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        title_label = tk.Label(
            self.window,
            text="🏆 普通模式最高分 🏆",
            font=("Arial", 16, "bold"),
            fg="gold"
        )
        title_label.pack(pady=15)
        
        hint_label = tk.Label(
            self.window,
            text="（仅普通模式记录最高分，无尽模式记录连胜）",
            font=("Arial", 9),
            fg="gray"
        )
        hint_label.pack(pady=(0, 10))
        
        difficulties = ["简单", "中等", "困难"]
        
        for i, diff in enumerate(difficulties):
            frame = tk.Frame(self.window, bg="#f0f0f0", relief=tk.GROOVE, bd=2)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            tk.Label(
                frame,
                text=f"{diff}:",
                font=("Arial", 12, "bold"),
                bg="#f0f0f0",
                width=8
            ).pack(side=tk.LEFT, padx=10, pady=10)
            
            high_score = self.score_manager.get_high_score(diff)
            if high_score:
                text = f"{high_score.score}分 (用时 {high_score.time_seconds}秒)"
                color = "blue"
            else:
                text = "暂无记录"
                color = "gray"
            
            tk.Label(
                frame,
                text=text,
                font=("Arial", 12),
                bg="#f0f0f0",
                fg=color
            ).pack(side=tk.LEFT, padx=10, pady=10)
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=15)
        
        tk.Button(
            btn_frame,
            text="关闭",
            command=self.window.destroy,
            width=15
        ).pack()


class EndlessRecordsWindow:
    def __init__(self, parent: tk.Tk, score_manager: ScoreManager):
        self.score_manager = score_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("连胜记录")
        self.window.geometry("450x320")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        title_label = tk.Label(
            self.window,
            text="🔥 无尽模式连胜记录 🔥",
            font=("Arial", 16, "bold"),
            fg="purple"
        )
        title_label.pack(pady=15)
        
        difficulties = ["简单", "中等", "困难"]
        
        for diff in difficulties:
            record = self.score_manager.get_endless_record(diff)
            
            frame = tk.Frame(self.window, bg="#f5f0ff", relief=tk.GROOVE, bd=2)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            header_frame = tk.Frame(frame, bg="#f5f0ff")
            header_frame.pack(fill=tk.X, padx=10, pady=5)
            
            tk.Label(
                header_frame,
                text=f"{diff}模式",
                font=("Arial", 12, "bold"),
                bg="#f5f0ff",
                fg="purple"
            ).pack(side=tk.LEFT, padx=5)
            
            if record.total_games > 0:
                win_rate = (record.total_wins / record.total_games) * 100
                tk.Label(
                    header_frame,
                    text=f"胜率: {win_rate:.1f}%",
                    font=("Arial", 9),
                    bg="#f5f0ff",
                    fg="gray"
                ).pack(side=tk.RIGHT, padx=5)
            
            stats_frame = tk.Frame(frame, bg="#f5f0ff")
            stats_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
            
            stats = [
                ("当前连胜", f"{record.consecutive_wins} 局", "red"),
                ("最高连胜", f"{record.best_streak} 局", "purple"),
                ("总场次", f"{record.total_games} 局", "gray"),
                ("胜利场次", f"{record.total_wins} 局", "green")
            ]
            
            for i, (label, value, color) in enumerate(stats):
                stat_frame = tk.Frame(stats_frame, bg="#f5f0ff")
                stat_frame.pack(side=tk.LEFT, expand=True, fill=tk.X)
                
                tk.Label(
                    stat_frame,
                    text=label,
                    font=("Arial", 9),
                    bg="#f5f0ff",
                    fg="gray"
                ).pack()
                
                tk.Label(
                    stat_frame,
                    text=value,
                    font=("Arial", 11, "bold"),
                    bg="#f5f0ff",
                    fg=color
                ).pack()
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=15)
        
        tk.Button(
            btn_frame,
            text="关闭",
            command=self.window.destroy,
            width=15
        ).pack()


def main():
    root = tk.Tk()
    game = MinesweeperGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
