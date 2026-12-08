#!/usr/bin/env python3
"""
Multisensory Conditioned Hallucination Task (PSY 3200 final project).

Is a conditioned hallucination restricted to one sense, or does it follow the person?
After Powers, Mathys & Corlett (2017), run once per sense. Each participant does a VISUAL and
an AUDITORY block (order counterbalanced). White noise plays the whole time. Each block:

  1. Calibration (35 trials): faint target in noise -> 25 / 50 / 75 % detection levels.
  2. Training (80 trials, ~5 min): the cue and a faint target together for 0.5 s, then
     yes/no. CS+ -> target at the 75 % level on 90 % of trials; CS- -> on 10 %.
  3. Test, 4 sub-blocks of 20 trials (18 test + 2 reminders): CS+ and CS- get the same mix,
     over half with no target. Targets are +0 / +3 / +6 / +9 dB stronger than calibrated in sub-blocks 1-4
     (noise unchanged), so they get easier to detect. A "yes" after CS+ with no target =
     conditioned hallucination.
       visual:   cue = beep (CS+) or nothing (CS-); target = faint green circle in visual noise.
       auditory: cue = blue circle (CS+) or purple square (CS-); target = faint beep.
Headphones required. About 30 minutes in total.

Usage:
  python3 mh_task.py                                    # anonymous ID, e.g. P-7K3Q
  python3 mh_task.py --participant P01 --order visual   # set the ID; visual block first
  python3 mh_task.py --short                            # quick demo (~8 min)
  python3 mh_task.py --autopilot --speed 20             # simulated participant, for testing (not uploaded)
  python3 mh_task.py --upload                           # upload data files not on GitHub yet

Keys: → yes, ← no, SPACE continue, ESC quit (asks first).
Data: ../data/MultiSensoryCH_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv (the project's data/ folder),
written trial by trial; demo, autopilot and stopped-early runs go to ../data/test/. No names are stored.
At the end of the session the file is uploaded to the same path on branch
final-multi-sensory-hallucination with the GitHub CLI (gh). If that fails, the file stays here and
`python3 mh_task.py --upload` uploads it later.
"""

import argparse
import base64
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

import numpy as np
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk

if '--autopilot' in sys.argv and '--sound' not in sys.argv:
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')      # silent test runs
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame

import mh_core as core

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'data'                 # the project's data/ folder
REPO, BRANCH = "BastosLab/PSY3200-PredictiveBrain", "final-multi-sensory-hallucination"
BG = '#808080'                  # mid gray = mean of the visual noise
PATCH = 360                     # stimulus area (pixels)
GRAIN = 4                       # visual noise pixel size
NOISE_SD = 45                   # visual noise contrast (0-255 scale)
FRAME_S = 0.05                  # visual noise refreshes at 20 Hz
ITI_S = 1.0                     # blank screen after each answer
FIX_S = (0.8, 1.2)              # '+' before each trial (jittered)
SHORT_COND = {('plus', 75): 9, ('plus', 0): 1, ('minus', 75): 1, ('minus', 0): 9}   # --short demo
SHORT_TEST = {('plus', 0): 1, ('plus', 25): 1, ('minus', 0): 1, ('minus', 25): 1}   # per sub-block
SHORT_REMINDERS = {('plus', 75): 1}
CUE_SHAPES = {'plus': 'blue_circle', 'minus': 'purple_square'}   # auditory block cues
TONE_HZ = 1000
RAMP_S = 0.02
SR = 44100
NOISE_RMS = 0.08                # white noise level (of full scale); tone dB is relative to this

COLORS = {'green_circle': (0, 200, 0), 'orange_triangle': (255, 150, 30),
          'blue_circle': (0, 40, 255), 'purple_square': (140, 0, 255), 'frame': (40, 40, 40)}


# =================================================================================================
# Upload to the class repository (GitHub contents API through the GitHub CLI, as mglo's upload())
# =================================================================================================
class UploadError(Exception):
    pass


