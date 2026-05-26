"""
=============================================================================
 N-Queens Intelligent Agent  —  DFS + Backtracking with Tkinter Visualisation
=============================================================================

PEAS specification
------------------
Performance Measure : Place N non-attacking queens on an NxN board
                      (and optionally enumerate ALL solutions).
Environment         : NxN chessboard — discrete, deterministic, fully
                      observable, static, single-agent.
Actuators           : place_queen(row, col), remove_queen()  [backtrack]
Sensors             : Current partial board state.

Search formulation
------------------
State Representation : list `state` where  state[r] = column of queen on row r.
                       len(state) = next row to be filled.
Initial State        : [] (empty board)
Goal Test            : len(state) == N
Successor Function   : For row = len(state), try each column 0..N-1 that
                       passes the safety constraints.
Constraint Check     : No two queens share a column or a diagonal.
Search Strategy      : Depth-First Search with chronological backtracking.

Run:
    python n_queens_agent.py
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import time
import sys

# ---- Cross-platform font selection ----------------------------------
if sys.platform == "darwin":
    _FONT     = "Helvetica Neue"
    _FONT_B   = "Helvetica Neue"
    _GLYPH    = "Apple Symbols"
else:
    _FONT     = "Segoe UI"
    _FONT_B   = "Segoe UI Semibold"
    _GLYPH    = "Segoe UI Symbol"

# Shadow colour for queen glyph (no alpha — macOS Tk can't handle it)
_SHADOW_COLOR = "#555555"


# =====================================================================
#  1.  AGENT / SOLVER  (pure logic — GUI-agnostic, callback-driven)
# =====================================================================
class NQueensAgent:
    """
    Goal-Based Agent that solves N-Queens with DFS + Backtracking.

    The agent exposes its progress through an `on_event` callback so any
    front-end (GUI, console, logger) can observe the search in real time
    without the solver itself knowing about the UI.
    """

    # Event kinds emitted via on_event:
    #   "try"      — about to evaluate (row, col)
    #   "conflict" — (row, col) violates a constraint
    #   "place"    — queen successfully placed at (row, col)
    #   "remove"   — backtrack: queen at (row, col) is being removed
    #   "solution" — all N queens placed; state is a complete solution

    def __init__(self, n, on_event=None, stop_event=None):
        self.n = n
        # ---- STATE REPRESENTATION -------------------------------------
        # state[r] = column of the queen in row r.
        # len(state) is the row index to be filled next.
        self.state = []

        self.on_event = on_event or (lambda *a, **k: None)
        self.stop_event = stop_event

        # ---- Telemetry the GUI reads ---------------------------------
        self.explored_states = 0     # total nodes generated
        self.backtracks      = 0     # number of remove actions
        self.max_depth       = 0     # deepest recursion reached so far
        self.solutions_found = 0
        self.solutions       = []
        self.progress        = 0.0   # heuristic search-tree progress [0,1]

    # -----------------------------------------------------------------
    # CONSTRAINT CHECK
    # -----------------------------------------------------------------
    def is_safe(self, row, col):
        """Return True if placing a queen at (row, col) violates no
        constraints. A queen is safe iff it shares neither column nor
        diagonal with any previously placed queen."""
        for r, c in enumerate(self.state):
            if c == col:                          # same column
                return False
            if abs(r - row) == abs(c - col):      # same diagonal
                return False
        return True

    # -----------------------------------------------------------------
    # GOAL TEST
    # -----------------------------------------------------------------
    def is_goal(self):
        return len(self.state) == self.n

    # -----------------------------------------------------------------
    # SEARCH DRIVER  —  DFS + Backtracking
    # -----------------------------------------------------------------
    def solve(self, find_all=False):
        """Run DFS with backtracking.  Returns True iff at least one
        solution was found."""
        self._dfs(0, find_all)
        return self.solutions_found > 0

    def _dfs(self, row, find_all):
        # Cooperative cancellation from the GUI thread.
        if self.stop_event is not None and self.stop_event.is_set():
            return True

        if row > self.max_depth:
            self.max_depth = row

        # ---- GOAL TEST -------------------------------------------------
        if row == self.n:
            self.solutions_found += 1
            self.solutions.append(list(self.state))
            self._emit("solution", row=row - 1, col=-1, depth=row)
            # Stop after first unless searching for all
            return not find_all

        # ---- SUCCESSOR GENERATION -------------------------------------
        for col in range(self.n):
            if self.stop_event is not None and self.stop_event.is_set():
                return True

            self.explored_states += 1
            self._update_progress(row, col)
            self._emit("try", row=row, col=col, depth=row)

            if self.is_safe(row, col):
                # ACTION: place
                self.state.append(col)
                self._emit("place", row=row, col=col, depth=row + 1)

                if self._dfs(row + 1, find_all):
                    return True

                # ACTION: backtrack (remove queen)
                self.state.pop()
                self.backtracks += 1
                self._emit("remove", row=row, col=col, depth=row)
            else:
                self._emit("conflict", row=row, col=col, depth=row)

        return False

    # -----------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------
    def _emit(self, kind, row=-1, col=-1, depth=0):
        self.on_event(kind, row=row, col=col,
                      state=list(self.state),
                      depth=depth, progress=self.progress)

    def _update_progress(self, row, col):
        """Lightweight progress estimate based on how far the DFS frontier
        has advanced through the first two rows.  Good enough for a UI bar."""
        if row == 0:
            self.progress = col / self.n
        elif row == 1 and self.state:
            self.progress = (self.state[0] + (col + 1) / self.n) / self.n


# =====================================================================
#  2.  VISUALISATION CONSTANTS / UTILITIES
# =====================================================================
QUEEN_GLYPH = "\u265B"          #   Unicode black-chess-queen


def blend(c1, c2, t):
    """Linearly interpolate between two hex colours; t in [0, 1]."""
    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    a, b = rgb(c1), rgb(c2)
    m = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return "#{:02x}{:02x}{:02x}".format(*m)


# =====================================================================
#  3.  GUI APPLICATION
# =====================================================================
class NQueensGUI:
    # ---------------------- Theme palette ----------------------------
    BG          = "#0e0e16"
    PANEL       = "#181826"
    PANEL_HL    = "#222236"
    PANEL_HOVER = "#2c2c44"
    BORDER      = "#33334a"
    TEXT        = "#f1f1f7"
    SUBTEXT     = "#9090b3"
    MUTED       = "#5a5a78"

    ACCENT      = "#7c5cff"
    ACCENT_DARK = "#5e3eef"
    SUCCESS     = "#06d6a0"
    DANGER      = "#ef476f"
    WARN        = "#ffd166"
    GOLD        = "#ffbe0b"

    # Board colours
    LIGHT_SQ    = "#ead9b8"
    DARK_SQ     = "#a07c4f"
    HL_TRY      = "#ffe066"
    HL_PLACED   = "#3ddc97"
    HL_CONFLICT = "#ff5d7a"
    HL_SOLUTION = "#ffd60a"
    QUEEN_DARK  = "#15151f"
    QUEEN_GOLD  = "#0a0a14"

    BOARD_PX     = 520
    MIN_N, MAX_N = 4, 12
    
    # ----------------------------------------------------------------
    def __init__(self, root):
        self.root = root
        root.title("N-Queens • Intelligent Agent")
        root.configure(bg=self.BG)
        root.geometry("1200x780")
        root.minsize(1100, 720)

        # ---- mirror of solver state held by the UI thread ----------
        self.n            = 8
        self.queens       = []         # current queen positions
        self.current_try  = None       # (row, col) being evaluated
        self.flash        = None       # ("placed"|"conflict", row, col)
        self.solved       = False
        self.depth        = 0

        # ---- worker / cross-thread channels ------------------------
        self.agent        = None
        self.worker       = None
        self.stop_event   = threading.Event()
        self.event_queue  = queue.Queue()

        # ---- animation / timer state ------------------------------
        self.delay_ms     = 120
        self.running      = False
        self.start_time   = None
        self.elapsed      = 0.0
        self.timer_job    = None

        # ---- build UI ---------------------------------------------
        self._setup_styles()
        self._build_ui()
        self._draw_board()

        self.root.after(15, self._pump_events)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # =================================================================
    #  Styling helpers
    # =================================================================
    def _setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Modern.Horizontal.TScale",
                        background=self.PANEL,
                        troughcolor=self.PANEL_HL,
                        sliderthickness=18)
        style.configure("Modern.Horizontal.TProgressbar",
                        background=self.ACCENT,
                        troughcolor=self.PANEL_HL,
                        bordercolor=self.PANEL,
                        lightcolor=self.ACCENT,
                        darkcolor=self.ACCENT_DARK,
                        thickness=14)

    def _btn(self, parent, text, command, kind="primary"):
        palette = {
            "primary":  (self.ACCENT,   "white",     self.ACCENT_DARK),
            "danger":   (self.DANGER,   "white",     "#c43a5d"),
            "neutral":  (self.PANEL_HL, self.TEXT,   self.PANEL_HOVER),
        }
        bg, fg, hover = palette[kind]
        b = tk.Button(parent, text=text, command=command,
                      bg=bg, fg=fg,
                      activebackground=hover, activeforeground=fg,
                      bd=0, relief="flat",
                      font=(_FONT, 11, "bold"),
                      padx=16, pady=10, cursor="hand2",
                      disabledforeground="#5a5a72")
        b._normal_bg = bg
        b._hover_bg  = hover

        def on_enter(_e):
            if str(b["state"]) == "normal":
                b.configure(bg=hover)

        def on_leave(_e):
            if str(b["state"]) == "normal":
                b.configure(bg=bg)

        b.bind("<Enter>", on_enter)
        b.bind("<Leave>", on_leave)
        return b

    # =================================================================
    #  Layout
    # =================================================================
    def _build_ui(self):
        # ---- Header ----
        header = tk.Frame(self.root, bg=self.BG)
        header.pack(fill="x", padx=24, pady=(20, 4))
        tk.Label(header, text="♛  N-Queens Intelligent Agent",
                 bg=self.BG, fg=self.TEXT,
                 font=(_FONT_B, 22)).pack(side="left")
        tk.Label(header,
                 text="   Goal-Based Agent  •  DFS + Backtracking",
                 bg=self.BG, fg=self.SUBTEXT,
                 font=(_FONT, 11)).pack(side="left", pady=(10, 0))

        # ---- Body ----
        body = tk.Frame(self.root, bg=self.BG)
        body.pack(fill="both", expand=True, padx=24, pady=(8, 8))
        body.grid_columnconfigure(0, weight=0, minsize=270)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, weight=0, minsize=300)
        body.grid_rowconfigure(0, weight=1)

        self._build_controls(body)
        self._build_board(body)
        self._build_stats(body)

        # ---- Status bar ----
        self.status_var = tk.StringVar(value="Ready — choose N and press Start.")
        bar = tk.Frame(self.root, bg=self.PANEL)
        bar.pack(side="bottom", fill="x")
        tk.Label(bar, textvariable=self.status_var, bg=self.PANEL,
                 fg=self.SUBTEXT, font=(_FONT, 10),
                 anchor="w").pack(side="left", padx=18, pady=8,
                                  fill="x", expand=True)

    # ---- Controls panel ---------------------------------------------
    def _build_controls(self, parent):
        panel = tk.Frame(parent, bg=self.PANEL)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        inner = tk.Frame(panel, bg=self.PANEL)
        inner.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(inner, text="CONTROLS", bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 9, "bold")).pack(anchor="w",
                                                    pady=(0, 12))

        # N value
        tk.Label(inner, text="Board Size  (N)",
                 bg=self.PANEL, fg=self.TEXT,
                 font=(_FONT, 10, "bold")).pack(anchor="w")

        n_holder = tk.Frame(inner, bg=self.PANEL_HL)
        n_holder.pack(fill="x", pady=(6, 16))
        self.n_var = tk.IntVar(value=8)
        self.n_spin = tk.Spinbox(n_holder, from_=self.MIN_N, to=self.MAX_N,
                                 textvariable=self.n_var,
                                 bg=self.PANEL_HL, fg=self.TEXT,
                                 buttonbackground=self.PANEL_HL,
                                 readonlybackground=self.PANEL_HL,
                                 highlightthickness=0, relief="flat", bd=0,
                                 font=(_FONT_B, 14),
                                 justify="center",
                                 insertbackground=self.TEXT, width=6)
        self.n_spin.pack(fill="x", padx=14, pady=10)

        # Speed
        sf = tk.Frame(inner, bg=self.PANEL)
        sf.pack(fill="x")
        tk.Label(sf, text="Animation Speed", bg=self.PANEL, fg=self.TEXT,
                 font=(_FONT, 10, "bold")).pack(side="left")
        self.speed_label_var = tk.StringVar(value="120 ms / step")
        tk.Label(sf, textvariable=self.speed_label_var,
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 9)).pack(side="right")

        self.speed_var = tk.IntVar(value=120)
        speed = ttk.Scale(inner, from_=1, to=500, orient="horizontal",
                          variable=self.speed_var,
                          style="Modern.Horizontal.TScale",
                          command=self._on_speed_change)
        speed.pack(fill="x", pady=(6, 18))

        # Toggles
        self.instant_var  = tk.BooleanVar(value=False)
        self.find_all_var = tk.BooleanVar(value=False)
        self._make_check(inner, "Instant solve (skip animation)",
                         self.instant_var)
        self._make_check(inner, "Find all solutions",
                         self.find_all_var)

        # Buttons
        btns = tk.Frame(inner, bg=self.PANEL)
        btns.pack(fill="x", pady=(20, 0))
        self.start_btn = self._btn(btns, "▶  Start", self._on_start, "primary")
        self.start_btn.pack(fill="x", pady=(0, 8))
        self.stop_btn  = self._btn(btns, "■  Stop",  self._on_stop,  "danger")
        self.stop_btn.pack(fill="x", pady=(0, 8))
        self.reset_btn = self._btn(btns, "↺  Reset", self._on_reset, "neutral")
        self.reset_btn.pack(fill="x")

        # Footer note
        tk.Label(inner,
                 text="Tip: enable Instant solve\nwhen N ≥ 10 or when\n"
                      "searching for all solutions.",
                 bg=self.PANEL, fg=self.MUTED,
                 font=(_FONT, 9), justify="left").pack(
            anchor="w", pady=(20, 0))

        self._update_buttons()

    def _make_check(self, parent, text, var):
        f = tk.Frame(parent, bg=self.PANEL)
        f.pack(fill="x", pady=3)
        cb = tk.Checkbutton(f, text=text, variable=var,
                            bg=self.PANEL, fg=self.TEXT,
                            activebackground=self.PANEL,
                            activeforeground=self.TEXT,
                            selectcolor=self.PANEL_HL,
                            font=(_FONT, 10),
                            bd=0, relief="flat", anchor="w")
        cb.pack(fill="x")
        return cb

    # ---- Board panel ------------------------------------------------
    def _build_board(self, parent):
        wrap = tk.Frame(parent, bg=self.BG)
        wrap.grid(row=0, column=1, sticky="nsew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)

        center = tk.Frame(wrap, bg=self.PANEL)
        center.grid(row=0, column=0, sticky="nsew")
        center.grid_rowconfigure(0, weight=1)
        center.grid_columnconfigure(0, weight=1)

        holder = tk.Frame(center, bg=self.PANEL)
        holder.grid(row=0, column=0)

        self.canvas = tk.Canvas(holder,
                                width=self.BOARD_PX + 40,
                                height=self.BOARD_PX + 40,
                                bg=self.PANEL,
                                highlightthickness=0, bd=0)
        self.canvas.grid(row=0, column=0, padx=24, pady=24)

        self.row_indicator_var = tk.StringVar(
            value="Trying row —, column —")
        tk.Label(holder, textvariable=self.row_indicator_var,
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 11)).grid(row=1, column=0, pady=(0, 18))

    # ---- Stats panel ------------------------------------------------
    def _build_stats(self, parent):
        panel = tk.Frame(parent, bg=self.PANEL)
        panel.grid(row=0, column=2, sticky="nsew", padx=(12, 0))

        inner = tk.Frame(panel, bg=self.PANEL)
        inner.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(inner, text="TELEMETRY",
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 9, "bold")).pack(anchor="w")

        # Big status label
        self.status_big_var = tk.StringVar(value="Idle")
        self.status_big_lbl = tk.Label(inner, textvariable=self.status_big_var,
                                       bg=self.PANEL, fg=self.WARN,
                                       font=(_FONT_B, 19),
                                       anchor="w")
        self.status_big_lbl.pack(anchor="w", pady=(10, 2))

        self.solution_sub_var = tk.StringVar(value="Awaiting search")
        tk.Label(inner, textvariable=self.solution_sub_var,
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 10)).pack(anchor="w", pady=(0, 16))

        # Stat tiles
        self.stat_vars = {}
        self._stat_tile(inner, "states",     "States Explored", "0")
        self._stat_tile(inner, "backtracks", "Backtracks",      "0")
        self._stat_tile(inner, "depth",      "Recursion Depth", "0 / 0")
        self._stat_tile(inner, "time",       "Elapsed Time",    "0.000 s")
        self._stat_tile(inner, "solutions",  "Solutions Found", "0")

        # Search-tree progress bar
        tk.Label(inner, text="Search-Tree Progress",
                 bg=self.PANEL, fg=self.TEXT,
                 font=(_FONT, 10, "bold")).pack(anchor="w",
                                                      pady=(16, 4))
        self.progress = ttk.Progressbar(inner, mode="determinate",
                                        maximum=100,
                                        style="Modern.Horizontal.TProgressbar")
        self.progress.pack(fill="x")
        self.progress_text_var = tk.StringVar(value="0 %")
        tk.Label(inner, textvariable=self.progress_text_var,
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 9)).pack(anchor="e", pady=(2, 0))

        # Legend
        tk.Label(inner, text="LEGEND",
                 bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 9, "bold")).pack(anchor="w",
                                                     pady=(18, 6))
        for color, txt in [
            (self.HL_TRY,       "Currently exploring"),
            (self.HL_PLACED,    "Safe placement"),
            (self.HL_CONFLICT,  "Conflict / backtrack"),
            (self.HL_SOLUTION,  "Final solution"),
        ]:
            self._legend_item(inner, txt, color)

    def _stat_tile(self, parent, key, label, value):
        f = tk.Frame(parent, bg=self.PANEL_HL)
        f.pack(fill="x", pady=4)
        tk.Label(f, text=label, bg=self.PANEL_HL, fg=self.SUBTEXT,
                 font=(_FONT, 9), anchor="w").pack(fill="x",
                                                         padx=14,
                                                         pady=(8, 0))
        v = tk.StringVar(value=value)
        self.stat_vars[key] = v
        tk.Label(f, textvariable=v, bg=self.PANEL_HL, fg=self.TEXT,
                 font=(_FONT_B, 15), anchor="w").pack(
            fill="x", padx=14, pady=(0, 8))

    def _legend_item(self, parent, text, color):
        row = tk.Frame(parent, bg=self.PANEL)
        row.pack(fill="x", pady=2)
        sw = tk.Frame(row, bg=color, width=14, height=14,
                      highlightthickness=0, bd=0)
        sw.pack(side="left", padx=(0, 10), pady=2)
        sw.pack_propagate(False)
        tk.Label(row, text=text, bg=self.PANEL, fg=self.SUBTEXT,
                 font=(_FONT, 10)).pack(side="left")

    # =================================================================
    #  Board rendering
    # =================================================================
    def _cell_geom(self):
        n = self.n
        cs = self.BOARD_PX // n
        total = cs * n
        ox = 20 + (self.BOARD_PX - total) // 2
        oy = 20 + (self.BOARD_PX - total) // 2
        return cs, ox, oy

    def _draw_board(self):
        self.canvas.delete("all")
        n = self.n
        cs, ox, oy = self._cell_geom()

        # Outer frame
        self.canvas.create_rectangle(ox - 4, oy - 4,
                                     ox + n * cs + 4, oy + n * cs + 4,
                                     fill=self.BORDER, outline="")

        # Squares
        for r in range(n):
            for c in range(n):
                base = self.LIGHT_SQ if (r + c) % 2 == 0 else self.DARK_SQ
                color = base

                # Subtle row tint where the agent is currently looking
                if (self.current_try and self.current_try[0] == r
                        and not self.solved):
                    color = blend(base, self.HL_TRY, 0.22)

                # Single-cell highlight (highest priority overlay)
                if self.flash and self.flash[1] == r and self.flash[2] == c:
                    kind = self.flash[0]
                    color = (self.HL_CONFLICT if kind == "conflict"
                             else self.HL_PLACED)
                elif self.current_try == (r, c) and not self.solved:
                    color = self.HL_TRY

                self.canvas.create_rectangle(ox + c * cs, oy + r * cs,
                                             ox + (c + 1) * cs,
                                             oy + (r + 1) * cs,
                                             fill=color, outline="")

        # Coordinate labels
        lf = (_FONT, max(8, cs // 6))
        for c in range(n):
            self.canvas.create_text(ox + c * cs + cs / 2, oy + n * cs + 12,
                                    text=chr(ord('a') + c),
                                    fill=self.SUBTEXT, font=lf)
        for r in range(n):
            self.canvas.create_text(ox - 14, oy + r * cs + cs / 2,
                                    text=str(n - r),
                                    fill=self.SUBTEXT, font=lf)

        # Queens (with soft drop shadow)
        glyph_font = (_GLYPH, int(cs * 0.58), "bold")
        q_color = self.QUEEN_GOLD if self.solved else self.QUEEN_DARK
        for r, c in enumerate(self.queens):
            cx = ox + c * cs + cs / 2
            cy = oy + r * cs + cs / 2 + 2
            self.canvas.create_text(cx + 1, cy + 2, text=QUEEN_GLYPH,
                                    fill=_SHADOW_COLOR, font=glyph_font)
            self.canvas.create_text(cx, cy, text=QUEEN_GLYPH,
                                    fill=q_color, font=glyph_font)

        # Final-solution outline ring
        if self.solved:
            for r, c in enumerate(self.queens):
                self.canvas.create_rectangle(
                    ox + c * cs + 3, oy + r * cs + 3,
                    ox + (c + 1) * cs - 3, oy + (r + 1) * cs - 3,
                    outline=self.HL_SOLUTION, width=3)

    # =================================================================
    #  User actions
    # =================================================================
    def _on_speed_change(self, _v):
        ms = int(float(self.speed_var.get()))
        self.delay_ms = ms
        self.speed_label_var.set(f"{ms} ms / step")

    def _on_start(self):
        if self.running:
            return
        # ---- validate N ------------------------------------------------
        try:
            n = int(self.n_var.get())
        except (tk.TclError, ValueError):
            messagebox.showerror("Invalid N",
                                 "N must be an integer between "
                                 f"{self.MIN_N} and {self.MAX_N}.")
            return
        if not (self.MIN_N <= n <= self.MAX_N):
            messagebox.showerror("Invalid N",
                                 f"N must be between {self.MIN_N} "
                                 f"and {self.MAX_N}.")
            return

        # ---- reset UI/state -------------------------------------------
        self.n = n
        self.queens       = []
        self.current_try  = None
        self.flash        = None
        self.solved       = False
        self.depth        = 0

        for k in ("states", "backtracks", "solutions"):
            self.stat_vars[k].set("0")
        self.stat_vars["depth"].set(f"0 / {self.n}")
        self.stat_vars["time"].set("0.000 s")
        self.progress["value"] = 0
        self.progress_text_var.set("0 %")
        self.status_big_var.set("Searching…")
        self.status_big_lbl.configure(fg=self.ACCENT)
        self.solution_sub_var.set("DFS in progress")
        self.row_indicator_var.set("Trying row —, column —")

        self._draw_board()

        # drain stale events
        while not self.event_queue.empty():
            try:
                self.event_queue.get_nowait()
            except queue.Empty:
                break

        # ---- launch worker --------------------------------------------
        self.stop_event.clear()
        self.running = True
        self.start_time = time.perf_counter()
        self._update_buttons()
        self._update_timer()

        self.worker = threading.Thread(
            target=self._worker_main,
            args=(n, self.find_all_var.get(), self.instant_var.get()),
            daemon=True,
        )
        self.worker.start()
        self.status_var.set(
            f"Solving N={n} "
            f"({'instant' if self.instant_var.get() else 'animated'}, "
            f"{'all solutions' if self.find_all_var.get() else 'first solution'})…"
        )

    def _on_stop(self):
        if not self.running:
            return
        self.stop_event.set()
        self.status_var.set("Stopping…")

    def _on_reset(self):
        self.stop_event.set()
        if self.worker and self.worker.is_alive():
            self.worker.join(timeout=0.5)
        # drain any pending events
        while not self.event_queue.empty():
            try:
                self.event_queue.get_nowait()
            except queue.Empty:
                break

        self.running      = False
        self.queens       = []
        self.current_try  = None
        self.flash        = None
        self.solved       = False
        self.depth        = 0
        try:
            self.n = int(self.n_var.get())
        except (tk.TclError, ValueError):
            self.n = 8
            self.n_var.set(8)

        self._draw_board()
        for k in ("states", "backtracks", "solutions"):
            self.stat_vars[k].set("0")
        self.stat_vars["depth"].set(f"0 / {self.n}")
        self.stat_vars["time"].set("0.000 s")
        self.progress["value"] = 0
        self.progress_text_var.set("0 %")
        self.status_big_var.set("Idle")
        self.status_big_lbl.configure(fg=self.WARN)
        self.solution_sub_var.set("Awaiting search")
        self.row_indicator_var.set("Trying row —, column —")
        self.status_var.set("Board reset.")
        self._update_buttons()

    def _on_close(self):
        self.stop_event.set()
        if self.worker and self.worker.is_alive():
            self.worker.join(timeout=0.5)
        if self.timer_job:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
        self.root.destroy()

    def _update_buttons(self):
        running = self.running
        self.start_btn.configure(state=("disabled" if running else "normal"))
        self.stop_btn.configure(state=("normal" if running else "disabled"))
        self.n_spin.configure(state=("disabled" if running else "normal"))
        # reflect bg colour since tk.Button doesn't change it on state change
        self.start_btn.configure(
            bg=(self.PANEL_HL if running else self.start_btn._normal_bg))
        self.stop_btn.configure(
            bg=(self.stop_btn._normal_bg if running else self.PANEL_HL))

    # =================================================================
    #  Worker thread & event hooks
    # =================================================================
    def _worker_main(self, n, find_all, instant):
        """Runs the agent on a background thread so the GUI stays responsive."""
        agent = NQueensAgent(
            n,
            on_event=(self._instant_event_hook if instant
                      else self._animated_event_hook),
            stop_event=self.stop_event,
        )
        self.agent = agent
        try:
            agent.solve(find_all=find_all)
        except Exception as exc:
            self.event_queue.put({"kind": "error", "msg": str(exc)})
        finally:
            self.event_queue.put({"kind": "done"})

    # ---- animated mode: emit every event, then sleep ----------------
    def _animated_event_hook(self, kind, row, col, state, depth, progress):
        self.event_queue.put({
            "kind": kind, "row": row, "col": col,
            "state": state, "depth": depth, "progress": progress,
        })
        d = max(0.0, self.delay_ms / 1000.0)
        if d:
            # Interruptible sleep — Stop button wakes us immediately.
            self.stop_event.wait(d)

    # ---- instant mode: only report final solutions ------------------
    def _instant_event_hook(self, kind, row, col, state, depth, progress):
        if kind == "solution":
            self.event_queue.put({
                "kind": "solution", "row": row, "col": col,
                "state": state, "depth": depth, "progress": progress,
            })

    # =================================================================
    #  Main-thread event pump
    # =================================================================
    def _pump_events(self):
        any_event = False
        budget = 300
        while budget > 0:
            try:
                evt = self.event_queue.get_nowait()
            except queue.Empty:
                break
            self._apply_event(evt)
            any_event = True
            budget -= 1
        # Refresh telemetry every tick while running, even if no event arrived
        # (lets instant-mode show live counters from agent state).
        if any_event or self.running:
            self._refresh_telemetry()
        if any_event:
            self._draw_board()
        self.root.after(15, self._pump_events)

    def _apply_event(self, evt):
        kind = evt["kind"]

        if kind == "try":
            self.current_try = (evt["row"], evt["col"])
            self.flash       = None
            self.depth       = evt["depth"]
            self.row_indicator_var.set(
                f"Trying row {evt['row'] + 1}, column {evt['col'] + 1}"
            )

        elif kind == "conflict":
            self.current_try = (evt["row"], evt["col"])
            self.flash       = ("conflict", evt["row"], evt["col"])
            self.depth       = evt["depth"]
            self.row_indicator_var.set(
                f"Conflict at row {evt['row'] + 1}, column {evt['col'] + 1}"
            )

        elif kind == "place":
            self.queens      = list(evt["state"])
            self.current_try = None
            self.flash       = ("placed", evt["row"], evt["col"])
            self.depth       = evt["depth"]
            self.row_indicator_var.set(
                f"Placed queen at row {evt['row'] + 1}, column {evt['col'] + 1}"
            )

        elif kind == "remove":
            self.queens      = list(evt["state"])
            self.current_try = (evt["row"], evt["col"])
            self.flash       = ("conflict", evt["row"], evt["col"])
            self.depth       = evt["depth"]
            self.row_indicator_var.set(
                f"Backtracked at row {evt['row'] + 1}, column {evt['col'] + 1}"
            )

        elif kind == "solution":
            self.queens      = list(evt["state"])
            self.solved      = True
            self.current_try = None
            self.flash       = None
            self.depth       = self.n
            self.row_indicator_var.set(
                "Solution found — all N queens placed safely"
            )

        elif kind == "done":
            self.running = False
            self._finalise()
            self._update_buttons()

        elif kind == "error":
            messagebox.showerror("Solver error",
                                 evt.get("msg", "Unknown error"))
            self.running = False
            self._update_buttons()

    def _finalise(self):
        """Called once when the worker finishes (success / fail / stop)."""
        if self.timer_job:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        if self.start_time is not None:
            self.elapsed = time.perf_counter() - self.start_time
            self.stat_vars["time"].set(f"{self.elapsed:.3f} s")

        if self.agent is None:
            return

        stopped = self.stop_event.is_set() and not self.solved \
                  and self.agent.solutions_found == 0

        if stopped:
            self.status_big_var.set("Stopped")
            self.status_big_lbl.configure(fg=self.WARN)
            self.solution_sub_var.set("Search cancelled by user")
            self.status_var.set("Search stopped.")
        elif self.agent.solutions_found > 0:
            # Show the first solution prominently
            self.solved      = True
            self.queens      = list(self.agent.solutions[0])
            self.current_try = None
            self.flash       = None
            self.progress["value"] = 100
            self.progress_text_var.set("100 %")
            self.status_big_var.set("Solved ✓")
            self.status_big_lbl.configure(fg=self.SUCCESS)
            if self.find_all_var.get():
                self.solution_sub_var.set(
                    f"{self.agent.solutions_found:,} solution(s) found")
            else:
                self.solution_sub_var.set("First solution displayed")
            self.status_var.set(
                f"Solved N={self.n} in {self.elapsed:.3f} s — "
                f"{self.agent.explored_states:,} states, "
                f"{self.agent.backtracks:,} backtracks."
            )
            self._draw_board()
        else:
            self.status_big_var.set("No Solution")
            self.status_big_lbl.configure(fg=self.DANGER)
            self.solution_sub_var.set("Search exhausted")
            self.status_var.set("No solution found.")

    def _refresh_telemetry(self):
        if not self.agent:
            return
        self.stat_vars["states"].set(f"{self.agent.explored_states:,}")
        self.stat_vars["backtracks"].set(f"{self.agent.backtracks:,}")
        self.stat_vars["depth"].set(f"{self.depth} / {self.n}")
        self.stat_vars["solutions"].set(f"{self.agent.solutions_found:,}")
        pct = max(0.0, min(1.0, self.agent.progress)) * 100
        self.progress["value"] = pct
        self.progress_text_var.set(f"{pct:.1f} %")

    def _update_timer(self):
        if self.running and self.start_time is not None:
            self.elapsed = time.perf_counter() - self.start_time
            self.stat_vars["time"].set(f"{self.elapsed:.3f} s")
        if self.running:
            self.timer_job = self.root.after(40, self._update_timer)


# =====================================================================
#  4.  MAIN ENTRY POINT
# =====================================================================
def main():
    root = tk.Tk()
    app = NQueensGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
