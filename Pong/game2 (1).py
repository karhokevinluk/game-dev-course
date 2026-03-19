import pygame
import sys
import json
import random
import math
import os
from pathlib import Path

# ============================================================
# CONSTANTS
# ============================================================
WIDTH, HEIGHT = 800, 600
FPS = 60
PADDLE_WIDTH, PADDLE_HEIGHT = 15, 90
BALL_SIZE = 12
WIN_SCORE = 5
MAX_HIGHSCORES = 10

# Colors
BLACK = (10, 10, 30)
WHITE = (255, 255, 255)
GRAY = (100, 100, 120)
LIGHT_GRAY = (180, 180, 220)
GOLD = (255, 220, 100)
GREEN = (0, 255, 140)
RED = (255, 80, 80)
BLUE = (100, 150, 255)

# Physics
PADDLE_ACCEL = 1.2
PADDLE_FRICTION = 0.85
PADDLE_MAX_SPEED = 9.0
BALL_SPEED_X = 6.0
BALL_SPEED_Y_RANGE = (-5, 5)

# File paths
HIGHSCORE_FILE = Path("highscores.json")

# Customize
CREDITS_NAME = "John Smith"

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def load_highscores():
    if not HIGHSCORE_FILE.exists():
        return []
    try:
        with HIGHSCORE_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                cleaned = []
                for entry in data:
                    if isinstance(entry, list) and len(entry) == 2:
                        name, score = entry
                        if isinstance(name, str) and isinstance(score, (int, float)):
                            cleaned.append([name[:12], int(score)])
                return sorted(cleaned, key=lambda x: x[1], reverse=True)[:MAX_HIGHSCORES]
    except Exception as e:
        print("Error loading highscores:", e)
    return []

def save_highscore(name, score):
    highscores = load_highscores()
    if len(highscores) < MAX_HIGHSCORES or score > highscores[-1][1]:
        highscores.append([name, score])
        highscores.sort(key=lambda x: x[1], reverse=True)
        highscores = highscores[:MAX_HIGHSCORES]
        try:
            with HIGHSCORE_FILE.open("w", encoding="utf-8") as f:
                json.dump(highscores, f, indent=2)
            return True
        except Exception as e:
            print("Failed to save highscores:", e)
    return False

