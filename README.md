# VIBE ARCADE

A mini game collection written in Python with pygame-ce. Three games behind one menu:

1. **Snake** — classic grid snake, gets faster as you eat.
2. **Super Plumber Bros** — an original Mario-style side-scrolling platformer:
   run, jump, stomp enemies, bump ?-blocks, break bricks, collect coins, reach the flag.
3. **Minesweeper** — 16×16 board, 40 mines, first click always safe, chording supported.

## Run it

Double-click `run.bat`, or from a terminal:

```
venv\Scripts\python.exe main.py
```

First-time setup (if the `venv` folder doesn't exist yet):

```
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Controls

**Menu** — W/S or Up/Down to select, Enter or mouse click to play, Esc to quit.
Keys 1/2/3 jump straight into a game.

**Snake** — Arrows or WASD to steer. R to restart after game over. Esc for menu.

**Super Plumber Bros** — Arrows or A/D to run, Space/Up/W to jump (hold for a
higher jump). Stomp enemies from above; touching them otherwise costs a life
(3 lives). Falling in a pit costs a life too. R to restart after the end
screen. Esc for menu.

**Minesweeper** — Left click to reveal, right click to flag. Left or middle
click a revealed number with the right amount of flags around it to chord
(reveal its remaining neighbors). R to restart, Esc for menu.
