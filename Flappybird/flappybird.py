import pygame
import random
import sys

# ─── Constants ────────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 400, 600
FPS = 60

# Colors
SKY        = (113, 197, 207)
GROUND_COL = ( 84, 156,  84)
DIRT_COL   = (222, 184, 135)
PIPE_COL   = ( 92, 184,  92)
PIPE_DARK  = ( 60, 140,  60)
BIRD_Y_COL = (255, 215,   0)
BIRD_W_COL = (255, 255, 255)
BIRD_E_COL = (  0,   0,   0)
BIRD_B_COL = (255, 140,   0)
WHITE      = (255, 255, 255)
BLACK      = (  0,   0,   0)
SCORE_COL  = (255, 255, 255)
SHADOW_COL = ( 50,  50,  50)

# Physics
GRAVITY      = 0.45
FLAP_STR     = -8.5
MAX_FALL     = 12

# Pipe
PIPE_W       = 70
PIPE_GAP     = 160
PIPE_SPEED   = 3
PIPE_FREQ    = 90   # frames between pipes

# Ground
GROUND_H     = 80
GROUND_Y     = SCREEN_H - GROUND_H

# Bird
BIRD_W, BIRD_H = 40, 30
BIRD_START_X   = 100
BIRD_START_Y   = SCREEN_H // 2


# ─── Helper: draw pixel bird ──────────────────────────────────────────────────
def draw_bird(surface, x, y, angle):
    """Draw a hand-crafted bird shape centered at (x, y), rotated by angle."""
    bird_surf = pygame.Surface((BIRD_W, BIRD_H), pygame.SRCALPHA)

    # Body
    pygame.draw.ellipse(bird_surf, BIRD_Y_COL, (4, 6, 32, 20))
    # Wing
    wing_y = 14 if angle < -10 else (10 if angle > 20 else 12)
    pygame.draw.ellipse(bird_surf, BIRD_W_COL, (8, wing_y, 18, 10))
    # Eye
    pygame.draw.circle(bird_surf, BIRD_W_COL, (28, 10), 6)
    pygame.draw.circle(bird_surf, BIRD_E_COL, (30, 10), 3)
    pygame.draw.circle(bird_surf, WHITE,       (31,  9), 1)
    # Beak
    beak = [(34, 11), (40, 13), (34, 15)]
    pygame.draw.polygon(bird_surf, BIRD_B_COL, beak)

    rotated = pygame.transform.rotate(bird_surf, -angle)
    rect = rotated.get_rect(center=(x, y))
    surface.blit(rotated, rect)


# ─── Helper: draw pipe ────────────────────────────────────────────────────────
def draw_pipe(surface, x, top_h, gap):
    """Draw top & bottom pipe at x."""
    bot_y  = top_h + gap
    bot_h  = GROUND_Y - bot_y
    cap_w  = PIPE_W + 10
    cap_h  = 24

    # Top pipe body
    pygame.draw.rect(surface, PIPE_COL,  (x, 0, PIPE_W, top_h))
    # Top pipe cap
    pygame.draw.rect(surface, PIPE_COL,  (x - 5, top_h - cap_h, cap_w, cap_h))
    # Top pipe shading
    pygame.draw.rect(surface, PIPE_DARK, (x, 0, 8, top_h))
    pygame.draw.rect(surface, PIPE_DARK, (x - 5, top_h - cap_h, 8, cap_h))

    # Bottom pipe body
    pygame.draw.rect(surface, PIPE_COL,  (x, bot_y, PIPE_W, bot_h))
    # Bottom pipe cap
    pygame.draw.rect(surface, PIPE_COL,  (x - 5, bot_y, cap_w, cap_h))
    # Bottom pipe shading
    pygame.draw.rect(surface, PIPE_DARK, (x, bot_y, 8, bot_h))
    pygame.draw.rect(surface, PIPE_DARK, (x - 5, bot_y, 8, cap_h))


