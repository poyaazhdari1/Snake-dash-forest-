import asyncio
import pygame
import random
import math
import struct

# Snake Forest Pro - نسخه آماده‌سازی‌شده برای اجرای مرورگری با Pygbag
# برای ساخت نسخه وب از Pygbag و pygame-ce استفاده می‌شود.

# آماده‌سازی صدا؛ اگر دستگاه صدا پشتیبانی نکند، بازی بدون صدا اجرا می‌شود
try:
    pygame.mixer.pre_init(22050, -16, 1, 512)
except Exception:
    pass
pygame.init()

AUDIO_OK = True
try:
    if not pygame.mixer.get_init():
        pygame.mixer.init(22050, -16, 1, 512)
except Exception:
    AUDIO_OK = False

# -------------------- صفحه و تنظیمات --------------------
screen = pygame.display.set_mode((0, 0))
W, H = screen.get_size()
pygame.display.set_caption("Snake Forest Pro")
clock = pygame.time.Clock()

FPS = 60
MOVE_DELAY = 190
CELL = max(18, min(30, W // 23))

# فضای زمین بازی؛ کناره‌ها برای جنگل باقی می‌مانند
COLS = max(12, min(25, int((W * 0.78) // CELL)))
ROWS = max(12, min(24, int((H * 0.43) // CELL)))
BOARD_W = COLS * CELL
BOARD_H = ROWS * CELL
OX = (W - BOARD_W) // 2
TOP = max(85, int(H * 0.12))
BOTTOM = TOP + BOARD_H

# اگر صفحه کوتاه باشد، اندازه خانه‌ها را متناسب می‌کنیم
if BOTTOM > H * 0.68:
    ROWS = max(10, int((H * 0.53) // CELL))
    BOARD_H = ROWS * CELL
    BOTTOM = TOP + BOARD_H

CONTROL_Y = min(H - int(H * 0.15), BOTTOM + int((H - BOTTOM) * 0.52))
BUTTON_R = max(22, min(int(W * 0.065), int(H * 0.045)))
GAP = BUTTON_R * 2 + 8
CENTER_X = W // 2

buttons = {
    "UP": (CENTER_X, CONTROL_Y - GAP),
    "DOWN": (CENTER_X, CONTROL_Y + GAP),
    "LEFT": (CENTER_X - GAP, CONTROL_Y),
    "RIGHT": (CENTER_X + GAP, CONTROL_Y),
}
arrows = {"UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→"}
directions = {
    "UP": (0, -1), "DOWN": (0, 1),
    "LEFT": (-1, 0), "RIGHT": (1, 0)
}

# -------------------- رنگ‌ها --------------------
BLACK = (7, 17, 12)
FOREST_DARK = (8, 39, 22)
FOREST_MID = (14, 66, 31)
FOREST_LIGHT = (30, 103, 43)
GRASS = (43, 126, 52)
GRASS_LIGHT = (73, 151, 66)
GRASS_DARK = (27, 91, 39)
GREEN = (30, 176, 67)
GREEN_LIGHT = (135, 244, 125)
GREEN_DARK = (5, 77, 29)
WHITE = (250, 255, 245)
GOLD = (255, 218, 80)
RED = (224, 43, 47)
BROWN = (111, 70, 39)
BLUE = (43, 119, 226)
BLUE_DARK = (12, 47, 116)

font = pygame.font.SysFont("Arial", max(22, W // 20), bold=True)
small = pygame.font.SysFont("Arial", max(16, W // 29), bold=True)
tiny = pygame.font.SysFont("Arial", max(13, W // 39), bold=True)

# -------------------- صدا و موسیقی --------------------
sound_enabled = True
music_enabled = True
menu_active = True

# ساخت افکت‌های کوتاه بدون نیاز به فایل صوتی جداگانه
def make_tone(frequency, duration=0.12, volume=0.25, end_frequency=None):
    if not AUDIO_OK:
        return None
    sample_rate = 22050
    count = int(sample_rate * duration)
    samples = bytearray()
    for i in range(count):
        t = i / sample_rate
        progress = i / max(1, count - 1)
        freq = frequency if end_frequency is None else frequency + (end_frequency-frequency)*progress
        envelope = min(1.0, i / max(1, int(sample_rate*0.01))) * min(1.0, (count-i) / max(1, int(sample_rate*0.025)))
        value = int(32767 * volume * envelope * math.sin(2*math.pi*freq*t))
        samples.extend(struct.pack('<h', value))
    try:
        return pygame.mixer.Sound(buffer=bytes(samples))
    except Exception:
        return None

sound_eat = make_tone(520, 0.10, 0.30, 880)
sound_start = make_tone(330, 0.22, 0.25, 660)
sound_click = make_tone(700, 0.06, 0.18, 900)
sound_over = make_tone(420, 0.42, 0.28, 115)
sound_bomb = make_tone(115, 0.38, 0.32, 55)

# موسیقی جنگلی در فایل OGG جداگانه قرار دارد؛ این قالب برای مرورگر مناسب‌تر است.
MUSIC_FILE = "jungle.ogg"
music_buffer = MUSIC_FILE


def play_effect(effect):
    if AUDIO_OK and sound_enabled and effect:
        try:
            effect.play()
        except Exception:
            pass

def start_music():
    """موسیقی را فقط در صورت نیاز شروع می‌کند؛ هنگام ورود به بازی دوباره بارگذاری نمی‌شود."""
    if AUDIO_OK and music_enabled and music_buffer is not None:
        try:
            # اگر آهنگ از منو در حال پخش است، همان را ادامه بده.
            if pygame.mixer.music.get_busy():
                return
            pygame.mixer.music.load(MUSIC_FILE)
            pygame.mixer.music.set_volume(0.14)
            pygame.mixer.music.play(-1)
        except Exception:
            pass

def stop_music():
    if AUDIO_OK:
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass


def toggle_sound():
    """روشن/خاموش کردن افکت‌ها؛ وضعیت در متن دکمه هم نمایش داده می‌شود."""
    global sound_enabled
    sound_enabled = not sound_enabled
    # فقط وقتی صدا روشن شد، صدای تأیید پخش می‌شود.
    if sound_enabled:
        play_effect(sound_click)


def toggle_music():
    """روشن/خاموش کردن واقعی موسیقی پس‌زمینه."""
    global music_enabled
    music_enabled = not music_enabled
    if music_enabled:
        start_music()
    else:
        stop_music()

# دکمه‌های منوی شروع
menu_button_w = min(int(W*0.72), 470)
menu_button_h = max(54, int(H*0.068))
menu_buttons = {
    "play": pygame.Rect(W//2-menu_button_w//2, int(H*0.445), menu_button_w, menu_button_h),
    "sound": pygame.Rect(W//2-menu_button_w//2, int(H*0.565), menu_button_w, menu_button_h),
    "music": pygame.Rect(W//2-menu_button_w//2, int(H*0.675), menu_button_w, menu_button_h),
    "quit": pygame.Rect(W//2-menu_button_w//2, int(H*0.785), menu_button_w, menu_button_h),
}

# دکمه مکث و پنجره‌های منوی توقف
pause_rect = pygame.Rect(W-112, 9, 104, 48)
overlay_button_w = min(int(W*0.62), 360)
overlay_button_h = max(44, int(H*0.065))
pause_buttons = {
    "resume": pygame.Rect(W//2-overlay_button_w//2, H//2-68, overlay_button_w, overlay_button_h),
    "restart": pygame.Rect(W//2-overlay_button_w//2, H//2-8, overlay_button_w, overlay_button_h),
    "menu": pygame.Rect(W//2-overlay_button_w//2, H//2+52, overlay_button_w, overlay_button_h),
}

# دکمه‌های اختصاصی پایان بازی
# دکمه‌های پایان بازی با فاصله کافی؛ دیگر روی هم نمی‌افتند.
game_over_first_y = min(H//2 + 42, H - (overlay_button_h * 2 + 76))
game_over_buttons = {
    "restart": pygame.Rect(W//2-overlay_button_w//2, game_over_first_y,
                           overlay_button_w, overlay_button_h),
    "menu": pygame.Rect(W//2-overlay_button_w//2,
                        game_over_first_y + overlay_button_h + 38,
                        overlay_button_w, overlay_button_h),
}

RECORD_FILE = "snake_forest_record.txt"
def load_record():
    try:
        with open(RECORD_FILE, "r", encoding="utf-8") as f:
            return max(0, int(f.read().strip()))
    except Exception:
        return 0

def save_record(value):
    try:
        with open(RECORD_FILE, "w", encoding="utf-8") as f:
            f.write(str(int(value)))
    except Exception:
        pass

# -------------------- تزئینات ثابت جنگل --------------------
random.seed(2026)
forest_objects = []
for side in (-1, 1):
    for _ in range(17):
        if side == -1:
            x = random.randint(5, max(6, OX - 8))
        else:
            x = random.randint(min(W - 7, OX + BOARD_W + 8), W - 5)
        y = random.randint(8, H - 8)
        kind = random.choices(("tree", "bush", "rock", "mushroom", "flower"), weights=(1, 2, 2, 2, 2), k=1)[0]
        size = random.randint(8, 19)
        forest_objects.append((x, y, kind, size))

# چند تزئین در بالای زمین، بدون پوشاندن امتیاز
for _ in range(8):
    x = random.randint(8, W - 8)
    y = random.randint(5, max(6, TOP - 12))
    forest_objects.append((x, y, random.choice(("tree", "bush", "rock")), random.randint(8, 16)))

def draw_tree(surface, x, y, size):
    pygame.draw.ellipse(surface, (3, 20, 12), (x-size, y+size//2, size*2+7, max(5, size//2)))
    pygame.draw.rect(surface, (91, 57, 34), (x-size//7, y, max(3, size//3), size))
    pygame.draw.circle(surface, (5, 49, 24), (x+2, y-2), size+3)
    pygame.draw.circle(surface, (10, 82, 33), (x-size//3, y-size//3), size*2//3)
    pygame.draw.circle(surface, (29, 120, 45), (x+size//3, y-size//4), size*2//3)
    pygame.draw.circle(surface, (65, 159, 62), (x-size//4, y-size//2), max(2, size//4))

def draw_bush(surface, x, y, size):
    pygame.draw.ellipse(surface, (3, 30, 15), (x-size, y, size*2+3, size))
    pygame.draw.circle(surface, (13, 78, 30), (x, y), size)
    pygame.draw.circle(surface, (27, 123, 44), (x-size//2, y-2), size*2//3)
    pygame.draw.circle(surface, (57, 157, 58), (x+size//2, y-4), size//2+2)

def draw_rock(surface, x, y, size):
    points = [(x-size, y+size//3), (x-size//2, y-size//2),
              (x+size//3, y-size), (x+size, y-size//4),
              (x+size//2, y+size//2)]
    pygame.draw.polygon(surface, (55, 67, 58), points)
    pygame.draw.polygon(surface, (112, 126, 111),
                        [(x-size//2, y-size//3), (x+size//3, y-size),
                         (x+size//2, y-size//5), (x, y)])
    pygame.draw.line(surface, (159, 170, 151),
                     (x-size//3, y-size//3), (x+size//4, y-size//2), 2)

def draw_mushroom(surface, x, y, size):
    pygame.draw.ellipse(surface, (222, 220, 184),
                        (x-size//5, y, max(3, size//2), size))
    pygame.draw.ellipse(surface, (181, 38, 42),
                        (x-size, y-size//2, size*2, size))
    pygame.draw.circle(surface, WHITE, (x-size//3, y-size//4), max(1, size//7))
    pygame.draw.circle(surface, WHITE, (x+size//3, y-size//5), max(1, size//8))

def draw_flower(surface, x, y, size):
    pygame.draw.line(surface, (34, 111, 42), (x, y), (x, y+size), 2)
    for ox, oy in ((0, -3), (3, 0), (0, 3), (-3, 0)):
        pygame.draw.circle(surface, (246, 190, 73), (x+ox, y+oy), max(2, size//4))
    pygame.draw.circle(surface, (255, 235, 115), (x, y), max(1, size//5))

def build_background():
    bg = pygame.Surface((W, H))
    bg.fill(FOREST_DARK)

    # عمق جنگل و لکه‌های نور
    rng = random.Random(92)
    for _ in range(120):
        x = rng.randrange(W)
        y = rng.randrange(H)
        radius = rng.randint(3, 13)
        color = rng.choice((FOREST_MID, (11, 54, 27), (18, 76, 34), (24, 87, 39)))
        pygame.draw.circle(bg, color, (x, y), radius)

    for x, y, kind, size in forest_objects:
        if kind == "tree":
            draw_tree(bg, x, y, size)
        elif kind == "bush":
            draw_bush(bg, x, y, size)
        elif kind == "rock":
            draw_rock(bg, x, y, size)
        elif kind == "mushroom":
            draw_mushroom(bg, x, y, size)
        else:
            draw_flower(bg, x, y, size)

    # زمین بازی با بافت ثابت
    pygame.draw.rect(bg, (8, 31, 18),
                     (OX-8, TOP-8, BOARD_W+16, BOARD_H+16),
                     border_radius=13)
    pygame.draw.rect(bg, GRASS, (OX, TOP, BOARD_W, BOARD_H))
    rng = random.Random(1234)
    for _ in range(430):
        x = rng.randint(OX+2, OX+BOARD_W-3)
        y = rng.randint(TOP+2, TOP+BOARD_H-3)
        c = rng.choice((GRASS_LIGHT, (52, 139, 57), (37, 112, 46), GRASS_DARK))
        pygame.draw.circle(bg, c, (x, y), rng.randint(1, 3))
    for _ in range(260):
        x = rng.randint(OX+2, OX+BOARD_W-3)
        y = rng.randint(TOP+2, TOP+BOARD_H-3)
        pygame.draw.line(bg, (92, 164, 75), (x, y), (x+2, y-4), 1)

    # خطوط شبکه بسیار ملایم
    for c in range(1, COLS):
        x = OX + c*CELL
        pygame.draw.line(bg, (47, 130, 55), (x, TOP), (x, TOP+BOARD_H), 1)
    for r in range(1, ROWS):
        y = TOP + r*CELL
        pygame.draw.line(bg, (47, 130, 55), (OX, y), (OX+BOARD_W, y), 1)

    # قاب چوبی و لبه روشن
    pygame.draw.rect(bg, (80, 52, 31),
                     (OX-7, TOP-7, BOARD_W+14, BOARD_H+14),
                     width=5, border_radius=12)
    pygame.draw.rect(bg, (153, 112, 66),
                     (OX-4, TOP-4, BOARD_W+8, BOARD_H+8),
                     width=2, border_radius=10)
    return bg

background = build_background()


# ذرات نور محیطی و ذرات انفجار هنگام خوردن سیب
fireflies = []
for _ in range(12):
    fireflies.append([random.randint(0, W), random.randint(0, H), random.uniform(0.25, 0.8), random.uniform(0, 6.28)])
particles = []

# بمب‌ها: هر ۳۰ امتیاز یک بمب با فیوز ۳ ثانیه‌ای ظاهر می‌شود
bombs = []
explosions = []
BOMB_FUSE_MS = 3000
BOMB_DANGER_CELLS = 2

def spawn_eat_particles(x, y):
    for _ in range(16):
        angle = random.random() * math.tau
        speed = random.uniform(1.0, 3.6)
        particles.append([float(x), float(y), math.cos(angle)*speed,
                          math.sin(angle)*speed, random.randint(350, 650), random.choice((GOLD, (255, 130, 70), GREEN_LIGHT))])

def update_ambient(dt):
    seconds = dt / 1000.0
    for f in fireflies:
        f[0] += math.sin(f[3]) * 0.35
        f[1] += math.cos(f[3]*0.7) * 0.25
        f[3] += seconds * f[2]
        if f[0] < 0: f[0] = W
        if f[0] > W: f[0] = 0
        if f[1] < 0: f[1] = H
        if f[1] > H: f[1] = 0
    for part in particles[:]:
        part[0] += part[2] * (dt / 16.0)
        part[1] += part[3] * (dt / 16.0)
        part[3] += 0.035 * (dt / 16.0)
        part[4] -= dt
        if part[4] <= 0:
            particles.remove(part)

def draw_ambient(now):
    # نورهای کوچک و کم‌هزینه برای حس زنده بودن جنگل
    for x, y, speed, phase in fireflies:
        glow = 0.5 + 0.5 * math.sin(now/260.0 + phase)
        if glow > 0.68:
            ix, iy = int(x), int(y)
            pygame.draw.circle(screen, (55, 105, 48), (ix, iy), 5)
            pygame.draw.circle(screen, (190, 245, 115), (ix, iy), 2)
    for x, y, vx, vy, life, color in particles:
        radius = max(1, min(4, life // 130))
        pygame.draw.circle(screen, color, (int(x), int(y)), radius)

# -------------------- منطق بازی --------------------
def create_obstacles(snake):
    occupied = set(snake)
    safe = set()
    cx, cy = COLS // 2, ROWS // 2
    for x in range(cx-4, cx+5):
        for y in range(cy-3, cy+4):
            if 0 <= x < COLS and 0 <= y < ROWS:
                safe.add((x, y))
    target = min(18, max(6, COLS * ROWS // 32))
    result = set()
    attempts = 0
    while len(result) < target and attempts < 5000:
        attempts += 1
        p = (random.randrange(COLS), random.randrange(ROWS))
        if p not in occupied and p not in safe:
            result.add(p)
    return result

def make_food(snake, obstacles):
    blocked = set(snake) | set(obstacles)
    free = [(x, y) for x in range(COLS) for y in range(ROWS)
            if (x, y) not in blocked]
    return random.choice(free) if free else None


def spawn_bomb():
    """یک خانه تصادفی خالی برای بمب انتخاب می‌کند."""
    blocked = set(snake) | set(obstacles)
    if food is not None:
        blocked.add(food)
    for b in bombs:
        blocked.add((b["x"], b["y"]))
    free = [(x, y) for x in range(COLS) for y in range(ROWS)
            if (x, y) not in blocked]
    if free:
        bx, by = random.choice(free)
        bombs.append({"x": bx, "y": by, "remaining": BOMB_FUSE_MS})


def update_bombs(dt):
    """شمارش معکوس بمب‌ها؛ هنگام انفجار محدوده نزدیک مار بررسی می‌شود."""
    global game_over
    for bomb in bombs[:]:
        bomb["remaining"] -= dt
        if bomb["remaining"] <= 0:
            bx, by = bomb["x"], bomb["y"]
            explosions.append({"x": bx, "y": by, "life": 420})
            bombs.remove(bomb)
            play_effect(sound_bomb)

            # اگر هر قسمت مار تا دو خانه با مرکز انفجار فاصله داشته باشد، می‌بازد.
            danger = any(
                abs(part[0] - bx) <= BOMB_DANGER_CELLS and
                abs(part[1] - by) <= BOMB_DANGER_CELLS
                for part in snake
            )
            if danger:
                game_over = True
                play_effect(sound_over)
                stop_music()


def draw_bombs(now):
    """نمایش بمب با نور چشمک‌زن و فیوز قرمز."""
    for bomb in bombs:
        x, y = cell_center((bomb["x"], bomb["y"]))
        pulse = 0.5 + 0.5 * math.sin(now / 85.0)
        radius = CELL // 2 - 2
        pygame.draw.circle(screen, (95, 20, 12), (x, y), radius + 7, 2)
        pygame.draw.circle(screen, (28, 29, 32), (x, y + 2), radius)
        pygame.draw.circle(screen, (68, 72, 78), (x - 3, y - 3), max(3, radius - 4))
        pygame.draw.line(screen, (170, 130, 72),
                         (x + 2, y - radius + 3), (x + 7, y - radius - 5), 3)
        flame_color = (255, int(90 + 130 * pulse), 35)
        pygame.draw.circle(screen, flame_color,
                           (x + 8, y - radius - 7), 3 + int(2 * pulse))
        # حلقه هشدار سریع‌تر در ثانیه آخر
        if bomb["remaining"] <= 1000:
            ring = radius + 7 + int(4 * pulse)
            pygame.draw.circle(screen, (255, 65, 35), (x, y), ring, 2)


def draw_explosions():
    for blast in explosions:
        x, y = cell_center((blast["x"], blast["y"]))
        progress = 1.0 - blast["life"] / 420.0
        radius = max(4, int(CELL * (0.45 + progress * 1.8)))
        alpha_color = (255, max(45, int(190 * (1-progress))), 25)
        pygame.draw.circle(screen, alpha_color, (x, y), radius, max(2, CELL // 9))
        pygame.draw.circle(screen, (255, 225, 105), (x, y), max(3, radius // 2), 2)


def new_game():
    cx, cy = COLS // 2, ROWS // 2
    s = [(cx, cy), (cx-1, cy), (cx-2, cy)]
    obs = create_obstacles(s)
    return s, (1, 0), 0, make_food(s, obs), obs, False

snake, direction, score, food, obstacles, game_over = new_game()
previous_snake = snake.copy()
timer = 0
best_score = load_record()
paused = False

def change_direction(new_direction):
    global direction
    if new_direction == (-direction[0], -direction[1]):
        return
    direction = new_direction

def button_at(pos):
    for name, (x, y) in buttons.items():
        if math.hypot(pos[0]-x, pos[1]-y) <= BUTTON_R*1.35:
            return name
    return None

def reset_game():
    global snake, direction, score, food, obstacles, game_over
    global timer, previous_snake, paused, bombs, explosions
    snake, direction, score, food, obstacles, game_over = new_game()
    bombs = []
    explosions = []
    previous_snake = snake.copy()
    timer = 0
    paused = False
    play_effect(sound_start)
    if music_enabled:
        start_music()

def handle_touch(pos):
    global snake, direction, score, food, obstacles
    global game_over, timer, previous_snake, paused, menu_active

    # دکمه مکث فقط هنگام بازی فعال است؛ محدوده لمس کمی بزرگ‌تر از ظاهر است.
    if not menu_active and not game_over and pause_rect.inflate(58, 42).collidepoint(pos):
        # لمس دکمه فوراً بازی را متوقف می‌کند؛ برای ادامه باید RESUME زده شود.
        if not paused:
            paused = True
            play_effect(sound_click)
        return

    # منوی مکث: ادامه، شروع دوباره یا بازگشت به منوی اصلی
    if paused:
        for key, rect in pause_buttons.items():
            if rect.inflate(24, 18).collidepoint(pos):
                play_effect(sound_click)
                if key == "resume":
                    paused = False
                elif key == "restart":
                    reset_game()
                elif key == "menu":
                    paused = False
                    game_over = False
                    menu_active = True
                    if music_enabled:
                        start_music()
                return
        return

    # بعد از باخت، فقط دو انتخاب مشخص وجود دارد.
    if game_over:
        for key, rect in game_over_buttons.items():
            if rect.inflate(24, 18).collidepoint(pos):
                play_effect(sound_click)
                if key == "restart":
                    reset_game()
                elif key == "menu":
                    game_over = False
                    paused = False
                    menu_active = True
                    if music_enabled:
                        start_music()
                return
        return

    name = button_at(pos)
    if name:
        change_direction(directions[name])

# -------------------- رسم رابط کاربری --------------------
def draw_controls():
    panel_top = BOTTOM + 8
    pygame.draw.rect(screen, (7, 27, 19),
                     (0, panel_top, W, H-panel_top))
    pygame.draw.line(screen, (54, 108, 61),
                     (0, panel_top), (W, panel_top), 2)

    for name, (x, y) in buttons.items():
        pygame.draw.circle(screen, (3, 24, 65), (x, y+5), BUTTON_R+5)
        pygame.draw.circle(screen, BLUE_DARK, (x, y), BUTTON_R+5)
        pygame.draw.circle(screen, BLUE, (x, y-3), BUTTON_R)
        pygame.draw.circle(screen, (143, 201, 255), (x, y-3), BUTTON_R, 2)
        txt = small.render(arrows[name], True, WHITE)
        screen.blit(txt, txt.get_rect(center=(x, y-4)))

def draw_hud():
    # پنل شیشه‌ای امتیازها
    panel = pygame.Rect(8, 8, max(150, min(W-120, 250)), 66)
    pygame.draw.rect(screen, (5, 28, 18), panel, border_radius=13)
    pygame.draw.rect(screen, (73, 139, 76), panel, 2, border_radius=13)
    title = tiny.render("SNAKE FOREST  •  ADVENTURE", True, (155, 225, 139))
    score_surface = small.render(f"SCORE  {score}", True, GOLD)
    best_surface = tiny.render(f"BEST  {best_score}   LV {score // 50 + 1}", True, WHITE)
    screen.blit(title, (panel.x+10, panel.y+5))
    screen.blit(score_surface, (panel.x+10, panel.y+27))
    screen.blit(best_surface, (panel.right-best_surface.get_width()-10, panel.y+34))
    pygame.draw.rect(screen, (4, 37, 20), pause_rect.move(0, 3), border_radius=12)
    pygame.draw.rect(screen, (12, 75, 39), pause_rect, border_radius=12)
    pygame.draw.rect(screen, (145, 220, 125), pause_rect, 2, border_radius=12)
    pause_label = tiny.render("PAUSE  II", True, WHITE)
    screen.blit(pause_label, pause_label.get_rect(center=pause_rect.center))

def cell_center(p):
    return (OX + p[0]*CELL + CELL//2,
            TOP + p[1]*CELL + CELL//2)

# -------------------- میوه --------------------
def draw_apple(p, now):
    if p is None:
        return
    x, y = cell_center(p)
    pulse = 1 + int(2 * (0.5 + 0.5 * math.sin(now / 170)))
    r = max(5, CELL//2-3)
    pygame.draw.circle(screen, (105, 35, 22), (x, y), r+7, 1)
    pygame.draw.circle(screen, (110, 24, 20), (x+2, y+3), r+2)
    pygame.draw.circle(screen, (177, 22, 28), (x, y), r)
    pygame.draw.circle(screen, (244, 55, 57), (x-2, y-2), max(3, r-2))
    pygame.draw.circle(screen, (255, 160, 115), (x-r//3, y-r//3), max(2, r//4))
    pygame.draw.line(screen, BROWN, (x, y-r+3), (x+2, y-r-5), 3)
    pygame.draw.ellipse(screen, (68, 194, 72),
                        (x+1, y-r-7, max(7, CELL//3), max(4, CELL//6)))
    pygame.draw.circle(screen, (255, 220, 110), (x, y), r+pulse, 1)

# -------------------- موانع --------------------
def draw_obstacles():
    for index, p in enumerate(sorted(obstacles)):
        x, y = cell_center(p)
        r = CELL//2-2
        if index % 3 == 0:
            # سنگ چندوجهی
            pts = [(x-r, y+r//3), (x-r//2, y-r),
                   (x+r//2, y-r+2), (x+r, y),
                   (x+r//2, y+r), (x-r//2, y+r)]
            pygame.draw.ellipse(screen, (23, 53, 31), (x-r, y, r*2, r))
            pygame.draw.polygon(screen, (75, 87, 76), pts)
            pygame.draw.polygon(screen, (139, 151, 132),
                                [(x-r//2, y-r//2), (x+r//2, y-r+2),
                                 (x+r//3, y), (x-r//3, y+2)])
            pygame.draw.line(screen, (181, 190, 166),
                             (x-r//3, y-r//2), (x+r//4, y-r//2), 2)
        elif index % 3 == 1:
            # بوته خاردار
            pygame.draw.ellipse(screen, (5, 54, 21), (x-r, y, r*2, r))
            pygame.draw.circle(screen, (14, 94, 34), (x-r//2, y), r//2+2)
            pygame.draw.circle(screen, (31, 139, 47), (x+r//3, y-r//4), r//2+2)
            pygame.draw.circle(screen, (67, 172, 59), (x, y-r//2), r//2)
            pygame.draw.line(screen, (174, 208, 105),
                             (x-r//3, y-r//2), (x-r//2, y-r), 2)
        else:
            # کنده درخت
            rect = pygame.Rect(x-r, y-r//2, r*2, r)
            pygame.draw.rect(screen, (76, 43, 24), rect, border_radius=5)
            pygame.draw.rect(screen, (143, 91, 48), rect.inflate(-4, -5), border_radius=4)
            pygame.draw.circle(screen, (194, 143, 83), (x, y), max(3, r//2))
            pygame.draw.circle(screen, (110, 68, 36), (x, y), max(2, r//3), 2)
            pygame.draw.circle(screen, (218, 169, 105), (x-2, y-2), max(1, r//8))

# -------------------- حرکت نرم مار --------------------
def interpolated_points():
    alpha = min(1.0, timer / max(1, current_move_delay))
    points = []
    for i, current in enumerate(snake):
        old = previous_snake[i] if i < len(previous_snake) else current
        px = old[0] + (current[0]-old[0]) * alpha
        py = old[1] + (current[1]-old[1]) * alpha
        points.append((OX + px*CELL + CELL/2,
                       TOP + py*CELL + CELL/2))
    return points

def draw_snake():
    points = interpolated_points()
    if not points:
        return
    int_points = [(int(x), int(y)) for x, y in points]

    if len(points) > 1:
        pygame.draw.lines(screen, (2, 48, 20), False,
                          [(x+2, y+4) for x, y in int_points], CELL)
        pygame.draw.lines(screen, GREEN_DARK, False, int_points, CELL-1)
        pygame.draw.lines(screen, GREEN, False, int_points, max(5, CELL-7))

    for i, (x, y) in enumerate(int_points[1:]):
        pygame.draw.circle(screen, GREEN, (x, y), CELL//2-3)
        pygame.draw.arc(screen, GREEN_LIGHT,
                        (x-CELL//3, y-CELL//3, CELL//2, CELL//2),
                        math.pi, math.pi*1.8, 2)
        if i % 2 == 0:
            pygame.draw.circle(screen, (12, 112, 42),
                               (x, y+2), max(1, CELL//13))

    hx, hy = int_points[0]
    pygame.draw.circle(screen, (2, 55, 22), (hx+2, hy+4), CELL//2)
    pygame.draw.circle(screen, GREEN, (hx, hy), CELL//2)
    pygame.draw.arc(screen, GREEN_LIGHT,
                    (hx-CELL//2+2, hy-CELL//2+2, CELL-4, CELL-4),
                    math.pi, math.pi*1.8, 3)

    dx, dy = direction
    if dx:
        eyes = [(hx+dx*CELL//5, hy-CELL//4),
                (hx+dx*CELL//5, hy+CELL//4)]
    else:
        eyes = [(hx-CELL//4, hy+dy*CELL//5),
                (hx+CELL//4, hy+dy*CELL//5)]
    for ex, ey in eyes:
        pygame.draw.circle(screen, WHITE, (ex, ey), max(3, CELL//7))
        pygame.draw.circle(screen, (8, 18, 10),
                           (ex+dx*2, ey+dy*2), max(2, CELL//12))

    # زبان کوچک مار
    tx, ty = hx+dx*CELL//2, hy+dy*CELL//2
    pygame.draw.line(screen, (245, 45, 80), (tx, ty),
                     (tx+dx*7, ty+dy*7), 2)

menu_shade = pygame.Surface((W, H), pygame.SRCALPHA)
menu_shade.fill((0, 8, 5, 95))


def draw_leaf_cluster(surface, x, y, scale=1.0, flip=1):
    """برگ‌های پهن استوایی با رگبرگ و سایه."""
    leaves = [(-1, 0.0, 31), (0, -0.55, 27), (1, -0.95, 25),
              (2, -0.25, 23), (0, 0.55, 22)]
    for i, (direction, angle, length) in enumerate(leaves):
        a = angle * flip
        length = int(length * scale)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        bx, by = x + int(i * 3 * scale), y + int(i * 2 * scale)
        tip = (int(bx + dx*length), int(by + dy*length))
        left = (int(bx + px*length*.34), int(by + py*length*.34))
        right = (int(bx - px*length*.34), int(by - py*length*.34))
        shadow = (int(bx+3), int(by+4))
        pygame.draw.polygon(surface, (2, 27, 13), [shadow, (left[0]+3,left[1]+3), (tip[0]+3,tip[1]+3), (right[0]+3,right[1]+3)])
        color = ((15, 91 + (i%3)*13, 35) if i%2 else (24, 126, 48))
        pygame.draw.polygon(surface, color, [ (bx,by), left, tip, right ])
        pygame.draw.line(surface, (94, 190, 83), (bx,by), tip, max(1,int(scale*1.5)))
        for t in (0.35, 0.58):
            mx, my = int(bx+dx*length*t), int(by+dy*length*t)
            pygame.draw.line(surface, (54, 153, 66), (mx,my),
                             (int(mx+px*length*.13), int(my+py*length*.13)), 1)


def draw_tropical_menu_background(now):
    """جنگل استوایی مستقل از زمین بازی؛ بدون نمایش صفحه بازی در منو."""
    screen.fill((2, 20, 12))
    # گرادیان سبز تیره با هاله روشن در مرکز
    for i in range(18):
        yy = int(i * H / 18)
        col = (2 + i//6, 25 + i//2, 14 + i//4)
        pygame.draw.rect(screen, col, (0, yy, W, H//18 + 2))
    glow = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.ellipse(glow, (21, 116, 48, 48), (W*.12, H*.10, W*.76, H*.78))
    screen.blit(glow, (0,0))

    # درختان تیره در حاشیه و نور آبشار در سمت راست
    pygame.draw.polygon(screen, (3, 37, 19), [(0,0),(W*.22,0),(W*.12,H*.42),(0,H*.55)])
    pygame.draw.polygon(screen, (3, 43, 22), [(W,0),(W*.78,0),(W*.90,H*.43),(W,H*.58)])
    waterfall = pygame.Rect(int(W*.82), int(H*.22), int(W*.13), int(H*.60))
    pygame.draw.rect(screen, (12, 72, 67), waterfall, border_radius=18)
    pygame.draw.rect(screen, (29, 119, 105), waterfall.inflate(-12, 0), border_radius=12)
    for j in range(8):
        x = waterfall.x + 8 + j*max(3, waterfall.width//9)
        pygame.draw.line(screen, (82, 177, 144), (x, waterfall.y+8), (x+int(math.sin(now/600+j)*4), waterfall.bottom-8), 2)
    # برکه و بازتاب نور پایین تصویر
    pygame.draw.ellipse(screen, (4, 45, 37), (-W*.12, H*.84, W*1.25, H*.22))
    pygame.draw.ellipse(screen, (8, 74, 54), (W*.16, H*.88, W*.70, H*.10), 2)
    for j in range(10):
        x = int((j+0.5)*W/10)
        y = int(H*.91 + math.sin(now/500+j)*7)
        pygame.draw.line(screen, (35, 111, 77), (x-12,y), (x+12,y), 2)

    # قاب عمودی چوبی و پنل مرکزی مانند طرح مرجع
    panel = pygame.Rect(int(W*.075), int(H*.145), int(W*.85), int(H*.715))
    pygame.draw.rect(screen, (1, 15, 8), panel.move(0, 7), border_radius=20)
    pygame.draw.rect(screen, (8, 43, 22), panel, border_radius=19)
    pygame.draw.rect(screen, (72, 49, 28), panel, 7, border_radius=19)
    pygame.draw.rect(screen, (126, 91, 48), panel.inflate(-8,-8), 2, border_radius=16)
    pygame.draw.rect(screen, (14, 58, 28), panel.inflate(-18,-18), 1, border_radius=13)

    # شاخ و برگ آویزان در سقف و بوته‌های پایین
    for x in range(-5, W+30, max(65, W//6)):
        draw_leaf_cluster(screen, x, 12, 1.15, 1)
        draw_leaf_cluster(screen, x+24, 4, .75, -1)
    for side in (1, -1):
        for j in range(5):
            yy = int(H*.24 + j*H*.145)
            xx = 5 if side == 1 else W-5
            draw_leaf_cluster(screen, xx, yy, .95 + (j%2)*.18, 1 if side==1 else -1)
    draw_leaf_cluster(screen, 10, int(H*.93), 1.45, 1)
    draw_leaf_cluster(screen, W-10, int(H*.93), 1.45, -1)

    # مه لطیف و کرم‌های شب‌تاب
    mist = pygame.Surface((W,H), pygame.SRCALPHA)
    for j in range(4):
        yy = int(H*(.30+j*.16) + math.sin(now/1200+j)*12)
        pygame.draw.ellipse(mist, (104, 173, 112, 12), (-W*.1, yy, W*1.2, H*.035))
    screen.blit(mist,(0,0))
    draw_ambient(now)


def draw_menu_snake(now, rect):
    """مار سبز ثابت با بدن پیچیده دور قاب مستطیلی؛ فقط زبان تکان می‌خورد."""
    left, right = rect.left + 18, rect.right - 18
    top, bottom = rect.top - 17, rect.bottom + 17
    cy = rect.centery
    # مسیر گوشه‌دار نرم؛ سر در سمت چپ و بدن دور قاب دکمه می‌پیچد.
    points = [
        (left-2, cy+3), (left-13, cy-17), (left+5, top+2),
        (left+38, top-9), (right-42, top-9), (right-8, top+4),
        (right+10, cy-4), (right+8, bottom-2),
        (right-22, bottom+10), (left+50, bottom+10),
        (left+15, bottom-1)
    ]
    thickness = max(15, int(W*.032))
    # سایه و بدن
    pygame.draw.lines(screen, (1, 22, 10), False, [(x+3,y+6) for x,y in points], thickness+8)
    pygame.draw.lines(screen, (5, 76, 25), False, points, thickness+4)
    pygame.draw.lines(screen, (25, 157, 57), False, points, thickness)
    pygame.draw.lines(screen, (86, 207, 84), False, points, max(3,thickness//3))
    for x,y in points[1:-1]:
        pygame.draw.circle(screen, (29, 153, 54), (x,y), thickness//2)
        pygame.draw.arc(screen, (133, 231, 103), (x-thickness//2,y-thickness//2,thickness,thickness), 3.2, 5.7, 2)
    # فلس‌های ریز ثابت
    for i in range(1, len(points)-1):
        x,y=points[i]
        for offset in (-4,4):
            pygame.draw.circle(screen,(119,224,96),(x+offset,y-3),2)
    # سر ثابت در سمت چپ دکمه
    hx,hy=left-8,cy+1
    head_r=max(14,thickness//2+2)
    pygame.draw.circle(screen,(1,36,13),(hx+3,hy+5),head_r+3)
    pygame.draw.circle(screen,(39,190,69),(hx,hy),head_r)
    pygame.draw.arc(screen,(166,255,140),(hx-head_r+2,hy-head_r+2,2*head_r-4,2*head_r-4),3.2,5.8,3)
    # چشم‌ها ثابت و رو به جلو
    pygame.draw.circle(screen,(235,255,220),(hx-2,hy-5),4)
    pygame.draw.circle(screen,(235,255,220),(hx+7,hy-5),4)
    pygame.draw.circle(screen,(5,35,12),(hx-1,hy-5),2)
    pygame.draw.circle(screen,(5,35,12),(hx+8,hy-5),2)
    # تنها بخش متحرک: زبان دوشاخه
    flick=(math.sin(now/190.0)+1)/2
    length=int(5+flick*13)
    start=(hx-head_r+1,hy+2)
    tip=(start[0]-length, start[1])
    pygame.draw.line(screen,(255,68,95),start,tip,3)
    pygame.draw.line(screen,(255,68,95),tip,(tip[0]-5,tip[1]-4),2)
    pygame.draw.line(screen,(255,68,95),tip,(tip[0]-5,tip[1]+4),2)


def draw_menu():
    now = pygame.time.get_ticks()
    draw_tropical_menu_background(now)

    # عنوان برجسته روی پنل چوبی
    title_font = pygame.font.SysFont("Arial", max(36, W//10), bold=True)
    subtitle_font = pygame.font.SysFont("Arial", max(16, W//29), bold=True)
    title = title_font.render("SNAKE FOREST", True, (157, 255, 132))
    subtitle = subtitle_font.render("ADVENTURE IN THE WILD", True, (229, 244, 220))
    screen.blit(title, title.get_rect(center=(W//2, int(H*.255))) )
    screen.blit(subtitle, subtitle.get_rect(center=(W//2, int(H*.345))) )

    labels = {
        "play": "START GAME",
        "sound": "SOUND: ON" if sound_enabled else "SOUND: OFF",
        "music": "MUSIC: ON" if music_enabled else "MUSIC: OFF",
        "quit": "EXIT",
    }
    for key, rect in menu_buttons.items():
        if key == "play":
            # دکمه اصلی مستطیلی با قاب درخشان؛ نه بیضی
            pygame.draw.rect(screen,(1,25,10),rect.move(0,7),border_radius=22)
            pygame.draw.rect(screen,(9,86,34),rect.inflate(12,12),border_radius=22)
            pygame.draw.rect(screen,(27,171,66),rect.inflate(5,5),border_radius=19)
            pygame.draw.rect(screen,(20,132,54),rect,border_radius=16)
            pygame.draw.rect(screen,(150,245,129),rect,3,border_radius=16)
            draw_menu_snake(now,rect)
        else:
            # دکمه‌های پایین با سطح سنگی-چوبی و قاب سبز
            pygame.draw.rect(screen,(1,25,12),rect.move(0,6),border_radius=15)
            pygame.draw.rect(screen,(8,65,37),rect,border_radius=15)
            pygame.draw.rect(screen,(24,111,58),rect.inflate(-5,-5),border_radius=12)
            pygame.draw.rect(screen,(105,190,104),rect,2,border_radius=15)
            # پیچک و خوشه برگ در دو طرف هر دکمه
            leaf_scale=max(.72,min(1.0,W/720))
            draw_leaf_cluster(screen,rect.left+8,rect.centery,leaf_scale,1)
            draw_leaf_cluster(screen,rect.right-8,rect.centery,leaf_scale,-1)
        label=small.render(labels[key],True,(245,255,239))
        screen.blit(label,label.get_rect(center=rect.center))


# اندروید ممکن است برای یک لمس، هم FINGERDOWN و هم MOUSEBUTTONDOWN بفرستد.
# اگر هر دو پردازش شوند، دکمه‌های روشن/خاموش دو بار تغییر وضعیت می‌دهند
# و کاربر همیشه همان وضعیت قبلی (مثلاً ON) را می‌بیند.
_last_menu_tap_pos = None
_last_menu_tap_time = -10000

def handle_menu_click(pos):
    global menu_active, running, timer
    global _last_menu_tap_pos, _last_menu_tap_time

    # حذف رویداد تکراری لمس/ماوس در اندروید، بدون حذف لمس‌های جداگانه.
    now_ms = pygame.time.get_ticks()
    if _last_menu_tap_pos is not None:
        dx = pos[0] - _last_menu_tap_pos[0]
        dy = pos[1] - _last_menu_tap_pos[1]
        duplicate_radius = max(18, int(W * 0.035))
        if (now_ms - _last_menu_tap_time < 350 and
                dx * dx + dy * dy <= duplicate_radius * duplicate_radius):
            return True
    _last_menu_tap_pos = pos
    _last_menu_tap_time = now_ms

    # کمی بزرگ‌تر کردن محدوده لمس برای گوشی؛ خود ظاهر دکمه تغییر نمی‌کند.
    hit_order = ("play", "sound", "music", "quit")
    for key in hit_order:
        rect = menu_buttons[key].inflate(34, 26)
        if rect.collidepoint(pos):
            if key == "play":
                play_effect(sound_click)
                menu_active = False
                timer = 0
                play_effect(sound_start)
                if music_enabled:
                    start_music()
            elif key == "sound":
                toggle_sound()
            elif key == "music":
                # کلیک اول وضعیت را عوض می‌کند؛ دیگر موسیقی ناخواسته شروع نمی‌شود.
                toggle_music()
            elif key == "quit":
                running = False
            return True
    return False

game_over_shade = pygame.Surface((W, H), pygame.SRCALPHA)
game_over_shade.fill((0, 0, 0, 185))

def draw_pause():
    screen.blit(game_over_shade, (0, 0))
    label = font.render("PAUSED", True, GOLD)
    screen.blit(label, label.get_rect(center=(W//2, H//2-125)))
    labels = {"resume": "RESUME", "restart": "RESTART", "menu": "MAIN MENU"}
    for key, rect in pause_buttons.items():
        pygame.draw.rect(screen, (8, 65, 35), rect.move(0, 4), border_radius=13)
        pygame.draw.rect(screen, (20, 112, 55), rect, border_radius=13)
        pygame.draw.rect(screen, (135, 220, 125), rect, 2, border_radius=13)
        label_surface = small.render(labels[key], True, WHITE)
        screen.blit(label_surface, label_surface.get_rect(center=rect.center))

def draw_game_over():
    screen.blit(game_over_shade, (0, 0))

    # هاله‌ی سبز جنگل استوایی پشت پنجره‌ی پایان بازی
    jungle_glow = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.ellipse(
        jungle_glow, (18, 105, 43, 48),
        (int(W*.08), int(H*.27), int(W*.84), int(H*.68))
    )
    screen.blit(jungle_glow, (0, 0))

    msg = font.render("GAME OVER", True, (255, 112, 91))
    score_msg = small.render(f"SCORE: {score}   BEST: {best_score}", True, WHITE)
    screen.blit(msg, msg.get_rect(center=(W//2, H//2-105)))
    screen.blit(score_msg, score_msg.get_rect(center=(W//2, H//2-55)))

    labels = {"restart": "RESTART", "menu": "MAIN MENU"}
    leaf_scale = max(.82, min(1.22, W/620))

    for key, rect in game_over_buttons.items():
        # سایه‌ی عمیق و قاب چندلایه با حس چوب و گیاهان جنگل بارانی
        pygame.draw.rect(screen, (0, 15, 8), rect.move(0, 8), border_radius=20)
        pygame.draw.rect(screen, (5, 48, 24), rect.inflate(16, 14), border_radius=22)
        pygame.draw.rect(screen, (16, 105, 43), rect.inflate(8, 8), border_radius=19)
        pygame.draw.rect(screen, (10, 65, 31), rect, border_radius=15)
        pygame.draw.rect(screen, (113, 190, 91), rect, 2, border_radius=15)
        pygame.draw.line(screen, (177, 222, 119),
                         (rect.left+22, rect.top+5),
                         (rect.right-22, rect.top+5), 2)

        # پیچک‌های باریک در دو طرف؛ مار دور دکمه کاملاً حذف شده است.
        vine_color = (54, 145, 64)
        for side in (-1, 1):
            x = rect.left-9 if side == -1 else rect.right+9
            y0, y1 = rect.top+9, rect.bottom-8
            points = [
                (x, y0),
                (x + side*9, y0+12),
                (x - side*5, rect.centery),
                (x + side*8, y1-12),
                (x, y1)
            ]
            pygame.draw.lines(screen, (2, 27, 13), False,
                              [(px+2, py+3) for px, py in points], 5)
            pygame.draw.lines(screen, vine_color, False, points, 3)

        # برگ‌های پهن استوایی و سرخس‌مانند اطراف هر دو دکمه
        draw_leaf_cluster(screen, rect.left+2, rect.centery, leaf_scale, 1)
        draw_leaf_cluster(screen, rect.right-2, rect.centery, leaf_scale, -1)
        draw_leaf_cluster(screen, rect.left+15, rect.top+3, leaf_scale*.72, 1)
        draw_leaf_cluster(screen, rect.right-15, rect.bottom-3, leaf_scale*.72, -1)

        # نورهای ریز شب‌تاب در فضای اطراف دکمه
        for side in (-1, 1):
            fx = rect.left-24 if side == -1 else rect.right+24
            fy = rect.centery + (key == "menu") * 3
            pygame.draw.circle(screen, (164, 235, 113), (fx, fy-13), 2)
            pygame.draw.circle(screen, (95, 184, 92), (fx+side*5, fy+14), 2)

        label_surface = small.render(labels[key], True, (244, 255, 232))
        screen.blit(label_surface, label_surface.get_rect(center=rect.center))

# -------------------- حلقه اصلی --------------------
running = True
# اندروید گاهی FINGERDOWN را با MOUSEBUTTONDOWN تکرار می‌کند.
# رویداد ماوسِ هم‌مکان و نزدیک به لمس انگشت نادیده گرفته می‌شود تا مکث دوبار عوض نشود.
_last_finger_pos = None
_last_finger_time = -10000
async def main():
    global running, timer, menu_active, paused, game_over, score
    global best_score, food, previous_snake, _last_finger_pos, _last_finger_time

    while running:
        dt = min(clock.tick(FPS), 50)
        if not paused:
            timer += dt
        now = pygame.time.get_ticks()
        update_ambient(dt)
        if not menu_active and not paused and not game_over:
            update_bombs(dt)
        for blast in explosions[:]:
            blast["life"] -= dt
            if blast["life"] <= 0:
                explosions.remove(blast)
        current_move_delay = max(78, MOVE_DELAY - (score // 50) * 8)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if menu_active:
                        running = False
                    else:
                        menu_active = True
                        if music_enabled:
                            start_music()
                elif menu_active and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    menu_active = False
                    timer = 0
                    play_effect(sound_start)
                    if music_enabled:
                        start_music()
                elif menu_active and event.key == pygame.K_s:
                    toggle_sound()
                elif menu_active and event.key == pygame.K_m:
                    toggle_music()
                elif not menu_active and event.key in (pygame.K_UP, pygame.K_w):
                    change_direction((0, -1))
                elif not menu_active and event.key in (pygame.K_DOWN, pygame.K_s):
                    change_direction((0, 1))
                elif not menu_active and event.key in (pygame.K_LEFT, pygame.K_a):
                    change_direction((-1, 0))
                elif not menu_active and event.key in (pygame.K_RIGHT, pygame.K_d):
                    change_direction((1, 0))
                elif not menu_active and event.key in (pygame.K_SPACE, pygame.K_p) and not game_over:
                    paused = not paused
            elif event.type == pygame.FINGERDOWN:
                pos = (max(0, min(W-1, int(event.x*W))),
                       max(0, min(H-1, int(event.y*H))))
                _last_finger_pos = pos
                _last_finger_time = pygame.time.get_ticks()
                if menu_active:
                    handle_menu_click(pos)
                else:
                    handle_touch(pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                now_touch = pygame.time.get_ticks()
                # رویداد ماوس شبیه‌سازی‌شده از همان لمس انگشت را دوباره اجرا نکن.
                if (_last_finger_pos is not None and
                        now_touch - _last_finger_time < 450 and
                        abs(pos[0] - _last_finger_pos[0]) < 28 and
                        abs(pos[1] - _last_finger_pos[1]) < 28):
                    continue
                if menu_active:
                    handle_menu_click(pos)
                else:
                    handle_touch(pos)

        # حرکت و برخورد
        if not menu_active and not game_over and not paused and timer >= current_move_delay:
            timer -= current_move_delay
            previous_snake = snake.copy()
            head = (snake[0][0] + direction[0],
                    snake[0][1] + direction[1])
            eating = head == food

            # اگر قرار است غذا نخورد، خانه دم در همان حرکت خالی می‌شود
            body_to_check = snake if eating else snake[:-1]
            hit_wall = (head[0] < 0 or head[0] >= COLS or
                        head[1] < 0 or head[1] >= ROWS)
            hit_body = head in body_to_check
            hit_obstacle = head in obstacles

            if hit_wall or hit_body or hit_obstacle:
                game_over = True
                play_effect(sound_over)
                stop_music()
            else:
                snake.insert(0, head)
                if not eating:
                    snake.pop()
                else:
                    score += 10
                    if score % 30 == 0:
                        spawn_bomb()
                    play_effect(sound_eat)
                    fx, fy = cell_center(food)
                    spawn_eat_particles(fx, fy)
                    if score > best_score:
                        best_score = score
                        save_record(best_score)
                    food = make_food(snake, obstacles)
                    if food is None:
                        game_over = True
                        play_effect(sound_over)
                        stop_music()

        # رسم
        if menu_active:
            draw_menu()
        else:
            screen.blit(background, (0, 0))
            draw_ambient(now)
            draw_hud()
            draw_obstacles()
            draw_apple(food, now)
            draw_bombs(now)
            draw_explosions()
            draw_snake()
            draw_controls()

        if not menu_active and paused and not game_over:
            draw_pause()
        if not menu_active and game_over:
            draw_game_over()

        pygame.display.flip()
        await asyncio.sleep(0)  # اجازه می‌دهد مرورگر در هر فریم کنترل را پس بگیرد.

    stop_music()
    pygame.quit()

asyncio.run(main())
