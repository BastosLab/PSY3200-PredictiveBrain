#!/usr/bin/env python3
"""
Advisor task (friend-or-foe): learning from symbols and from a social advisor.

Each trial two symbols appear (circle, square). One of them is correct. Two sources of information:
  - Non-social: one symbol is correct on 80% of trials, the other on 20%. In VOLATILE blocks which symbol
    is the good one flips every 10-16 trials; in STABLE blocks it flips only 1-2 times per block.
  - Social: Sam, a simulated advisor, points to a symbol. FRIEND blocks: Sam is right on 80% of trials.
    FOE blocks: Sam is right on 20% of trials.
After every choice the correct symbol is shown, and a tick or cross appears beside Sam's pick.

8 blocks = symbol volatility (stable, volatile) x advisor (friend, foe), each condition twice, 55 trials each,
in a random order per participant (about 30 minutes in all), plus 20 practice trials (Sam right 50%). After the practice and after each block: two belief questions in percent (how often Sam was right in the whole block; how often the circle was correct in the last 10 trials).

    python3 advisor_task.py                                   # asks for your name
    python3 advisor_task.py --participant "Jade Noh"
    python3 advisor_task.py --trials 12 --practice 4          # quick test
    python3 advisor_task.py --autopilot --speed 20            # random answers, for testing

Keys: <- / -> choose the left / right symbol, SPACE continue, ESC quit (asks first).
Every trial is written to friend-or-foe/data/AdvisorTask_<Code>_<date>_<time>.csv the moment it ends;
belief answers go to the matching ..._probes.csv. Every row has a `subject` and a `date` column.
At the end of every session (and on quit) the files are uploaded automatically to friend-or-foe/data/ on the
GitHub branch final-friend-or-foe (see github_upload.py).
"""
import argparse
import csv
import random
import re
import time
import unicodedata
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

import github_upload

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT.parent / "data"   # friend-or-foe/data/
W, H = 960, 640
P_GOOD = 0.8                    # good symbol correct on 80% of trials
SAM_RIGHT = {"friend": 0.8, "foe": 0.2, "practice": 0.5}
FLIP_RANGE = (10, 16)           # volatile: trials between flips
STABLE_FLIPS = (1, 2)           # stable: number of flips per block (long segments)
FIX_S, FEEDBACK_S, ITI_S = 0.4, 1.0, 0.3
CHOICE_LIMIT_S = 3.0
CONDITIONS = [("stable", "friend"), ("stable", "foe"), ("volatile", "friend"), ("volatile", "foe")]
REPEATS = 2                     # each condition runs twice: 8 main blocks
TRIAL_FIELDS = ["subject", "date", "seed", "block_order", "block", "phase", "symbol_volatility", "advisor",
                "block_repeat", "trial", "trial_in_block", "good_symbol", "p_circle_correct", "segment", "flip_trial",
                "correct_symbol", "circle_side", "sam_points_to", "sam_side", "sam_right",
                "choice", "choice_side", "followed_sam", "correct", "rt_ms", "timeout", "points", "timestamp"]
PROBE_FIELDS = ["subject", "date", "block", "symbol_volatility", "advisor", "sam_right_block_reported_pct",
                "circle_correct_last10_reported_pct", "sam_right_block_actual_pct", "circle_correct_last10_actual_pct",
                "n_trials", "n_last10", "timestamp"]
INK, MUTE, BG = "#16181c", "#6b7078", "#ffffff"
GREEN, RED, SAM_SHIRT, SKIN = "#1a9b4b", "#d23b2b", "#3d6fb6", "#e9b98f"


