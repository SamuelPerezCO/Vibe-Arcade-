"""VIBE ARCADE — a mini game collection.

Run with:  venv\\Scripts\\python.exe main.py

Games:
  1. Snake
  2. Super Plumber Bros (a Mario-style platformer)
  3. Minesweeper
"""
import pygame

from games import snake, platformer, minesweeper

WIDTH, HEIGHT = 960, 720

BG = (16, 22, 38)
CARD = (30, 40, 66)
CARD_SEL = (48, 64, 104)
BORDER_SEL = (255, 200, 60)
TEXT = (235, 240, 250)
DIM = (150, 160, 180)


def _card_rects(count):
    w, h, gap = 560, 92, 22
    x = (WIDTH - w) // 2
    y0 = 250
    return [pygame.Rect(x, y0 + i * (h + gap), w, h) for i in range(count)]


def _hit(rects, pos):
    for i, r in enumerate(rects):
        if r.collidepoint(pos):
            return i
    return None


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    title_font = pygame.font.Font(None, 100)
    item_font = pygame.font.Font(None, 54)
    desc_font = pygame.font.Font(None, 30)
    hint_font = pygame.font.Font(None, 30)

    items = [
        ("SNAKE", "Eat, grow, don't crash", snake.run),
        ("SUPER PLUMBER BROS", "Run, jump and stomp to the flag", platformer.run),
        ("MINESWEEPER", "16 x 16 board, 40 mines", minesweeper.run),
        ("QUIT", "See you next time", None),
    ]
    rects = _card_rects(len(items))
    selected = 0

    while True:
        pygame.display.set_caption("VIBE ARCADE")
        launch = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(items)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    launch = selected
                elif event.key == pygame.K_ESCAPE:
                    return
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    launch = event.key - pygame.K_1
            elif event.type == pygame.MOUSEMOTION:
                hit = _hit(rects, event.pos)
                if hit is not None:
                    selected = hit
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                launch = _hit(rects, event.pos)

        if launch is not None:
            fn = items[launch][2]
            if fn is None:
                return
            if fn(screen) == "quit":
                return
            pygame.event.clear()

        screen.fill(BG)
        for i in range(0, HEIGHT, 4):  # subtle scanline texture
            pygame.draw.line(screen, (20, 27, 46), (0, i), (WIDTH, i))

        title = title_font.render("VIBE ARCADE", True, (255, 210, 70))
        shadow = title_font.render("VIBE ARCADE", True, (90, 60, 10))
        screen.blit(shadow, shadow.get_rect(center=(WIDTH // 2 + 4, 124)))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))
        sub = desc_font.render("pick a game", True, DIM)
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 180)))

        for i, (name, desc, _) in enumerate(items):
            r = rects[i]
            sel = i == selected
            pygame.draw.rect(screen, CARD_SEL if sel else CARD, r, border_radius=14)
            if sel:
                pygame.draw.rect(screen, BORDER_SEL, r, width=3, border_radius=14)
            label = item_font.render(name, True, TEXT if sel else DIM)
            screen.blit(label, (r.x + 28, r.y + 14))
            if desc:
                d = desc_font.render(desc, True, DIM)
                screen.blit(d, (r.x + 28, r.y + 56))

        hint = hint_font.render(
            "W/S or Up/Down: select    Enter or click: play    Esc: quit", True, DIM
        )
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 36)))

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
    pygame.quit()
