"""Snake — classic grid snake. Arrows/WASD to steer, eat apples, don't crash."""
import random
from collections import deque

import pygame

CELL = 30
COLS, ROWS = 32, 22
HUD_H = 60

BG1 = (16, 24, 16)
BG2 = (20, 30, 20)
HUD_BG = (10, 16, 10)
SNAKE = (76, 200, 80)
SNAKE_HEAD = (150, 240, 130)
APPLE = (230, 70, 60)
TEXT = (235, 240, 235)
DIM = (140, 160, 140)

START_INTERVAL = 140  # ms per step
MIN_INTERVAL = 65

_best = 0  # session best score

DIRS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}


def _free_cell(snake):
    free = [(x, y) for x in range(COLS) for y in range(ROWS) if (x, y) not in set(snake)]
    return random.choice(free) if free else None


def _draw_board(screen, snake, food, score, fonts):
    global _best
    screen.fill(HUD_BG)
    board = pygame.Rect(0, HUD_H, COLS * CELL, ROWS * CELL)
    for y in range(ROWS):
        for x in range(COLS):
            color = BG1 if (x + y) % 2 == 0 else BG2
            pygame.draw.rect(screen, color, (x * CELL, HUD_H + y * CELL, CELL, CELL))

    if food:
        fx, fy = food
        cx, cy = fx * CELL + CELL // 2, HUD_H + fy * CELL + CELL // 2
        pygame.draw.circle(screen, APPLE, (cx, cy + 2), CELL // 2 - 4)
        pygame.draw.rect(screen, (110, 70, 30), (cx - 2, cy - CELL // 2 + 2, 4, 7))
        pygame.draw.circle(screen, (255, 160, 150), (cx - 4, cy - 2), 3)

    for i, (x, y) in enumerate(snake):
        r = pygame.Rect(x * CELL + 2, HUD_H + y * CELL + 2, CELL - 4, CELL - 4)
        pygame.draw.rect(screen, SNAKE_HEAD if i == 0 else SNAKE, r, border_radius=8)
    if snake:
        hx, hy = snake[0]
        ex, ey = hx * CELL + CELL // 2, HUD_H + hy * CELL + CELL // 2
        pygame.draw.circle(screen, (20, 40, 20), (ex - 5, ey - 4), 3)
        pygame.draw.circle(screen, (20, 40, 20), (ex + 5, ey - 4), 3)

    med, small = fonts
    screen.blit(med.render(f"SCORE  {score}", True, TEXT), (16, 14))
    best = med.render(f"BEST  {max(_best, score)}", True, DIM)
    screen.blit(best, (COLS * CELL - best.get_width() - 16, 14))
    hint = small.render("Esc: menu", True, DIM)
    screen.blit(hint, hint.get_rect(midtop=(COLS * CELL // 2, 20)))
    pygame.draw.line(screen, (40, 60, 40), (0, HUD_H - 1), (COLS * CELL, HUD_H - 1))


def _overlay(screen, lines, fonts):
    big, med = fonts
    veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    veil.fill((0, 0, 0, 170))
    screen.blit(veil, (0, 0))
    cy = screen.get_height() // 2 - 40
    for i, (text, font, color) in enumerate(lines):
        surf = font.render(text, True, color)
        screen.blit(surf, surf.get_rect(center=(screen.get_width() // 2, cy + i * 54)))


def run(screen):
    global _best
    pygame.display.set_caption("VIBE ARCADE — Snake")
    clock = pygame.time.Clock()
    big = pygame.font.Font(None, 84)
    med = pygame.font.Font(None, 40)
    small = pygame.font.Font(None, 28)

    while True:  # one iteration per round; restart re-enters
        snake = deque([(8, ROWS // 2), (7, ROWS // 2), (6, ROWS // 2)])
        direction = (1, 0)
        pending = deque()
        food = _free_cell(snake)
        score = 0
        grow = 0
        interval = START_INTERVAL
        acc = 0
        state = "play"  # play | dead | win

        while state == "play":
            dt = clock.tick(60)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "menu"
                    if event.key in DIRS and len(pending) < 3:
                        pending.append(DIRS[event.key])

            acc += dt
            while acc >= interval and state == "play":
                acc -= interval
                while pending:
                    d = pending.popleft()
                    if (d[0] + direction[0], d[1] + direction[1]) != (0, 0):
                        direction = d
                        break
                head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
                body = set(snake)
                if not grow:
                    body.discard(snake[-1])  # tail moves away this step
                if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS) or head in body:
                    state = "dead"
                    break
                snake.appendleft(head)
                if grow:
                    grow -= 1
                else:
                    snake.pop()
                if head == food:
                    score += 10
                    grow += 1
                    interval = max(MIN_INTERVAL, interval - 3)
                    food = _free_cell(snake)
                    if food is None:
                        state = "win"

            _draw_board(screen, snake, food, score, (med, small))
            pygame.display.flip()

        _best = max(_best, score)
        title = "YOU WIN!" if state == "win" else "GAME OVER"
        color = (120, 230, 120) if state == "win" else (240, 90, 80)
        while True:  # game-over screen
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "menu"
                    if event.key == pygame.K_r:
                        break
            else:
                _draw_board(screen, snake, food, score, (med, small))
                _overlay(screen, [
                    (title, big, color),
                    (f"Score: {score}   Best: {_best}", med, TEXT),
                    ("R: play again    Esc: menu", med, DIM),
                ], (big, med))
                pygame.display.flip()
                clock.tick(60)
                continue
            break  # R pressed -> restart round