# ─── Helper: draw ground ──────────────────────────────────────────────────────
def draw_ground(surface, offset):
    pygame.draw.rect(surface, GROUND_COL, (0, GROUND_Y,     SCREEN_W, 20))
    pygame.draw.rect(surface, DIRT_COL,   (0, GROUND_Y + 20, SCREEN_W, GROUND_H - 20))
    # Scrolling grass tufts
    for i in range(-1, SCREEN_W // 20 + 2):
        gx = (i * 20 - offset % 20)
        pygame.draw.line(surface, (60, 120, 60), (gx, GROUND_Y), (gx - 4, GROUND_Y - 6), 2)
        pygame.draw.line(surface, (60, 120, 60), (gx, GROUND_Y), (gx + 4, GROUND_Y - 6), 2)


# ─── Helper: draw background clouds ──────────────────────────────────────────
def draw_bg(surface, offset):
    surface.fill(SKY)
    cloud_positions = [(80, 80), (230, 60), (330, 120), (30, 150), (290, 180)]
    for cx, cy in cloud_positions:
        rx = (cx - offset * 0.3) % (SCREEN_W + 100) - 50
        for dx, dy, r in [(0, 0, 22), (22, -8, 18), (-22, -6, 16), (0, -14, 14)]:
            pygame.draw.circle(surface, WHITE, (int(rx + dx), cy + dy), r)


# ─── Draw text with shadow ────────────────────────────────────────────────────
def draw_text(surface, text, font, color, cx, cy):
    shadow = font.render(text, True, SHADOW_COL)
    main   = font.render(text, True, color)
    surface.blit(shadow, shadow.get_rect(center=(cx + 2, cy + 2)))
    surface.blit(main,   main.get_rect(center=(cx, cy)))


# ─── Collision ────────────────────────────────────────────────────────────────
def get_bird_rect(bx, by):
    return pygame.Rect(bx - 16, by - 12, 32, 24)

def pipe_rects(px, top_h, gap):
    bot_y = top_h + gap
    top_rect = pygame.Rect(px - 5, 0,     PIPE_W + 10, top_h)
    bot_rect = pygame.Rect(px - 5, bot_y, PIPE_W + 10, GROUND_Y - bot_y)
    return top_rect, bot_rect


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Flappy Bird")
    clock  = pygame.time.Clock()

    font_big  = pygame.font.SysFont("Arial", 52, bold=True)
    font_mid  = pygame.font.SysFont("Arial", 32, bold=True)
    font_sml  = pygame.font.SysFont("Arial", 22)

    # ── State machine: "menu" | "playing" | "dead" ──
    state = "menu"

    def reset():
        return {
            "bird_y":    float(BIRD_START_Y),
            "vel":       0.0,
            "angle":     0.0,
            "pipes":     [],       # list of [x, top_h, scored]
            "frame":     0,
            "ground_x":  0,
            "score":     0,
            "best":      data["best"],
            "dead_timer": 0,
        }

    data = {"best": 0}
    g    = reset()

    def flap():
        g["vel"] = FLAP_STR

    while True:
        # ── Events ──
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                key = getattr(event, "key", None)
                if key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()

                if state == "menu":
                    state = "playing"
                    flap()

                elif state == "playing":
                    flap()

                elif state == "dead" and g["dead_timer"] > 40:
                    data["best"] = g["best"]
                    g = reset()
                    state = "menu"

        # ── Update ──
        if state == "playing":
            g["frame"] += 1
            g["ground_x"] = (g["ground_x"] + PIPE_SPEED) % 20

            # Gravity
            g["vel"] = min(g["vel"] + GRAVITY, MAX_FALL)
            g["bird_y"] += g["vel"]

            # Angle
            target_angle = max(-30, min(90, g["vel"] * 6))
            g["angle"] += (target_angle - g["angle"]) * 0.2

            # Spawn pipes
            if g["frame"] % PIPE_FREQ == 0:
                top_h = random.randint(60, GROUND_Y - PIPE_GAP - 60)
                g["pipes"].append([SCREEN_W + 10, top_h, False])

            # Move pipes & score
            for p in g["pipes"]:
                p[0] -= PIPE_SPEED
                if not p[2] and p[0] + PIPE_W < BIRD_START_X:
                    p[2] = True
                    g["score"] += 1
                    if g["score"] > g["best"]:
                        g["best"] = g["score"]
            g["pipes"] = [p for p in g["pipes"] if p[0] > -PIPE_W - 20]

            # Collision
            bird_rect = get_bird_rect(BIRD_START_X, int(g["bird_y"]))
            hit = g["bird_y"] >= GROUND_Y - 10 or g["bird_y"] < 0
            if not hit:
                for p in g["pipes"]:
                    tr, br = pipe_rects(p[0], p[1], PIPE_GAP)
                    if bird_rect.colliderect(tr) or bird_rect.colliderect(br):
                        hit = True; break
            if hit:
                state = "dead"
                g["dead_timer"] = 0

        elif state == "dead":
            g["dead_timer"] += 1
            # Bird falls to ground
            g["vel"] = min(g["vel"] + GRAVITY, MAX_FALL)
            if g["bird_y"] < GROUND_Y - 10:
                g["bird_y"] += g["vel"]
            g["angle"] = min(g["angle"] + 5, 90)

        # ── Draw ──
        draw_bg(screen, g["frame"] if state == "playing" else 0)

        for p in g["pipes"]:
            draw_pipe(screen, int(p[0]), p[1], PIPE_GAP)

        draw_ground(screen, g["ground_x"] * (20 / PIPE_SPEED) if state == "playing" else 0)
        draw_bird(screen, BIRD_START_X, int(g["bird_y"]), g["angle"])

        # ── HUD ──
        if state == "playing":
            draw_text(screen, str(g["score"]), font_big, WHITE, SCREEN_W // 2, 60)

        elif state == "menu":
            # Panel
            panel = pygame.Surface((300, 160), pygame.SRCALPHA)
            panel.fill((0, 0, 0, 120))
            screen.blit(panel, (50, 200))
            draw_text(screen, "FLAPPY BIRD", font_mid, (255, 220,  50), SCREEN_W // 2, 240)
            draw_text(screen, "Press SPACE or tap",   font_sml, WHITE, SCREEN_W // 2, 290)
            draw_text(screen, "to start!",             font_sml, WHITE, SCREEN_W // 2, 318)
            if g["best"] > 0:
                draw_text(screen, f"Best: {g['best']}", font_sml, (255, 220, 50), SCREEN_W // 2, 348)

        elif state == "dead":
            panel = pygame.Surface((300, 200), pygame.SRCALPHA)
            panel.fill((0, 0, 0, 150))
            screen.blit(panel, (50, 180))
            draw_text(screen, "GAME OVER",          font_mid, (255,  80,  80), SCREEN_W // 2, 220)
            draw_text(screen, f"Score: {g['score']}", font_mid, WHITE,         SCREEN_W // 2, 270)
            draw_text(screen, f"Best:  {g['best']}",  font_mid, (255, 220, 50), SCREEN_W // 2, 310)
            if g["dead_timer"] > 40:
                draw_text(screen, "Tap to restart", font_sml, WHITE, SCREEN_W // 2, 355)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