def gh(*args, input_text=None, timeout=60):
    exe = shutil.which("gh")
    if exe is None:
        raise UploadError("the GitHub CLI (gh) is not installed")
    try:
        r = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise UploadError("GitHub did not answer in time (no internet?)")
    if r.returncode != 0:
        raise UploadError((r.stderr or r.stdout).strip() or f"gh {args[0]} failed")
    return r.stdout


def upload(path: Path) -> str:
    """Put one data file at the same path on branch BRANCH. Returns its path there.
    Uploading the same content again does nothing."""
    path = Path(path).resolve()
    try:
        rel = path.relative_to(DATA)
    except ValueError:
        raise UploadError(f"only files inside {DATA} are uploaded")
    dest = f"{HERE.parent.name}/data/{rel.as_posix()}"
    data = path.read_bytes()
    local_sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()   # the SHA GitHub reports for it
    for attempt in range(6):
        try:
            sha = gh("api", f"repos/{REPO}/contents/{dest}?ref={BRANCH}", "--jq", ".sha").strip()
        except UploadError as e:
            if "HTTP 404" not in str(e):
                raise
            sha = None
        if sha == local_sha:
            return dest
        body = {"message": f"multi-sensory-hallucination data: {path.name}",
                "content": base64.b64encode(data).decode(), "branch": BRANCH}
        if sha:
            body["sha"] = sha
        try:
            gh("api", "--method", "PUT", f"repos/{REPO}/contents/{dest}", "--input", "-",
               input_text=json.dumps(body))
            return dest
        except UploadError as e:
            if re.search(r"HTTP 40[134]", str(e)):
                raise UploadError("no permission to upload to the class repository (check 'gh auth status')")
            if attempt == 5 or not re.search(r"HTTP (409|422|5\d\d)", str(e)):
                raise
        time.sleep((1 + random.random()) * (attempt + 1))   # someone else uploaded at the same moment


def upload_all() -> int:
    """--upload: upload every session file in data/ (and data/test/) that is not on GitHub yet."""
    files = sorted(f for f in DATA.rglob("MultiSensoryCH_*.csv")
                   if 'sim' not in f.relative_to(DATA).parts and '_Autopilot_' not in f.name)
    if not files:
        print(f"No data files in {DATA}")
    failed = 0
    for f in files:
        try:
            print(f"Uploaded {f.relative_to(DATA.parent)} -> {upload(f)}")
        except UploadError as e:
            failed += 1
            print(f"NOT uploaded {f.relative_to(DATA.parent)}: {e}")
    return failed


# =================================================================================================
class Audio:
    def __init__(self):
        pygame.mixer.pre_init(SR, -16, 2, 512)
        pygame.mixer.init()
        _, _, self.channels = pygame.mixer.get_init()
        pygame.mixer.set_num_channels(4)
        rng = np.random.default_rng()
        noise = np.clip(rng.normal(0, NOISE_RMS, SR * 8), -4 * NOISE_RMS, 4 * NOISE_RMS)
        self.noise = self._sound(noise)
        self.noise_ch = pygame.mixer.Channel(0)
        self.tone_ch = pygame.mixer.Channel(1)
        self._tones = {}

    def _sound(self, mono):
        a = (np.clip(mono, -1, 1) * 32767).astype(np.int16)
        if self.channels == 2:
            a = np.column_stack([a, a])
        return pygame.sndarray.make_sound(np.ascontiguousarray(a))

    def tone(self, db: float):
        key = round(db, 1)
        if key not in self._tones:
            t = np.arange(int(SR * core.CUE_S)) / SR
            y = NOISE_RMS * math.sqrt(2) * 10 ** (key / 20) * np.sin(2 * np.pi * TONE_HZ * t)
            n = int(SR * RAMP_S)
            ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
            y[:n] *= ramp
            y[-n:] *= ramp[::-1]
            self._tones[key] = self._sound(y)
        return self._tones[key]

    def start_noise(self):
        if not self.noise_ch.get_busy():
            self.noise_ch.play(self.noise, loops=-1)

    def stop_noise(self):
        self.noise_ch.stop()

    def play_tone(self, db: float):
        self.tone_ch.play(self.tone(db))

    def stop_all(self):
        pygame.mixer.stop()


