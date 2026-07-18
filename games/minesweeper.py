"""Minesweeper — 16x16, 40 mines. Left click: reveal, right click: flag,
left/middle click a satisfied number: chord. First click is always safe."""
import random

import pygame

GRID = 16
MINES = 40
CELL = 36

BG = (16, 22, 38)
BASE = (192, 192, 192)
REVEALED = (204, 204, 204)
BEVEL_LIGHT = (250, 250, 250)
BEVEL_DARK = (120, 120, 120)
GRID_LINE = (160, 160, 160)
TEXT = (235, 240, 250)
DIM = (150, 160, 180)

NUM_COLORS = {
    1: (30, 60, 220), 2: (30, 130, 40), 3: (205, 40, 40), 4: (25, 30, 140),
    5: (130, 30, 30), 6: (30, 130, 130), 7: (40, 40, 40), 8: (110, 110, 110),
}


class Board:
    def __init__(self):
        self.mines = set()
        self.revealed = set()
        self.flagged = set()
        self.counts = {}
        self.started = False
        self.over = None  # None | "won" | "lost"
        self.boom = None  # the mine that was clicked
        self.start_ms = 0
        self.end_ms = 0

    @staticmethod
    def neighbors(cell):
        x, y = cell
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if 0 <= nx < GRID and 0 <= ny < GRID:
                    yield nx, ny

    def _place_mines(self, safe):
        forbidden = {safe} | set(self.neighbors(safe))
        pool = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in forbidden]
        self.mines = set(random.sample(pool, MINES))
        for x in range(GRID):
            for y in range(GRID):
                self.counts[(x, y)] = sum(n in self.mines for n in self.neighbors((x, y)))
        self.started = True
        self.start_ms = pygame.time.get_ticks()

    def reveal(self, cell):
        if self.over or cell in self.revealed or cell in self.flagged:
            return
        if not self.started:
            self._place_mines(cell)
        if cell in self.mines:
            self.over = "lost"
            self.boom = cell
            self.end_ms = pygame.time.get_ticks()
            self.revealed |= self.mines
            return
        stack = [cell]
        while stack:
            c = stack.pop()
            if c in self.revealed or c in self.flagged:
                continue
            self.revealed.add(c)
            if self.counts[c] == 0:
                stack.extend(n for n in self.neighbors(c) if n not in self.revealed)
        if len(self.revealed) == GRID * GRID - MINES:
            self.over = "won"
            self.end_ms = pygame.time.get_ticks()
            self.flagged |= self.mines  # show remaining mines as flags

    def chord(self, cell):
        if self.over or cell not in self.revealed or self.counts.get(cell, 0) == 0:
            return
        flags = sum(n in self.flagged for n in self.neighbors(cell))
        if flags == self.counts[cell]:
            for n in list(self.neighbors(cell)):
                if n not in self.revealed and n not in self.flagged:
                    self.reveal(n)

    def toggle_flag(self, cell):
        if self.over or cell in self.revealed:
            return
        self.flagged ^= {cell}

    def elapsed(self):
        if not self.started:
            return 0
        end = self.end_ms if self.over else pygame.time.get_ticks()
        return min(999, (end - self.start_ms) // 1000)


def _draw_flag(screen, r):
    px = r.x + r.w // 2 - 2
    pygame.draw.line(screen, (40, 40, 40), (px, r.y + 8), (px, r.bottom - 9), 3)
    pygame.draw.polygon(screen, (220, 40, 40),
                        [(px, r.y + 8), (px - 12, r.y + 13), (px, r.y + 18)])
    pygame.draw.line(screen, (40, 40, 40), (px - 6, r.bottom - 8), (px + 6, r.bottom - 8), 3)


def _draw_mine(screen, r):
    cx, cy = r.center
    pygame.draw.circle(screen, (30, 30, 30), (cx, cy), 9)
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        pygame.draw.line(screen, (30, 30, 30),
                         (cx - dx * 12, cy - dy * 12), (cx + dx * 12, cy + dy * 12), 2)
    pygame.draw.circle(screen, (240, 240, 240), (cx - 3, cy - 3), 2)


def run(screen):
    pygame.display.set_caption("VIBE ARCADE — Minesweeper")
    clock = pygame.time.Clock()
    sw, sh = screen.get_size()
    ox = (sw - GRID * CELL) // 2
    oy = 110

    num_font = pygame.font.Font(None, 36)
    num_font.set_bold(True)
    hud_font = pygame.font.Font(None, 48)
    small = pygame.font.Font(None, 28)
    big = pygame.font.Font(None, 84)

    board = Board()

    def cell_at(pos):
        cx, cy = (pos[0] - ox) // CELL, (pos[1] - oy) // CELL
        return (cx, cy) if 0 <= cx < GRID and 0 <= cy < GRID else None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.key == pygame.K_r:
                    board = Board()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                cell = cell_at(event.pos)
                if cell:
                    if event.button == 1:
                        if cell in board.revealed:
                            board.chord(cell)
                        else:
                            board.reveal(cell)
                    elif event.button == 2:
                        board.chord(cell)
                    elif event.button == 3:
                        board.toggle_flag(cell)

        screen.fill(BG)

        # HUD
        mines_left = MINES - len(board.flagged)
        left = hud_font.render(f"MINES  {mines_left:02d}", True, TEXT)
        screen.blit(left, (ox, 40))
        right = hud_font.render(f"TIME  {board.elapsed():03d}", True, TEXT)
        screen.blit(right, (ox + GRID * CELL - right.get_width(), 40))
        hint = small.render("L: reveal    R: flag    L on number: chord    R key: restart    Esc: menu",
                            True, DIM)
        screen.blit(hint, hint.get_rect(center=(sw // 2, oy + GRID * CELL + 26)))

        # board frame
        frame = pygame.Rect(ox - 6, oy - 6, GRID * CELL + 12, GRID * CELL + 12)
        pygame.draw.rect(screen, BEVEL_DARK, frame)

        for x in range(GRID):
            for y in range(GRID):
                r = pygame.Rect(ox + x * CELL, oy + y * CELL, CELL, CELL)
                cell = (x, y)
                if cell in board.revealed:
                    color = REVEALED
                    if board.over == "lost" and cell == board.boom:
                        color = (230, 90, 80)
                    pygame.draw.rect(screen, color, r)
                    pygame.draw.rect(screen, GRID_LINE, r, 1)
                    if cell in board.mines:
                        _draw_mine(screen, r)
                    elif board.counts.get(cell, 0):
                        n = board.counts[cell]
                        surf = num_font.render(str(n), True, NUM_COLORS[n])
                        screen.blit(surf, surf.get_rect(center=r.center))
                else:
                    pygame.draw.rect(screen, BASE, r)
                    pygame.draw.polygon(screen, BEVEL_LIGHT,
                                        [r.topleft, r.topright, (r.right - 4, r.y + 4),
                                         (r.x + 4, r.y + 4), (r.x + 4, r.bottom - 4), r.bottomleft])
                    pygame.draw.polygon(screen, BEVEL_DARK,
                                        [r.bottomright, r.topright, (r.right - 4, r.y + 4),
                                         (r.right - 4, r.bottom - 4), (r.x + 4, r.bottom - 4),
                                         r.bottomleft])
                    if cell in board.flagged:
                        _draw_flag(screen, r)
                        if board.over == "lost" and cell not in board.mines:
                            pygame.draw.line(screen, (200, 30, 30), r.topleft, r.bottomright, 3)
                            pygame.draw.line(screen, (200, 30, 30), r.bottomleft, r.topright, 3)

        if board.over:
            won = board.over == "won"
            text = "CLEARED!" if won else "BOOM!"
            color = (120, 230, 120) if won else (240, 90, 80)
            surf = big.render(text, True, color)
            shadow = big.render(text, True, (0, 0, 0))
            pos = surf.get_rect(center=(sw // 2, oy + GRID * CELL // 2))
            veil = pygame.Surface((pos.w + 60, pos.h + 30), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 140))
            screen.blit(veil, veil.get_rect(center=pos.center))
            screen.blit(shadow, pos.move(3, 3))
            screen.blit(surf, pos)

        pygame.display.flip()
        clock.tick(60)