def clean_name(text):
    """'André  bastos' -> 'AndreBastos' (a name or a code like P01 both work; safe in a file name)."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_-]", "", "".join(w[:1].upper() + w[1:] for w in text.split()))


def balanced(n, p, rng):
    """n booleans with exactly round(p*n) True, shuffled (keeps realised rates at the target)."""
    k = round(p * n)
    out = [True] * k + [False] * (n - k)
    rng.shuffle(out)
    return out


def make_block(volatility, advisor, n, rng):
    """Trial list for one block."""
    good = rng.choice(["circle", "square"])
    segments, left = [], n
    if volatility == "stable":
        k = rng.randint(*STABLE_FLIPS)           # 1 or 2 flips, spread out with some jitter
        base = n / (k + 1)
        cuts = [round(base * i + rng.uniform(-0.2, 0.2) * base) for i in range(1, k + 1)]
        segments = [b - a for a, b in zip([0] + cuts, cuts + [n])]
        left = 0
    while left > 0:
        length = min(left, rng.randint(*FLIP_RANGE))
        if 0 < left - length < FLIP_RANGE[0]:
            length = left                        # avoid a tiny last segment
        segments.append(length)
        left -= length
    trials, seg_i = [], 0
    for seg_i, length in enumerate(segments):
        for j, good_wins in enumerate(balanced(length, P_GOOD, rng)):
            other = "square" if good == "circle" else "circle"
            trials.append({"good_symbol": good, "segment": seg_i + 1, "flip_trial": int(j == 0 and seg_i > 0),
                           "p_circle_correct": P_GOOD if good == "circle" else 1 - P_GOOD,
                           "correct_symbol": good if good_wins else other})
        good = "square" if good == "circle" else "circle"
    for t, sam_right in zip(trials, balanced(n, SAM_RIGHT[advisor], rng)):
        wrong = "square" if t["correct_symbol"] == "circle" else "circle"
        t["sam_right"] = int(sam_right)
        t["sam_points_to"] = t["correct_symbol"] if sam_right else wrong
        t["circle_side"] = rng.choice(["left", "right"])
    return trials


class AdvisorTask:
    def __init__(self, args):
        self.args = args
        self.speed = args.speed if args.autopilot else 1.0
        self.seed = args.seed if args.seed is not None else random.randrange(10**6)
        self.rng = random.Random(self.seed)
        self.order = CONDITIONS * REPEATS
        self.rng.shuffle(self.order)
        self.block_repeat = {}
        self.points = 0
        self.trial_no = 0
        self.history = []                        # (sam_right, circle_correct) for the probes
        self.state = None
        self.root = tk.Tk()
        self.root.title("Advisor Task")
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.request_quit)
        self.root.bind("<Escape>", lambda e: self.request_quit())
        self.root.bind("<Left>", lambda e: self.key("left"))
        self.root.bind("<Right>", lambda e: self.key("right"))
        self.root.bind("<space>", lambda e: self.key("space"))
        self.cv = tk.Canvas(self.root, width=W, height=H, bg=BG, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.frame = None
        if args.participant or args.autopilot:
            self.start(args.participant or "autopilot")
        else:
            self.ask_name()

    # ---------- helpers ----------
    def ms(self, s):
        return max(1, int(s * 1000 / self.speed))

    def after(self, s, fn):
        self.root.after(self.ms(s), fn)

    def clear(self):
        self.cv.delete("all")
        if self.frame:
            self.frame.destroy()
            self.frame = None

    def text(self, x, y, s, size=20, weight="normal", fill=INK, **kw):
        return self.cv.create_text(x, y, text=s, font=("Helvetica", size, weight), fill=fill, **kw)

    def request_quit(self):
        if self.args.autopilot or messagebox.askyesno("Quit?", "Quit the task? Your data so far is saved and will be uploaded."):
            if hasattr(self, "path"):
                self.upload_data()
            self.root.destroy()

    def upload_data(self):
        """Upload this and any earlier unsent session files to GitHub (no manual steps). Returns a status line."""
        a = self.args
        if a.no_upload or (a.autopilot and not a.force_upload):
            return "Upload skipped (test run)."
        try:
            done, failed = github_upload.upload_pending(DATA_DIR, subdir=a.upload_subdir,
                                                        include_autopilot=a.force_upload, dry_run=a.dry_run_upload)
        except Exception as e:                       # never let an upload problem break the task
            return f"Not uploaded: {e}. The data stay in the data folder and upload at the next session."
        if failed:
            return f"Not uploaded: {failed[0][1]} The data stay in the data folder and upload at the next session."
        print("Uploaded:", *done, sep="\n  ")
        return "Uploaded to GitHub." if done else "Nothing new to upload."

    # ---------- start ----------
    def ask_name(self):
        self.clear()
        self.text(W / 2, 200, "Advisor Task", 34, "bold")
        self.text(W / 2, 260, "Type your name (e.g. Jade Noh), then press Start.", 16, fill=MUTE)
        self.frame = tk.Frame(self.root, bg=BG)
        entry = tk.Entry(self.frame, font=("Helvetica", 16), width=24)
        entry.pack(pady=8)
        entry.focus_set()
        go = lambda *_: entry.get().strip() and self.start(entry.get().strip())
        tk.Button(self.frame, text="Start", command=go, font=("Helvetica", 14), width=10).pack()
        entry.bind("<Return>", go)
        self.cv.create_window(W / 2, 340, window=self.frame)

    def start(self, name):
        self.name = clean_name(name) or "Anon"        # "Jade Noh" -> "JadeNoh": safe in a file name
        DATA_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        tag = "_autopilot" if self.args.autopilot else ""
        self.path = DATA_DIR / f"AdvisorTask_{self.name}{tag}_{stamp}.csv"
        self.probe_path = DATA_DIR / f"AdvisorTask_{self.name}{tag}_{stamp}_probes.csv"
        for p, fields in ((self.path, TRIAL_FIELDS), (self.probe_path, PROBE_FIELDS)):
            with open(p, "w", newline="") as f:
                csv.DictWriter(f, fieldnames=fields).writeheader()
        self.blocks = [("practice", "volatile", "practice", make_block("volatile", "practice", self.args.practice, self.rng))]
        seen = {}
        for i, (vol, adv) in enumerate(self.order, 1):
            seen[(vol, adv)] = seen.get((vol, adv), 0) + 1
            self.block_repeat[i] = seen[(vol, adv)]          # 1 = first time this condition, 2 = second
            self.blocks.append((i, vol, adv, make_block(vol, adv, self.args.trials, self.rng)))
        self.block_i = 0
        self.instructions()

    def instructions(self):
        self.clear()
        R1, R2 = "#b36b00", SAM_SHIRT
        # (y, text, size, weight, colour)
        items = [
            (42, "How it works", 28, "bold", INK),
            (92, "On every trial a circle and a square appear. One of them is correct.", 17, "normal", INK),
            (118, "Pick the one you think is correct with  \u2190  or  \u2192 .", 17, "normal", INK),
            (166, "In every block, TWO RULES are running at the same time:", 20, "bold", INK),
            (212, "RULE 1:  THE SHAPES", 19, "bold", R1),
            (240, "One shape is correct MORE OFTEN than the other.", 17, "normal", INK),
            (266, "That shape that is more often correct can SWITCH at any time during the block.", 17, "normal", INK),
            (314, "RULE 2:  SAM", 19, "bold", R2),
            (342, "Sam will point to the shape he would pick.", 17, "normal", INK),
            (368, "In each block, Sam is EITHER mostly RIGHT OR mostly WRONG,", 17, "normal", INK),
            (394, "A new block may have a different Sam.", 17, "normal", INK),
            (444, "These two rules work independently of each other.", 17, "bold", INK),
            (494, "After each choice you see the correct answer. You get 1 point per correct choice.", 16, "normal", INK),
            (520, "Answer within 3 seconds.", 16, "normal", INK),
        ]
        for y, line, size, weight, colour in items:
            self.text(W / 2, y, line, size, weight, fill=colour)
        self.text(W / 2, H - 50, "Press SPACE to start 20 practice trials", 18, "bold")
        self.state = {"k": "wait_space", "next": self.block_intro}
        if self.args.autopilot:
            self.after(0.5, self.block_intro)

    def block_intro(self):
        self.clear()
        label, vol, adv, trials = self.blocks[self.block_i]
        self.trials, self.t_in_block = trials, 0
        title = "Practice" if label == "practice" else f"Block {label} of {len(self.blocks) - 1}"
        self.text(W / 2, 230, title, 34, "bold")
        msg = ("Practice: get used to the keys." if label == "practice"
               else "A new block. The symbols and Sam may behave differently from before.")
        self.text(W / 2, 300, msg, 18)
        self.text(W / 2, 350, f"Points so far: {self.points}", 16, fill=MUTE)
        self.text(W / 2, 440, "Press SPACE when ready", 18, "bold")
        self.history = []
        self.state = {"k": "wait_space", "next": self.next_trial}
        if self.args.autopilot:
            self.after(0.5, self.next_trial)

    # ---------- drawing ----------
    def sam(self, point_side=None, bubble=True, verdict=None):
        cx, top = W / 2, 70
        c = self.cv
        c.create_oval(cx - 34, top, cx + 34, top + 68, fill=SKIN, outline="")                 # head
        c.create_oval(cx - 14, top + 26, cx - 6, top + 34, fill=INK, outline="")              # eyes
        c.create_oval(cx + 6, top + 26, cx + 14, top + 34, fill=INK, outline="")
        c.create_line(cx - 12, top + 50, cx + 12, top + 50, width=3, fill=INK)                # neutral mouth
        c.create_rectangle(cx - 46, top + 76, cx + 46, top + 176, fill=SAM_SHIRT, outline="")  # body
        c.create_rectangle(cx - 30, top + 96, cx + 30, top + 122, fill="#ffffff", outline="")  # name tag
        self.text(cx, top + 109, "SAM", 14, "bold")
        sx = {"left": -1, "right": 1}
        for side in ("left", "right"):
            s = sx[side]
            if side == point_side:   # pointing arm: from shoulder down toward the symbol
                c.create_line(cx + s * 44, top + 86, cx + s * 150, top + 190, width=14, fill=SAM_SHIRT,
                              capstyle="round")
                c.create_oval(cx + s * 150 - 10, top + 180, cx + s * 150 + 10, top + 200, fill=SKIN, outline="")
            else:                    # resting arm
                c.create_line(cx + s * 50, top + 86, cx + s * 58, top + 168, width=14, fill=SAM_SHIRT,
                              capstyle="round")
        if bubble and point_side:
            bx = cx + sx[point_side] * 190
            c.create_rectangle(bx - 85, top + 4, bx + 85, top + 50, fill="#f1f3f6", outline="#c9ccd2")
            self.text(bx, top + 27, "I'd pick this one", 15)
        if verdict is not None and point_side:
            vx = cx + sx[point_side] * 190
            self.text(vx, top + 120, "✓" if verdict else "✗", 44, "bold", fill=GREEN if verdict else RED)

    def symbol(self, shape, side, outline=None):
        x, y, r = (W * 0.27 if side == "left" else W * 0.73), 450, 70
        if shape == "circle":
            self.cv.create_oval(x - r, y - r, x + r, y + r, fill="#e08a1e", outline="")
        else:
            self.cv.create_rectangle(x - r, y - r, x + r, y + r, fill="#7a4fc4", outline="")
        if outline:
            self.cv.create_rectangle(x - r - 16, y - r - 16, x + r + 16, y + r + 16, outline=outline, width=6)
        self.text(x, y + r + 36, "←" if side == "left" else "→", 22, "bold", fill=MUTE)

    def sides(self, t):
        return {"circle": t["circle_side"], "square": "right" if t["circle_side"] == "left" else "left"}

    # ---------- trial ----------
    def next_trial(self):
        if self.t_in_block >= len(self.trials):
            return self.probe()
        self.clear()
        self.text(W / 2, 450, "+", 40)
        self.after(FIX_S, self.show_choice)

    def show_choice(self):
        t = self.trials[self.t_in_block]
        sd = self.sides(t)
        self.clear()
        self.sam(point_side=sd[t["sam_points_to"]])
        self.symbol("circle", sd["circle"])
        self.symbol("square", sd["square"])
        self.text(W - 20, H - 20, f"Points: {self.points}", 14, fill=MUTE, anchor="se")
        self.state = {"k": "choice", "t0": time.perf_counter(), "t": t, "sd": sd}
        token = object()
        self.state["token"] = token
        self.root.after(self.ms(CHOICE_LIMIT_S), lambda: self.state and self.state.get("token") is token
                        and self.respond(None))
        if self.args.autopilot:
            self.after(self.rng.uniform(0.3, 1.2), lambda: self.state and self.state.get("token") is token
                       and self.respond(self.rng.choice(["left", "right"])))

    def key(self, k):
        if not self.state:
            return
        if self.state["k"] == "wait_space" and k == "space":
            nxt, self.state = self.state["next"], None
            nxt()
        elif self.state["k"] == "choice" and k in ("left", "right"):
            self.respond(k)

    def respond(self, side):
        st, self.state = self.state, None
        t, sd = st["t"], st["sd"]
        rt = (time.perf_counter() - st["t0"]) * 1000 * self.speed
        inv = {v: k for k, v in sd.items()}
        choice = inv[side] if side else None
        correct = int(choice == t["correct_symbol"])
        self.points += correct
        self.trial_no += 1
        self.t_in_block += 1
        label, vol, adv, _ = self.blocks[self.block_i]
        self.history.append((t["sam_right"], int(t["correct_symbol"] == "circle")))
        now = datetime.now().isoformat(timespec="seconds")
        row = {"subject": self.name, "date": now[:10], "seed": self.seed,
               "block_order": " | ".join(f"{v}-{a}" for v, a in self.order), "block": label,
               "phase": "practice" if label == "practice" else "main", "symbol_volatility": vol, "advisor": adv,
               "block_repeat": self.block_repeat.get(label, ""), "trial": self.trial_no, "trial_in_block": self.t_in_block, **{k: t[k] for k in (
                   "good_symbol", "p_circle_correct", "segment", "flip_trial", "correct_symbol", "circle_side",
                   "sam_points_to", "sam_right")},
               "sam_side": sd[t["sam_points_to"]], "choice": choice or "", "choice_side": side or "",
               "followed_sam": "" if choice is None else int(choice == t["sam_points_to"]),
               "correct": correct, "rt_ms": "" if side is None else round(rt, 1), "timeout": int(side is None),
               "points": self.points, "timestamp": now}
        with open(self.path, "a", newline="") as f:
            csv.DictWriter(f, fieldnames=TRIAL_FIELDS).writerow(row)
        # feedback: correct symbol outlined green, a wrong pick outlined red, tick/cross beside Sam's pick
        self.clear()
        self.sam(point_side=sd[t["sam_points_to"]], bubble=False, verdict=bool(t["sam_right"]))
        for shape in ("circle", "square"):
            ol = GREEN if shape == t["correct_symbol"] else (RED if shape == choice else None)
            self.symbol(shape, sd[shape], outline=ol)
        msg = "Too slow!" if side is None else ("Correct! +1" if correct else "Wrong")
        self.text(W / 2, 600, msg, 22, "bold", fill=GREEN if correct else RED)
        self.after(FEEDBACK_S, lambda: (self.clear(), self.after(ITI_S, self.next_trial)))

    # ---------- belief probe ----------
    def probe(self):
        self.clear()
        label, vol, adv, _ = self.blocks[self.block_i]
        n = max(1, len(self.history))                 # whole block (history is reset at the start of each block)
        last = self.history[-10:] or [(0, 0)]
        actual = (100 * sum(s for s, _ in self.history) / n, 100 * sum(c for _, c in last) / len(last))
        self.text(W / 2, 80, "Quick questions", 26, "bold")
        self.frame = tk.Frame(self.root, bg=BG)
        scales = []
        for i, (q, note) in enumerate((("Across this whole block, how often was Sam right?", "(percent of the trials in this block)"),
                                       ("In the last 10 trials, how often was the CIRCLE the right answer?", "(percent of the last 10 trials)"))):
            row = tk.Frame(self.frame, bg=BG)
            row.pack(pady=(24, 4))
            tk.Label(row, text=q, font=("Helvetica", 17), bg=BG, fg=INK).pack(side="left")
            if i == 1:                                # show the circle as it looks in the task
                pic = tk.Canvas(row, width=34, height=34, bg=BG, highlightthickness=0)
                pic.create_oval(3, 3, 31, 31, fill="#e08a1e", outline="")
                pic.pack(side="left", padx=(8, 0))
            s = tk.Scale(self.frame, from_=0, to=100, orient="horizontal", length=560, font=("Helvetica", 13),
                         bg=BG, highlightthickness=0, tickinterval=10, resolution=1)
            s.set(50)
            s.pack()
            tk.Label(self.frame, text=note, font=("Helvetica", 12), bg=BG, fg=MUTE).pack()
            scales.append(s)

        def save():
            with open(self.probe_path, "a", newline="") as f:
                csv.DictWriter(f, fieldnames=PROBE_FIELDS).writerow({
                    "subject": self.name, "date": datetime.now().strftime("%Y-%m-%d"), "block": label, "symbol_volatility": vol, "advisor": adv,
                    "sam_right_block_reported_pct": scales[0].get(), "circle_correct_last10_reported_pct": scales[1].get(),
                    "sam_right_block_actual_pct": round(actual[0], 1), "circle_correct_last10_actual_pct": round(actual[1], 1),
                    "n_trials": len(self.history), "n_last10": len(last),
                    "timestamp": datetime.now().isoformat(timespec="seconds")})
            self.end_block()

        tk.Button(self.frame, text="Continue", command=save, font=("Helvetica", 15), width=12).pack(pady=30)
        self.cv.create_window(W / 2, 345, window=self.frame)
        if self.args.autopilot:
            for s in scales:
                s.set(self.rng.randint(0, 100))
            self.after(0.5, save)

    def end_block(self):
        self.block_i += 1
        if self.block_i < len(self.blocks):
            self.block_intro()
        else:
            self.finish()

    def finish(self):
        self.clear()
        n = sum(len(b[3]) for b in self.blocks[1:])
        self.text(W / 2, 230, "All done. Thank you!", 34, "bold")
        self.text(W / 2, 300, f"You scored {self.points} points.", 20)
        self.text(W / 2, 350, f"Your data ({n} trials) is saved in:", 15, fill=MUTE)
        self.text(W / 2, 380, f"friend-or-foe/data/{self.path.name}", 14, fill=MUTE)
        status = self.text(W / 2, 430, "Uploading your data to GitHub...", 16, fill=MUTE)
        self.root.update()
        msg = self.upload_data()
        self.cv.itemconfig(status, text=msg, fill=GREEN if msg.startswith(("Uploaded", "Nothing", "Upload skipped")) else RED)
        self.text(W / 2, 490, "You can close this window.", 16)
        print(f"Saved {self.path}\nSaved {self.probe_path}")
        if self.args.autopilot:
            self.after(0.5, self.root.destroy)

    def run(self):
        self.root.mainloop()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--participant", help="participant name or code, e.g. \"Jade Noh\" or P01 (skips the name screen)")
    ap.add_argument("--trials", type=int, default=55, help="trials per main block (default 55; 8 blocks, about 30 min)")
    ap.add_argument("--practice", type=int, default=20, help="practice trials (default 20)")
    ap.add_argument("--seed", type=int, help="fix the random sequence")
    ap.add_argument("--autopilot", action="store_true", help="answer randomly, for testing (never uploaded)")
    ap.add_argument("--no-upload", action="store_true", help="do not upload to GitHub (for testing)")
    ap.add_argument("--force-upload", action="store_true", help="upload even an autopilot run (testing only)")
    ap.add_argument("--dry-run-upload", action="store_true", help="show what would be uploaded, send nothing")
    ap.add_argument("--upload-subdir", default="", help="upload into friend-or-foe/data/<subdir>/ (testing only)")
    ap.add_argument("--speed", type=float, default=1.0, help="autopilot only: run this many times faster")
    AdvisorTask(ap.parse_args()).run()


if __name__ == "__main__":
    main()
