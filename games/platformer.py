"""Super Plumber Bros — a Mario-style side-scrolling platformer.

Arrows/AD to run, Space/Up/W to jump (hold for higher). Stomp enemies,
bump ?-blocks for coins, break bricks, dodge the pits, reach the flag.
"""
import math

import pygame

TILE = 48
LEVEL_H = 15
LEVEL_W = 170

GRAVITY = 0.55
MAX_FALL = 15.0
ACCEL = 0.55
FRICTION = 0.80
MAX_SPEED = 5.5
JUMP_V = -13.0
JUMP_CUT = -4.5
STOMP_BOUNCE = -8.5
ENEMY_SPEED = 1.3
START_LIVES = 3

SOLID = set("XB?UT|")

SKY = (98, 150, 252)
GROUND_C = (196, 92, 34)
GROUND_DARK = (130, 56, 16)
BRICK_C = (176, 82, 48)
QBLOCK_C = (236, 172, 32)
USED_C = (150, 122, 92)
PIPE_C = (52, 160, 60)
PIPE_DARK = (24, 100, 32)
COIN_C = (252, 208, 40)
TEXT = (255, 255, 255)


def build_level():
    grid = [[" "] * LEVEL_W for _ in range(LEVEL_H)]
    enemy_cols = []

    def fill(x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x] = ch

    def ground(x0, x1):
        fill(x0, 13, x1, 14, "X")

    def pipe(x, h):
        for i in range(h):
            row = 12 - i
            ch = "T" if i == h - 1 else "|"
            grid[row][x] = ch
            grid[row][x + 1] = ch

    def bricks(x0, x1, y):
        fill(x0, y, x1, y, "B")

    def stairs_up(x, n):
        for i in range(n):
            fill(x + i, 12 - i, x + i, 12, "X")

    def stairs_down(x, n):
        for i in range(n):
            fill(x + i, 12 - (n - 1 - i), x + i, 12, "X")

    # --- section 1: warm-up ---
    ground(0, 44)
    grid[9][10] = "?"
    pipe(14, 2)
    bricks(18, 22, 9)
    grid[9][20] = "?"
    fill(19, 6, 21, 6, "C")
    pipe(24, 3)
    bricks(32, 34, 9)
    grid[9][33] = "?"
    enemy_cols += [17, 29, 36]

    # --- section 2: first pit + high bricks ---
    fill(45, 11, 47, 11, "C")            # coin arc over the pit
    ground(48, 78)
    bricks(51, 55, 9)
    grid[9][52] = "?"
    grid[9][54] = "?"
    bricks(57, 65, 6)
    fill(58, 5, 64, 5, "C")
    pipe(70, 2)
    enemy_cols += [53, 61, 62, 74]

    # --- section 3: pyramid + block alley ---
    fill(79, 10, 82, 10, "C")
    ground(83, 132)
    stairs_up(86, 4)
    stairs_down(90, 4)
    bricks(97, 101, 9)
    grid[9][98] = "?"
    grid[9][100] = "?"
    pipe(104, 3)
    bricks(110, 114, 9)
    fill(110, 8, 114, 8, "C")
    enemy_cols += [96, 107, 112, 117, 121]

    # --- section 4: final pit, staircase, flag & castle ---
    fill(133, 10, 136, 10, "C")
    ground(137, 169)
    stairs_up(150, 8)
    fill(162, 4, 162, 12, "F")
    bricks(165, 168, 12)
    bricks(166, 167, 11)
    enemy_cols += [141, 145]

    return grid, enemy_cols