def get_player_name(font, current_score):
    """Name input screen – now shows the score they're entering for."""
    name = ""
    clock = pygame.time.Clock()
    active = True
    while active:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and name.strip():
                    active = False
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif len(name) < 12 and event.unicode.isalnum():
                    name += event.unicode.upper()

        screen.fill(BLACK)
        
        # Show the score
        score_display = font[1].render(f"Score: {current_score}", True, GOLD)
        screen.blit(score_display, (WIDTH//2 - score_display.get_width()//2, 60))
        
        title = font[1].render("NEW HIGH SCORE!", True, GOLD)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 140))
        
        prompt = font[0].render("Enter your name (ENTER to save, ESC to cancel):", True, WHITE)
        screen.blit(prompt, (WIDTH//2 - prompt.get_width()//2, 240))
        
        cursor = "|" if (pygame.time.get_ticks() // 500) % 2 else ""
        txt = font[0].render(name + cursor, True, LIGHT_GRAY)
        screen.blit(txt, (WIDTH//2 - txt.get_width()//2, 340))
        
        pygame.display.flip()
        clock.tick(60)
    return name.strip() or "ANON"

def draw_button(screen, font, text, x, y, w, h, idle_color, hover_color):
    mouse_pos = pygame.mouse.get_pos()
    rect = pygame.Rect(x, y, w, h)
    hovered = rect.collidepoint(mouse_pos)
    color = hover_color if hovered else idle_color

    pygame.draw.rect(screen, color, rect, border_radius=10)
    pygame.draw.rect(screen, WHITE, rect, 3, border_radius=10)
    
    txt_surf = font.render(text, True, WHITE)
    txt_rect = txt_surf.get_rect(center=rect.center)
    screen.blit(txt_surf, txt_rect)
    
    return rect, hovered

def draw_highscores_table(screen, font, highscores, highlight=None):
    title = font[1].render("HIGH SCORES", True, GOLD)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    y = 150
    for i, (name, score) in enumerate(highscores[:10], 1):
        color = GOLD if score == highlight else WHITE
        text = font[0].render(f"{i:2d}. {name:<12} {score:4d}", True, color)
        screen.blit(text, (WIDTH//2 - 140, y))
        y += 40

# ============================================================
# SPRITE CLASSES
# ============================================================
class Paddle(pygame.sprite.Sprite):
    def __init__(self, x, y, is_player=False):
        super().__init__()
        self.image = pygame.Surface((PADDLE_WIDTH, PADDLE_HEIGHT))
        self.image.fill(WHITE)
        self.rect = self.image.get_rect(center=(x, y))
        self.is_player = is_player
        self.velocity_y = 0.0
        self.accel = PADDLE_ACCEL
        self.friction = PADDLE_FRICTION
        self.max_speed = PADDLE_MAX_SPEED

    def update(self, dt, keys=None):
        accel = 0.0
        if self.is_player and keys:
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                accel = -self.accel
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                accel = self.accel
        
        self.velocity_y += accel
        self.velocity_y *= self.friction
        self.velocity_y = max(-self.max_speed, min(self.max_speed, self.velocity_y))
        
        self.rect.y += self.velocity_y * 60 * dt
        self.rect.y = max(0, min(HEIGHT - self.rect.height, self.rect.y))

class Ball(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((BALL_SIZE, BALL_SIZE))
        self.image.fill(WHITE)
        self.rect = self.image.get_rect(center=(WIDTH//2, HEIGHT//2))
        self.reset()

    def reset(self):
        self.rect.center = (WIDTH//2, HEIGHT//2)
        self.vx = BALL_SPEED_X * random.choice([-1, 1])
        self.vy = random.uniform(*BALL_SPEED_Y_RANGE)

    def update(self, paddles, particles, dt, on_player_score, on_ai_score):
        self.rect.x += self.vx * 60 * dt
        self.rect.y += self.vy * 60 * dt
        
        bounced_wall = False
        if self.rect.top <= 0 or self.rect.bottom >= HEIGHT:
            self.vy *= -1
            bounced_wall = True
            # Play wall bounce sound if available
            if wall_bounce_sound:
                try:
                    wall_bounce_sound.play()
                except Exception as e:
                    print("Failed to play wall_bounce_sound:", e)

        hit = pygame.sprite.spritecollide(self, paddles, False)
        if hit:
            # Only invert X if we're actually moving towards paddle (prevents getting stuck)
            self.vx *= -1
            paddle = hit[0]
            rel_y = (self.rect.centery - paddle.rect.centery) / (PADDLE_HEIGHT / 2)
            self.vy += rel_y * 4
            for _ in range(5):
                p = Particle(self.rect.centerx, self.rect.centery, (255,220,100), size=4)
                particles.add(p)
            # Play paddle hit sound if available
            if paddle_hit_sound:
                try:
                    paddle_hit_sound.play()
                except Exception as e:
                    print("Failed to play paddle_hit_sound:", e)

            # If a wall bounce and paddle hit coincide, prefer paddle sound (optional)
            if bounced_wall and wall_bounce_sound:
                try:
                    wall_bounce_sound.stop()
                except Exception:
                    pass

        if self.rect.left <= 0:
            on_ai_score()
            self.reset()
        elif self.rect.right >= WIDTH:
            on_player_score()
            self.reset()

class Particle(pygame.sprite.Sprite):
    def __init__(self, x, y, color, size=4):
        super().__init__()
        self.image = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size, size), size)
        self.rect = self.image.get_rect(center=(x, y))
        angle = random.uniform(0, 360)
        speed = random.uniform(2, 6)
        self.vx = math.cos(math.radians(angle)) * speed
        self.vy = math.sin(math.radians(angle)) * speed * -1
        self.lifetime = random.randint(25, 45)
        self.gravity = 0.2

    def update(self, dt):
        self.vx *= 0.98
        self.vy += self.gravity
        self.rect.x += self.vx * 60 * dt
        self.rect.y += self.vy * 60 * dt
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.kill()

# ============================================================
# AUDIO UTILITIES
# ============================================================
def file_with_alternatives(base_name):
    """Return first existing path among common extensions for the given base name (no extension)."""
    candidates = []
    if '.' in base_name:
        candidates = [base_name]
    else:
        candidates = [base_name + ext for ext in ('.ogg', '.wav', '.mp3')]
    for c in candidates:
        p = Path(c)
        if p.exists():
            return p
    # return a Path object for the original name so caller can log it
    return Path(base_name)

def load_sound(path_like):
    """Try to load a pygame.mixer.Sound; return Sound or None and print debug info."""
    p = Path(path_like)
    if not p.exists():
        # try alternative extensions if base has no extension
        if p.suffix == '':
            alt = file_with_alternatives(str(p))
            if alt.exists():
                p = alt
    if not p.exists():
        print(f"Audio not found: {path_like} (checked: {p})")
        return None
    try:
        snd = pygame.mixer.Sound(str(p))
        print(f"Loaded sound: {p} (length: approx {getattr(snd, 'get_length', lambda: '?')()}s)")
        return snd
    except Exception as e:
        print(f"Failed to load sound {p}: {e}")
        return None

# ============================================================
# MAIN SETUP
# ============================================================
# Better pre-init for mixer (may help some platforms)
try:
    pygame.mixer.pre_init(44100, -16, 2, 1024)
except Exception:
    pass

pygame.init()

# Get the directory where the script (main.py) is located and chdir to it
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

# Initialize mixer and check status
try:
    pygame.mixer.init()
    print("pygame.mixer initialized:", pygame.mixer.get_init())
    # allocate more channels to reduce fighting for channels
    pygame.mixer.set_num_channels(16)
except Exception as e:
    print("Failed to init mixer:", e)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Polished Pong")
clock = pygame.time.Clock()

font = [
    pygame.font.Font(None, 42),   # small
    pygame.font.Font(None, 72)    # large
]

all_sprites = pygame.sprite.Group()
paddles = pygame.sprite.Group()
particles = pygame.sprite.Group()

player_paddle = Paddle(50, HEIGHT//2, is_player=True)
ai_paddle = Paddle(WIDTH - 50, HEIGHT//2, is_player=False)
ball = Ball()

all_sprites.add(player_paddle, ai_paddle, ball)
paddles.add(player_paddle, ai_paddle)

state = "MENU"
player_score = 0
ai_score = 0
highscores = load_highscores()
latest_highscore = None
name_input_score = 0

# ============================================================
# AUDIO SETUP - update these filenames to your files
# ============================================================
# Recommended: use .ogg for bg music and .wav for SFX for best compatibility.
BG_MUSIC_FILE = "bg_music.mp3"     # try .ogg first
PADDLE_HIT_FILE = "bounce.mp3"
WALL_BOUNCE_FILE = "bounce.mp3"
SCORE_FILE = "score.mp3"

# Resolve preferred existing files
bg_path = file_with_alternatives(BG_MUSIC_FILE)
paddle_path = file_with_alternatives(PADDLE_HIT_FILE)
wall_path = file_with_alternatives(WALL_BOUNCE_FILE)
score_path = file_with_alternatives(SCORE_FILE)

print("Audio load plan:")
print(" BG music ->", bg_path)
print(" Paddle ->", paddle_path)
print(" Wall ->", wall_path)
print(" Score ->", score_path)

# Music
music_loaded = False
try:
    if bg_path.exists():
        pygame.mixer.music.load(str(bg_path))
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
        music_loaded = True
        print("Background music playing:", bg_path)
    else:
        print("Background music file not found:", bg_path)
except Exception as e:
    print("Failed to load/play background music:", e)

# SFX
paddle_hit_sound = load_sound(paddle_path)
if paddle_hit_sound:
    paddle_hit_sound.set_volume(0.7)

wall_bounce_sound = load_sound(wall_path)
if wall_bounce_sound:
    wall_bounce_sound.set_volume(0.6)

score_sound = load_sound(score_path)
if score_sound:
    score_sound.set_volume(0.8)

# ============================================================
# SCORE CALLBACKS
# ============================================================
def on_player_score():
    global player_score
    player_score += 1
    if score_sound:
        try:
            score_sound.play()
        except Exception as e:
            print("Failed to play score_sound:", e)
    for _ in range(25):
        p = Particle(WIDTH//2, HEIGHT//2, GREEN, size=5)
        particles.add(p)

def on_ai_score():
    global ai_score
    ai_score += 1
    if score_sound:
        try:
            score_sound.play()
        except Exception as e:
            print("Failed to play score_sound:", e)
    for _ in range(25):
        p = Particle(WIDTH//2, HEIGHT//2, RED, size=5)
        particles.add(p)

# ============================================================
# MAIN LOOP
# ============================================================
running = True
while running:
    dt = clock.tick(FPS) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

    keys = pygame.key.get_pressed()

    # ────────────────────────────────────────────────
    # LOGIC / UPDATE
    # ────────────────────────────────────────────────
    if state == "PLAYING":
        player_paddle.update(dt, keys)
        
        # AI follow with deadzone
        target_y = ball.rect.centery
        if target_y < ai_paddle.rect.centery - 30:
            ai_paddle.velocity_y = -PADDLE_MAX_SPEED * 0.8
        elif target_y > ai_paddle.rect.centery + 30:
            ai_paddle.velocity_y = PADDLE_MAX_SPEED * 0.8
        else:
            ai_paddle.velocity_y *= 0.75
        ai_paddle.update(dt)

        ball.update(paddles, particles, dt, on_player_score, on_ai_score)

        if player_score >= WIN_SCORE or ai_score >= WIN_SCORE:
            state = "GAME_OVER"

    particles.update(dt)

    # ────────────────────────────────────────────────
    # DRAWING
    # ────────────────────────────────────────────────
    screen.fill(BLACK)

    # Midline
    for i in range(0, HEIGHT, 30):
        pygame.draw.rect(screen, GRAY, (WIDTH//2 - 2, i, 4, 20))

    all_sprites.draw(screen)
    particles.draw(screen)

    # Always show current score during PLAYING and GAME_OVER
    score_text = font[1].render(f"{player_score}   {ai_score}", True, WHITE)
    screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, 30))

    # State-specific UI
    if state == "MENU":
        title = font[1].render("PONG", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
        sub = font[0].render("Enhanced Edition", True, LIGHT_GRAY)
        screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 160))

        play_rect, _  = draw_button(screen, font[0], "PLAY",        250, 220, 300, 60, GRAY, LIGHT_GRAY)
        hs_rect, _    = draw_button(screen, font[0], "HIGH SCORES", 250, 300, 300, 60, GRAY, LIGHT_GRAY)
        cred_rect, _  = draw_button(screen, font[0], "CREDITS",     250, 380, 300, 60, GRAY, LIGHT_GRAY)
        quit_rect, _  = draw_button(screen, font[0], "QUIT",        250, 460, 300, 60, RED,  (200, 100, 100))

        if pygame.mouse.get_pressed()[0]:
            mouse_pos = pygame.mouse.get_pos()
            if play_rect.collidepoint(mouse_pos):
                state = "PLAYING"
                player_score = ai_score = 0
                player_paddle.rect.centery = HEIGHT // 2
                ai_paddle.rect.centery = HEIGHT // 2
                ball.reset()
            elif hs_rect.collidepoint(mouse_pos):
                state = "HIGH_SCORES"
            elif cred_rect.collidepoint(mouse_pos):
                state = "CREDITS"
            elif quit_rect.collidepoint(mouse_pos):
                running = False

    elif state == "HIGH_SCORES":
        draw_highscores_table(screen, font, highscores, latest_highscore)
        back_rect, _ = draw_button(screen, font[0], "BACK", 50, 50, 150, 50, GRAY, LIGHT_GRAY)
        if pygame.mouse.get_pressed()[0] and back_rect.collidepoint(pygame.mouse.get_pos()):
            state = "MENU"

    elif state == "CREDITS":
        lines = [
            "PONG - Enhanced Edition",
            f"Developed by {CREDITS_NAME}",
            "Game Development using Python",
            "",
            "Features:",
            "  • Smooth physics paddles",
            "  • Particle effects",
            "  • Persistent high scores",
            "  • Interactive menus",
            "",
            "Made with Pygame"
        ]
        y = 120
        for line in lines:
            color = GOLD if CREDITS_NAME in line else WHITE
            txt = font[0].render(line, True, color)
            screen.blit(txt, (WIDTH//2 - txt.get_width()//2, y))
            y += 45
        
        back_rect, _ = draw_button(screen, font[0], "BACK", 50, 50, 150, 50, GRAY, LIGHT_GRAY)
        if pygame.mouse.get_pressed()[0] and back_rect.collidepoint(pygame.mouse.get_pos()):
            state = "MENU"

    elif state == "GAME_OVER":
        winner = "YOU WIN!" if player_score >= WIN_SCORE else "AI WINS!"
        col = GREEN if player_score >= WIN_SCORE else RED
        win_text = font[1].render(winner, True, col)
        screen.blit(win_text, (WIDTH//2 - win_text.get_width()//2, 140))
        
        final = font[0].render(f"Final: {player_score} - {ai_score}", True, WHITE)
        screen.blit(final, (WIDTH//2 - final.get_width()//2, 240))

        hs_rect, _   = draw_button(screen, font[0], "HIGH SCORES", 250, 350, 300, 60, GRAY, LIGHT_GRAY)
        play_rect, _ = draw_button(screen, font[0], "PLAY AGAIN",  250, 430, 300, 60, GRAY, LIGHT_GRAY)

        if pygame.mouse.get_pressed()[0]:
            mouse_pos = pygame.mouse.get_pos()
            if hs_rect.collidepoint(mouse_pos):
                state = "HIGH_SCORES"
            elif play_rect.collidepoint(mouse_pos):
                state = "MENU"
                player_score = ai_score = 0

        # High score check
        final = player_score-ai_score
        if (len(highscores) < MAX_HIGHSCORES or final > highscores[-1][1]):
            if state != "ENTER_NAME":
                name_input_score = final
                state = "ENTER_NAME"

    elif state == "ENTER_NAME":
        name = get_player_name(font, name_input_score)
        if name is not None:
            saved = save_highscore(name, name_input_score)
            if saved:
                latest_highscore = name_input_score
        highscores = load_highscores()
        state = "HIGH_SCORES"

    pygame.display.flip()

pygame.quit()
sys.exit()