# =================================================================================================
class Display:
    """Draws the stimulus patch with PIL: gray or flickering noise, a shape at some contrast, '+'."""

    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas
        self.img_id = canvas.create_image(PATCH // 2, PATCH // 2)
        self.fix_id = canvas.create_text(PATCH // 2, PATCH // 2, text='', font=('Helvetica', 40),
                                         fill='black')
        self.photo = None
        self.masks = self._masks()
        self.gray = np.full((PATCH, PATCH, 3), 128.0)
        self.state = dict(noise=False, shape=None, alpha=1.0, fix=False)
        self.last = 0.0

    @staticmethod
    def _masks():
        y, x = np.mgrid[0:PATCH, 0:PATCH] - PATCH / 2 + 0.5
        r = 75
        circle = (x ** 2 + y ** 2 <= r ** 2).astype(float)
        square = ((abs(x) <= r * 0.9) & (abs(y) <= r * 0.9)).astype(float)
        h = 1.8 * r      # upward triangle
        tri = ((y <= h / 2) & (y >= -h / 2) &
               (abs(x) <= (y + h / 2) / h * r * 1.1)).astype(float)
        frame = square - ((abs(x) <= r * 0.9 - 8) & (abs(y) <= r * 0.9 - 8)).astype(float)
        return {'green_circle': circle, 'blue_circle': circle, 'orange_triangle': tri,
                'purple_square': square, 'frame': frame}

    def set(self, noise: bool = None, shape: Optional[str] = None, alpha: float = 1.0,
            fix: bool = False):
        if noise is not None:
            self.state['noise'] = noise
        self.state.update(shape=shape, alpha=alpha, fix=fix)
        self.draw()

    def draw(self):
        s = self.state
        if s['noise']:
            n = np.random.normal(128, NOISE_SD, (PATCH // GRAIN, PATCH // GRAIN))
            base = np.repeat(np.repeat(n, GRAIN, 0), GRAIN, 1)[..., None].repeat(3, 2)
        else:
            base = self.gray
        if s['shape']:
            a = (self.masks[s['shape']] * s['alpha'])[..., None]
            base = base * (1 - a) + np.array(COLORS[s['shape']], float) * a
        self.photo = ImageTk.PhotoImage(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)))
        self.canvas.itemconfig(self.img_id, image=self.photo)
        self.canvas.itemconfig(self.fix_id, text='+' if s['fix'] else '')
        self.last = time.perf_counter()

    def tick(self):
        if self.state['noise'] and time.perf_counter() - self.last >= FRAME_S:
            self.draw()


# =================================================================================================
class TaskGUI:
    def __init__(self, args):
        self.args = args
        self.autopilot = args.autopilot
        self.speed = args.speed if args.autopilot else 1.0
        self.rng = random.Random(args.seed)
        self.audio = Audio()
        self.observer = core.SimObserver(random.Random(args.seed)) if self.autopilot else None
        self.data: Optional[core.DataWriter] = None
        self.response = None
        self.quit_requested = False
        self.auto_answer = None
        self.ch_rates = {}

        self.root = tk.Tk()
        self.root.title("Perception Task")
        self.root.configure(bg=BG)
        self.root.minsize(760, 680)
        self.root.bind('<Escape>', lambda e: self.request_quit())
        self.root.protocol('WM_DELETE_WINDOW', self.request_quit)
        for key in ('Left', 'Right', 'space', 'Return'):
            self.root.bind(f'<{key}>', self.on_key)

        self.frame = tk.Frame(self.root, bg=BG)
        self.frame.pack(expand=True, fill='both')
        self.title = tk.Label(self.frame, text='', font=('Helvetica', 14), bg=BG, fg='black')
        self.title.pack(pady=(24, 8))
        self.canvas = tk.Canvas(self.frame, width=PATCH, height=PATCH, bg=BG, highlightthickness=0)
        self.canvas.pack(pady=8)
        self.display = Display(self.canvas)
        self.text = tk.Label(self.frame, text='', font=('Helvetica', 15), bg=BG, fg='black',
                             justify='center', wraplength=700)
        self.text.pack(pady=8)

        pid = (core.clean_name(args.participant) if args.participant else
               'Autopilot' if args.autopilot else core.new_participant_id())
        self.root.after(100, lambda: self.begin(pid))

    # ------------------------------------------------------------------ screens

    def screen(self, title: str, text: str):
        self.title.config(text=title)
        self.text.config(text=text)
        self.root.update()

    # ------------------------------------------------------------------ flow
    def begin(self, pid: str):
        if self.args.order in core.MODALITIES:
            order = [self.args.order] + [m for m in core.MODALITIES if m != self.args.order]
        else:
            order = self.rng.sample(list(core.MODALITIES), 2)
        self.data = core.DataWriter(Path(self.args.data_dir), pid, order)
        self.root.focus_force()
        try:
            self.run_session(order)
        finally:
            self.audio.stop_all()
            if self.data:
                self.data.close()
        self.show_end()

    def run_session(self, order: List[str]):
        self.sound_check()
        for b, mod in enumerate(order, start=1):
            if self.quit_requested:
                return
            self.run_block(b, mod)

    def sound_check(self):
        self.display.set(noise=False, shape=None, fix=True)
        self.screen("Sound check",
                    "Put on your headphones.\n\n"
                    "Press SPACE to play the hissing noise with three clear beeps.\n"
                    "Set your volume so the noise is clearly audible but comfortable and the beeps\n"
                    "are easy to hear. Replay as often as you like.\n\n"
                    "Press ENTER when the volume is right. Do not change it after this.")
        while not self.quit_requested:
            key = self.wait(['space', 'enter'])
            if key in (None, 'enter'):
                break
            self.audio.start_noise()
            for _ in range(3):
                self.pause(0.7)
                self.audio.play_tone(core.CLEAR_TONE_DB)
                self.pause(core.CUE_S)
            self.pause(0.7)
            self.audio.stop_noise()

    def run_block(self, b: int, mod: str):
        visual = mod == 'visual'
        name = "VISUAL" if visual else "AUDITORY"
        part = f"Part {b} of 2: {name}"

        # ---- 1. calibration
        if visual:
            what = ("A faint GREEN CIRCLE (like this one, but fainter) may or may not appear\n"
                    "inside the flickering gray noise.  Did you SEE the circle?")
        else:
            what = ("A faint BEEP may or may not play while the gray square is on the screen.\n"
                    "Did you HEAR the beep?")
        self.display.set(noise=visual, shape='green_circle' if visual else None, alpha=0.5,
                         fix=not visual)
        self.screen(f"{part}  ·  calibration",
                    f"{what}\n\nNO (←)        YES (→)\n\nPress SPACE to start.")
        if not self.wait(['space']):
            return
        proc = core.ThresholdProcedure(mod, self.rng)
        self.audio.start_noise()
        self.display.set(shape=None, fix=True)
        self.pause(1.0)
        while not proc.done():
            lvl = proc.next_trial()
            label = f"{name} calibration  ·  trial {proc.i + 1} of {len(proc)}"
            ans = self.trial(mod, None, lvl, label)
            if ans is None:
                return
            yes, rt = ans
            self.data.write(block=b, modality=mod, phase='staircase', cue='', shape='',
                            target_present=int(lvl is not None),
                            level_db='' if lvl is None else round(lvl, 2),
                            response='yes' if yes else 'no', rt=round(rt, 4))
            proc.record(yes)
        lv, method = proc.levels()

        # ---- 2. conditioning and 3. test (same trials, different mix)
        if visual:
            cues = ("Each time, you will HEAR either a beep or nothing,\n"
                    "and a faint green circle may or may not appear in the noise.")
        else:
            cues = ("Each time, you will SEE either a blue circle or a purple square,\n"
                    "and a faint beep may or may not play.")
        q = "Did you SEE the green circle?" if visual else "Did you HEAR the beep?"
        cond, test, rem = self.counts
        subs = core.test_schedule(self.rng, test, rem)
        phases = [("training", core.conditioning_schedule(self.rng, cond))] + \
                 [(f"test {k} of {len(subs)}", s) for k, s in enumerate(subs, start=1)]
        ch = []
        for k, (pname, trials) in enumerate(phases):
            if k == 0:
                intro = f"{cues}\n\nAnswer every time: {q}\nNO (←)        YES (→)"
            elif k == 1:
                intro = "Same as before: answer every time.\n\n" + q
            else:
                intro = "Take a few seconds' break if you like.\n\nSame as before: " + q
            self.display.set(shape=None, fix=True)
            self.screen(f"{part}  ·  {pname}  ({len(trials)} trials)",
                        f"{intro}\n\nPress SPACE to start.")
            if not self.wait(['space']):
                return
            for i, t in enumerate(trials, start=1):
                boost = t.get('boost', 0)
                lvl = core.target_level(mod, lv, t['pct'], boost) if t['target_present'] else None
                ans = self.trial(mod, t['cue'], lvl, f"{name} {pname}  ·  trial {i} of {len(trials)}")
                if ans is None:
                    return
                yes, rt = ans
                if t['phase'] == 'test' and t['cue'] == 'plus' and not t['target_present']:
                    ch.append(yes)
                self.data.write(block=b, modality=mod, phase=t['phase'], cue=t['cue'],
                                shape=core.TARGET_CUE[mod][t['cue']],
                                target_present=t['target_present'], target_pct=t['pct'],
                                test_block=t.get('test_block', ''),
                                boost_db=boost if 'test_block' in t else '',
                                level_db='' if lvl is None else round(lvl, 2),
                                response='yes' if yes else 'no', rt=round(rt, 4),
                                threshold_db=round(lv[50], 2), fit_method=method)
        self.audio.stop_noise()
        self.display.set(noise=False, shape=None, fix=False)
        if ch:
            self.ch_rates[mod] = 100 * sum(ch) / len(ch)
        if b == 1:
            self.screen("Break", "Part 1 is done. Take a short break.\n\nPress SPACE to continue.")
            self.wait(['space'])

    def trial(self, mod: str, cue: Optional[str], lvl: Optional[float], label: str):
        """'+', then cue and target together for CUE_S, then the question. (yes, rt) or None."""
        if self.autopilot:
            self.auto_answer = self.observer.respond(mod, cue, lvl)
        self.display.set(shape=None, fix=True)
        self.screen(label, "")
        self.pause(self.rng.uniform(*FIX_S))
        if self.quit_requested:
            return None
        if mod == 'visual':
            if cue == 'plus':
                self.audio.play_tone(core.CLEAR_TONE_DB)
            self.display.set(shape='green_circle' if lvl is not None else None,
                             alpha=10 ** (lvl / 20) if lvl is not None else 0)
        else:
            self.display.set(shape=CUE_SHAPES[cue] if cue else 'frame')
            if lvl is not None:
                self.audio.play_tone(lvl)
        self.pause(core.CUE_S)
        return self.ask(mod, label)

    def ask(self, mod: str, label: str):
        """Question screen. Returns (yes, rt) or None if the participant quit."""
        self.display.set(shape=None, fix=True)
        q = "Did you see the image?" if mod == 'visual' else "Did you hear the tone?"
        self.screen(label, f"{q}\n\nNO (←)          YES (→)")
        t0 = time.perf_counter()
        key = self.wait(['no', 'yes'])
        if key is None:
            return None
        self.text.config(text='')
        if self.autopilot:
            return self.auto_answer
        return key == 'yes', time.perf_counter() - t0

    def save_and_upload(self) -> str:
        """End of session: file a stopped-early session under data/test/, then upload. Returns a status line."""
        path = self.data.path
        if self.quit_requested and path.parent.resolve() == DATA.resolve():
            (DATA / 'test').mkdir(exist_ok=True)
            path = path.rename(DATA / 'test' / path.name)    # stopped early: keep it out of the analysis
            self.data.path = path
        if self.autopilot or self.args.no_upload:
            return "Not uploaded (test run)."
        self.screen("Saving", "Uploading your data file to GitHub…")
        try:
            return f"Uploaded to GitHub: {upload(path)}"
        except UploadError as e:
            return (f"NOT uploaded to GitHub: {e}\nYour data file is safe on this computer. "
                    "Upload it later with:  python3 mh_task.py --upload")

    def show_end(self):
        n = self.data.trial if self.data else 0
        status = self.save_and_upload() if self.data else ""
        print(status, flush=True)
        rates = "\n".join(f"{m.title()}: you said YES on {r:.0f} % of the trials with no target "
                          "after the predictive cue." for m, r in self.ch_rates.items())
        self.display.set(noise=False, shape=None, fix=False)
        self.screen("Session ended early" if self.quit_requested else "All done. Thank you!",
                    f"Trials saved: {n}\n\n{rates}\n\nYour data file:\n"
                    f"{self.data.path if self.data else ''}\n\n{status}\n\n"
                    "Please don't tell classmates what the task is about until everyone has done it.")
        tk.Button(self.frame, text="Close", width=12, command=self.root.destroy).pack(pady=10)
        if self.autopilot:
            self.root.after(300, self.root.destroy)

    # ------------------------------------------------------------------ input
    KEYMAP = {'Left': 'no', 'Right': 'yes', 'space': 'space', 'Return': 'enter'}

    def on_key(self, event):
        self.response = self.KEYMAP.get(event.keysym)

    def wait(self, choices: List[str]) -> Optional[str]:
        self.response = None
        if self.autopilot:
            if 'yes' in choices:
                pick = 'yes' if self.auto_answer[0] else 'no'
            elif 'enter' in choices:
                pick = 'enter'
            else:
                pick = choices[0]
            self.root.after(int(400 / self.speed), lambda: setattr(self, 'response', pick))
        while not self.quit_requested:
            if self.response in choices:
                return self.response
            self.display.tick()
            self.root.update()
            time.sleep(0.003)
        return None

    def pause(self, seconds: float):
        end = time.perf_counter() + seconds / self.speed
        while time.perf_counter() < end and not self.quit_requested:
            self.display.tick()
            self.root.update()
            time.sleep(0.003)

    def request_quit(self):
        if self.data is None or self.data.f.closed:
            self.root.destroy()
        elif messagebox.askyesno("Quit", "Quit the task?\n\nEverything up to now is already saved."):
            self.quit_requested = True
            self.audio.stop_all()

    def run(self):
        self.root.mainloop()

    @property
    def counts(self):
        """(conditioning, test, reminder) trial counts."""
        if self.args.short:
            return (SHORT_COND, SHORT_TEST, SHORT_REMINDERS)
        return (core.COND_COUNTS, core.TEST_COUNTS, core.REMINDER_COUNTS)


def main():
    p = argparse.ArgumentParser(description="Multisensory conditioned hallucination task")
    p.add_argument('--participant', help="participant ID (default: a random anonymous ID)")
    p.add_argument('--order', choices=['visual', 'auditory', 'random'], default='random',
                   help="which block comes first (default: random, for counterbalancing)")
    p.add_argument('--short', action='store_true', help="demo: 20 training + 4x5 test trials per block")
    p.add_argument('--data-dir', help="where to save (default ../data/, or ../data/test/ with --autopilot or --short)")
    p.add_argument('--seed', type=int)
    p.add_argument('--autopilot', action='store_true', help="a simulated participant answers (testing)")
    p.add_argument('--speed', type=float, default=1.0, help="autopilot: run this many times faster")
    p.add_argument('--sound', action='store_true', help="autopilot: play sound too")
    p.add_argument('--upload', action='store_true',
                   help="upload the data files in data/ that are not on GitHub yet, then exit")
    p.add_argument('--no-upload', action='store_true', help="do not upload at the end of the session")
    args = p.parse_args()
    if args.upload:
        sys.exit(1 if upload_all() else 0)
    if not args.data_dir:
        args.data_dir = str(DATA / 'test' if (args.autopilot or args.short) else DATA)
    TaskGUI(args).run()


if __name__ == '__main__':
    main()