def _solid_hits(grid, rect):
    x0 = max(0, rect.left // TILE)
    x1 = min(LEVEL_W - 1, (rect.right - 1) // TILE)
    y0 = max(0, rect.top // TILE)
    y1 = min(LEVEL_H - 1, (rect.bottom - 1) // TILE)
    return [(tx, ty) for ty in range(y0, y1 + 1) for tx in range(x0, x1 + 1)
            if grid[ty][tx] in SOLID]


class Player:
    W, H = 34, 44

    def __init__(self, x, y):
        self.start = (x, y)
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.invuln = 0

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.W, self.H)

    def respawn(self):
        self.x, self.y = self.start
        self.vx = self.vy = 0.0
        self.invuln = 90

    def update(self, grid, keys, bump):
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        if left and not right:
            self.vx -= ACCEL
            self.facing = -1
        elif right and not left:
            self.vx += ACCEL
            self.facing = 1
        else:
            self.vx *= FRICTION
            if abs(self.vx) < 0.1:
                self.vx = 0.0
        self.vx = max(-MAX_SPEED, min(MAX_SPEED, self.vx))

        # horizontal move + collide
        self.x += self.vx
        self.x = max(0.0, min(self.x, LEVEL_W * TILE - self.W))
        rect = self.rect()
        for tx, ty in _solid_hits(grid, rect):
            trect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
            if not rect.colliderect(trect):
                continue
            if self.vx > 0:
                rect.right = trect.left
            elif self.vx < 0:
                rect.left = trect.right
            self.x = float(rect.x)
        if _solid_hits(grid, self.rect()) and self.vx:
            self.vx = 0.0

        # vertical move + collide
        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        self.y += self.vy
        self.on_ground = False
        rect = self.rect()
        hits = _solid_hits(grid, rect)
        if hits:
            if self.vy > 0:
                top_row = min(ty for _, ty in hits)
                self.y = float(top_row * TILE - self.H)
                self.vy = 0.0
                self.on_ground = True
            elif self.vy < 0:
                low_row = max(ty for _, ty in hits)
                row_hits = [t for t in hits if t[1] == low_row]
                best = max(row_hits, key=lambda t: min(rect.right, (t[0] + 1) * TILE)
                           - max(rect.left, t[0] * TILE))
                self.y = float((low_row + 1) * TILE)
                self.vy = 0.0
                bump(*best)

        if self.invuln:
            self.invuln -= 1


class Enemy:
    W, H = 40, 38

    def __init__(self, col):
        self.x = float(col * TILE + 4)
        self.y = float(13 * TILE - self.H)
        self.vx = -ENEMY_SPEED
        self.vy = 0.0
        self.active = False
        self.squash = 0
        self.dead = False

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.W, self.H)

    def update(self, grid, cam_x, view_w):
        if not self.active:
            if self.x < cam_x + view_w + 120:
                self.active = True
            return
        if self.squash:
            self.squash -= 1
            if self.squash == 0:
                self.dead = True
            return

        self.x += self.vx
        rect = self.rect()
        for tx, ty in _solid_hits(grid, rect):
            trect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
            if not rect.colliderect(trect):
                continue
            if self.vx > 0:
                rect.right = trect.left
            else:
                rect.left = trect.right
            self.x = float(rect.x)
            self.vx = -self.vx

        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        self.y += self.vy
        rect = self.rect()
        hits = _solid_hits(grid, rect)
        if hits and self.vy > 0:
            self.y = float(min(ty for _, ty in hits) * TILE - self.H)
            self.vy = 0.0
        if self.y > LEVEL_H * TILE + 100:
            self.dead = True


def _draw_shadow_text(screen, font, text, pos, color=TEXT):
    screen.blit(font.render(text, True, (20, 20, 40)), (pos[0] + 2, pos[1] + 2))
    screen.blit(font.render(text, True, color), pos)


def _draw_tile(screen, grid, tx, ty, sx, sy, ticks, qmark):
    ch = grid[ty][tx]
    r = pygame.Rect(sx, sy, TILE, TILE)
    if ch == "X":
        pygame.draw.rect(screen, GROUND_C, r)
        pygame.draw.rect(screen, GROUND_DARK, r, 2)
        pygame.draw.line(screen, GROUND_DARK, (sx, sy + 23), (sx + TILE, sy + 23), 2)
        pygame.draw.line(screen, GROUND_DARK, (sx + 24, sy), (sx + 24, sy + 23), 2)
        pygame.draw.line(screen, GROUND_DARK, (sx + 12, sy + 25), (sx + 12, sy + TILE), 2)
    elif ch == "B":
        pygame.draw.rect(screen, BRICK_C, r)
        pygame.draw.rect(screen, (90, 40, 24), r, 2)
        pygame.draw.line(screen, (90, 40, 24), (sx, sy + 15), (sx + TILE, sy + 15), 2)
        pygame.draw.line(screen, (90, 40, 24), (sx, sy + 31), (sx + TILE, sy + 31), 2)
        pygame.draw.line(screen, (90, 40, 24), (sx + 16, sy), (sx + 16, sy + 15), 2)
        pygame.draw.line(screen, (90, 40, 24), (sx + 32, sy + 15), (sx + 32, sy + 31), 2)
        pygame.draw.line(screen, (90, 40, 24), (sx + 16, sy + 31), (sx + 16, sy + TILE), 2)
    elif ch == "?":
        pygame.draw.rect(screen, QBLOCK_C, r)
        pygame.draw.rect(screen, (150, 90, 10), r, 3)
        screen.blit(qmark, qmark.get_rect(center=r.center))
        for dx, dy in ((6, 6), (TILE - 6, 6), (6, TILE - 6), (TILE - 6, TILE - 6)):
            pygame.draw.circle(screen, (150, 90, 10), (sx + dx, sy + dy), 2)
    elif ch == "U":
        pygame.draw.rect(screen, USED_C, r)
        pygame.draw.rect(screen, (100, 78, 56), r, 3)
        for dx, dy in ((6, 6), (TILE - 6, 6), (6, TILE - 6), (TILE - 6, TILE - 6)):
            pygame.draw.circle(screen, (100, 78, 56), (sx + dx, sy + dy), 2)
    elif ch in "T|":
        body = pygame.Rect(sx + 2, sy, TILE - 4, TILE)
        pygame.draw.rect(screen, PIPE_C, body)
        pygame.draw.rect(screen, PIPE_DARK, body, 2)
        pygame.draw.line(screen, (120, 220, 120), (sx + 8, sy), (sx + 8, sy + TILE), 4)
        if ch == "T" and (ty == 0 or grid[ty - 1][tx] not in "T|"):
            lip = pygame.Rect(sx - 3, sy, TILE + 6, 14)
            pygame.draw.rect(screen, PIPE_C, lip)
            pygame.draw.rect(screen, PIPE_DARK, lip, 2)
    elif ch == "C":
        bob = math.sin(ticks * 0.005 + tx) * 3
        cx, cy = sx + TILE // 2, int(sy + TILE // 2 + bob)
        pygame.draw.circle(screen, COIN_C, (cx, cy), 11)
        pygame.draw.circle(screen, (200, 150, 20), (cx, cy), 11, 2)
        pygame.draw.circle(screen, (200, 150, 20), (cx, cy), 5, 2)
    elif ch == "F":
        px = sx + TILE // 2
        pygame.draw.line(screen, (200, 205, 210), (px, sy), (px, sy + TILE), 5)
        if ty > 0 and grid[ty - 1][tx] != "F":  # topmost pole tile
            pygame.draw.circle(screen, COIN_C, (px, sy + 2), 7)
            pygame.draw.polygon(screen, (40, 180, 70),
                                [(px - 2, sy + 8), (px - 34, sy + 20), (px - 2, sy + 32)])


def _draw_player(screen, rect, facing, invuln, frame, moving, on_ground):
    if invuln and invuln % 8 < 4:
        return
    x, y, w, h = rect.x, rect.y, rect.w, rect.h
    RED = (220, 50, 40)
    SKIN = (252, 190, 150)
    BLUE = (44, 84, 200)
    pygame.draw.rect(screen, RED, (x + 2, y, w - 4, 10), border_radius=3)
    brim_x = x + w - 16 if facing > 0 else x + 2
    pygame.draw.rect(screen, RED, (brim_x, y + 8, 14, 4))
    pygame.draw.rect(screen, SKIN, (x + 4, y + 10, w - 8, 13))
    eye_x = x + w - 13 if facing > 0 else x + 8
    pygame.draw.rect(screen, (30, 30, 40), (eye_x, y + 13, 4, 6))
    pygame.draw.rect(screen, BLUE, (x + 2, y + 23, w - 4, h - 33), border_radius=3)
    pygame.draw.circle(screen, COIN_C, (x + 9, y + 27), 2)
    pygame.draw.circle(screen, COIN_C, (x + w - 9, y + 27), 2)
    step = (frame // 6) % 2 if (moving and on_ground) else 0
    pygame.draw.rect(screen, (70, 40, 20), (x + 3, y + h - 10 + (2 if step else 0), 12, 10 - (2 if step else 0)))
    pygame.draw.rect(screen, (70, 40, 20), (x + w - 15, y + h - 10 + (0 if step else 2), 12, 10 - (0 if step else 2)))


def _draw_enemy(screen, rect, squash, frame):
    if squash:
        flat = pygame.Rect(rect.x - 3, rect.bottom - 14, rect.w + 6, 14)
        pygame.draw.ellipse(screen, (150, 78, 40), flat)
        return
    body = pygame.Rect(rect.x, rect.y + 4, rect.w, rect.h - 8)
    pygame.draw.ellipse(screen, (160, 84, 44), body)
    step = (frame // 8) % 2
    pygame.draw.ellipse(screen, (60, 34, 16),
                        (rect.x + 2 + (3 if step else 0), rect.bottom - 8, 14, 8))
    pygame.draw.ellipse(screen, (60, 34, 16),
                        (rect.right - 16 - (3 if step else 0), rect.bottom - 8, 14, 8))
    for ex in (rect.x + 10, rect.right - 10):
        pygame.draw.circle(screen, (255, 255, 255), (ex, rect.y + 14), 6)
        pygame.draw.circle(screen, (30, 30, 30), (ex, rect.y + 16), 3)
    pygame.draw.line(screen, (60, 34, 16), (rect.x + 5, rect.y + 6), (rect.x + 15, rect.y + 10), 3)
    pygame.draw.line(screen, (60, 34, 16), (rect.right - 5, rect.y + 6), (rect.right - 15, rect.y + 10), 3)


def _play(screen, clock, fonts):
    sw, sh = screen.get_size()
    hud_font, big_font, small_font = fonts
    qmark = pygame.font.Font(None, 44)
    qmark.set_bold(True)
    qmark = qmark.render("?", True, (120, 70, 10))

    grid, enemy_cols = build_level()
    player = Player(2 * TILE + 7, 13 * TILE - Player.H)
    enemies = [Enemy(c) for c in enemy_cols]
    effects = []  # rising coin/brick pops: [x, y, life]
    score = 0
    coins = 0
    lives = START_LIVES
    state = "play"  # play | dead | won
    frame = 0
    level_px = LEVEL_W * TILE

    def bump(tx, ty):
        nonlocal score, coins
        ch = grid[ty][tx]
        if ch == "?":
            grid[ty][tx] = "U"
            coins += 1
            score += 100
            effects.append([tx * TILE + TILE // 2, ty * TILE, 30, COIN_C])
        elif ch == "B":
            grid[ty][tx] = " "
            score += 50
            effects.append([tx * TILE + TILE // 2, ty * TILE, 20, BRICK_C])

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.key == pygame.K_r and state != "play":
                    return "restart"
                if state == "play" and event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    if player.on_ground:
                        player.vy = JUMP_V
                        player.on_ground = False
            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    if player.vy < JUMP_CUT:
                        player.vy = JUMP_CUT

        cam_x = int(max(0, min(player.x + Player.W / 2 - sw / 2, level_px - sw)))

        if state == "play":
            frame += 1
            keys = pygame.key.get_pressed()
            player.update(grid, keys, bump)

            for e in enemies:
                e.update(grid, cam_x, sw)
            enemies = [e for e in enemies if not e.dead]

            # touching tiles: coins and the flag
            prect = player.rect()
            for tx, ty in [(tx, ty)
                           for ty in range(max(0, prect.top // TILE),
                                           min(LEVEL_H - 1, (prect.bottom - 1) // TILE) + 1)
                           for tx in range(max(0, prect.left // TILE),
                                           min(LEVEL_W - 1, (prect.right - 1) // TILE) + 1)]:
                if grid[ty][tx] == "C":
                    grid[ty][tx] = " "
                    coins += 1
                    score += 100
                    effects.append([tx * TILE + TILE // 2, ty * TILE, 25, COIN_C])
                elif grid[ty][tx] == "F" and state == "play":
                    state = "won"
                    score += 1000

            # enemy contact
            for e in enemies:
                if not e.active or e.squash:
                    continue
                erect = e.rect()
                if not prect.colliderect(erect):
                    continue
                if player.vy > 0 and prect.bottom <= erect.top + 22:
                    e.squash = 25
                    player.vy = STOMP_BOUNCE
                    score += 100
                    effects.append([erect.centerx, erect.top, 20, (255, 255, 255)])
                elif player.invuln == 0:
                    lives -= 1
                    if lives <= 0:
                        state = "dead"
                    else:
                        player.invuln = 120
                        player.vy = -8
                        player.vx = 5.0 if prect.centerx >= erect.centerx else -5.0

            # fell into a pit
            if player.y > LEVEL_H * TILE:
                lives -= 1
                if lives <= 0:
                    state = "dead"
                else:
                    player.respawn()

            for fx in effects:
                fx[1] -= 2
                fx[2] -= 1
            effects = [fx for fx in effects if fx[2] > 0]

        # ---------- draw ----------
        screen.fill(SKY)
        ticks = pygame.time.get_ticks()
        for hx in range(0, level_px, 600):  # distant hills
            x = hx - int(cam_x * 0.6)
            if -400 < x < sw + 100:
                pygame.draw.ellipse(screen, (74, 160, 74), (x, 13 * TILE - 90, 380, 200))
        for cx in range(0, level_px, 420):  # clouds
            x = cx - int(cam_x * 0.4)
            y = 70 + (cx * 7 // 420) % 110
            if -200 < x < sw + 100:
                for dx, dy, rad in ((0, 0, 26), (26, -8, 30), (54, 0, 24)):
                    pygame.draw.circle(screen, (250, 250, 252), (x + dx, y + dy), rad)

        tx0 = cam_x // TILE
        for ty in range(LEVEL_H):
            for tx in range(tx0, min(LEVEL_W, tx0 + sw // TILE + 2)):
                if grid[ty][tx] != " ":
                    _draw_tile(screen, grid, tx, ty, tx * TILE - cam_x, ty * TILE, ticks, qmark)

        for e in enemies:
            if e.active:
                r = e.rect().move(-cam_x, 0)
                if r.right > -50 and r.left < sw + 50:
                    _draw_enemy(screen, r, e.squash, frame)

        _draw_player(screen, player.rect().move(-cam_x, 0), player.facing,
                     player.invuln, frame, abs(player.vx) > 0.5, player.on_ground)

        for fx in effects:
            pygame.draw.circle(screen, fx[3], (int(fx[0] - cam_x), int(fx[1])), 7)

        _draw_shadow_text(screen, hud_font, f"SCORE {score:06d}", (24, 16))
        _draw_shadow_text(screen, hud_font, f"COINS x{coins:02d}", (sw // 2 - 90, 16))
        _draw_shadow_text(screen, hud_font, f"LIVES x{lives}", (sw - 170, 16))
        if frame < 300 and state == "play":
            _draw_shadow_text(screen, small_font,
                              "Arrows/AD: run    Space: jump    stomp baddies, reach the flag!",
                              (sw // 2 - 300, 60))

        if state != "play":
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 160))
            screen.blit(veil, (0, 0))
            won = state == "won"
            title = "COURSE CLEAR!" if won else "GAME OVER"
            color = (120, 230, 120) if won else (240, 90, 80)
            t = big_font.render(title, True, color)
            screen.blit(t, t.get_rect(center=(sw // 2, sh // 2 - 60)))
            info = hud_font.render(f"Score: {score}    Coins: {coins}", True, TEXT)
            screen.blit(info, info.get_rect(center=(sw // 2, sh // 2 + 10)))
            hint = hud_font.render("R: play again    Esc: menu", True, (180, 190, 210))
            screen.blit(hint, hint.get_rect(center=(sw // 2, sh // 2 + 64)))

        pygame.display.flip()
        clock.tick(60)


def run(screen):
    pygame.display.set_caption("VIBE ARCADE — Super Plumber Bros")
    clock = pygame.time.Clock()
    fonts = (pygame.font.Font(None, 40), pygame.font.Font(None, 92), pygame.font.Font(None, 30))
    while True:
        result = _play(screen, clock, fonts)
        if result != "restart":
            return result
