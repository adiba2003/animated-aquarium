"""
Animated Aquarium v2.0 (PyOpenGL + GLUT)
Install:
    pip install PyOpenGL PyOpenGL_accelerate
Run:
    python animated_aquarium.py
"""

from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math
import sys

# ---------------- LOGICAL WORLD & WINDOW ----------------
WIDTH = 1000
HEIGHT = 680
WATER_TOP = HEIGHT - 55

win_w = WIDTH
win_h = HEIGHT

# ---------------- GLOBAL SIMULATION STATE ----------------
fish_list = []
small_fish_list = []
jellyfish_list = []
bubbles = []
foods = []
pearls = []
particles = []
ripples = []
floating_texts = []
rain_drops = []

big_stones = []
colorful_pebbles = []
seaweeds = []
back_seaweeds = []
grass_group = None
sand_grains = []
glowing_creatures = []
sun_rays = []
stars = []
moon = None
treasure_chest = None
crab = None
shark = None
time_of_day = None
score_system = None

speed = 1.0
small_fish_speed_multiplier = 0.85
sim_time = 0.0
food_spawn_timer = 0
pearl_spawn_timer = 0
shark_enabled = False
paused = False
show_hud = True
bounce_mode = True  # True = bounce off glass walls, False = wrap around

# Water current: 0 = Calm, 1 = Gentle Right, -1 = Gentle Left
current_modes = [0.0, 0.75, -0.75]
current_labels = ["Calm", "Right ->", "<- Left"]
current_idx = 0

# Weather: "clear" or "rain"
weather_mode = "clear"

# Mouse drag state
selected_fish = None
selected_small_fish = None
selected_jellyfish = None
mouse_dragging = False
last_mouse_x = 0.0
last_mouse_y = 0.0

COLOR_NAMES = ["Red", "Orange", "Golden", "Green", "Blue", "Purple", "Pink", "Cyan"]


# ---------------- HELPER DRAWING FUNCTIONS ----------------
def clamp01(v):
    return max(0.0, min(1.0, v))


def draw_ellipse(cx, cy, rx, ry, segments=28):
    glBegin(GL_POLYGON)
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        glVertex2f(cx + rx * math.cos(angle), cy + ry * math.sin(angle))
    glEnd()


def draw_ellipse_outline(cx, cy, rx, ry, segments=28):
    glBegin(GL_LINE_LOOP)
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        glVertex2f(cx + rx * math.cos(angle), cy + ry * math.sin(angle))
    glEnd()


def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_12, color=(1.0, 1.0, 1.0, 1.0)):
    glColor4f(*color)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))


def draw_rect(x1, y1, x2, y2, color):
    glColor4f(*color)
    glBegin(GL_QUADS)
    glVertex2f(x1, y1)
    glVertex2f(x2, y1)
    glVertex2f(x2, y2)
    glVertex2f(x1, y2)
    glEnd()


def get_current_strength():
    return current_modes[current_idx]


def water_surface_y(x):
    return WATER_TOP + math.sin(x * 0.02 + sim_time * 2.4) * 5.0 + math.cos(x * 0.047 - sim_time * 1.7) * 2.5


def screen_to_world(x, y):
    wx = x * (WIDTH / float(max(1, win_w)))
    wy = (win_h - y) * (HEIGHT / float(max(1, win_h)))
    return wx, wy


# ---------------- EFFECTS (PARTICLES, RIPPLES, FLOATING TEXT) ----------------
class Particle:
    def __init__(self, x, y, vx, vy, color, size=3.0, life=35, gravity=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self):
        self.x += self.vx + get_current_strength() * 0.25
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1
        return self.life > 0

    def draw(self):
        alpha = self.life / float(self.max_life)
        glColor4f(self.color[0], self.color[1], self.color[2], alpha)
        glPointSize(self.size)
        glBegin(GL_POINTS)
        glVertex2f(self.x, self.y)
        glEnd()


class Ripple:
    def __init__(self, x, y, color=(0.8, 0.95, 1.0), max_r=42.0, speed_r=1.8):
        self.x = x
        self.y = y
        self.r = 4.0
        self.max_r = max_r
        self.speed_r = speed_r
        self.color = color

    def update(self):
        self.r += self.speed_r
        return self.r < self.max_r

    def draw(self):
        alpha = (1.0 - self.r / self.max_r) * 0.75
        glColor4f(self.color[0], self.color[1], self.color[2], alpha)
        glLineWidth(1.8)
        draw_ellipse_outline(self.x, self.y, self.r, self.r * 0.72, 28)
        glLineWidth(1.0)


class FloatingText:
    def __init__(self, x, y, text, color=(1.0, 1.0, 0.6)):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 55
        self.max_life = 55

    def update(self):
        self.y += 0.9
        self.life -= 1
        return self.life > 0

    def draw(self):
        alpha = self.life / float(self.max_life)
        draw_text(self.x + 1, self.y - 1, self.text, GLUT_BITMAP_HELVETICA_18, (0.0, 0.0, 0.0, alpha * 0.7))
        draw_text(self.x, self.y, self.text, GLUT_BITMAP_HELVETICA_18, (self.color[0], self.color[1], self.color[2], alpha))


def spawn_burst(x, y, color, count=10, speed_max=2.5, gravity=0.0):
    for _ in range(count):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(0.6, speed_max)
        particles.append(Particle(
            x, y,
            math.cos(ang) * spd,
            math.sin(ang) * spd,
            color,
            size=random.uniform(2.0, 4.5),
            life=random.randint(20, 42),
            gravity=gravity
        ))


# ---------------- SCORE SYSTEM (CLEAN, NO COMBO) ----------------
class ScoreSystem:
    def __init__(self):
        self.food_score = 0
        self.fish_score = 0
        self.pearl_score = 0
        self.bonus_score = 0
        self.total_score = 0
        self.high_score = 0

    def _recalc(self):
        self.total_score = self.food_score + self.fish_score + self.pearl_score + self.bonus_score
        if self.total_score > self.high_score:
            self.high_score = self.total_score

    def add_food_score(self, points, x=None, y=None):
        self.food_score += points
        self._recalc()
        if x is not None:
            floating_texts.append(FloatingText(x - 12, y + 12, f"+{points}", (1.0, 0.85, 0.3)))
        print(f"[FOOD] +{points} | Food: {self.food_score} | Total: {self.total_score}")

    def add_small_fish_score(self, points, x=None, y=None):
        self.fish_score += points
        self._recalc()
        if x is not None:
            floating_texts.append(FloatingText(x - 16, y + 16, f"+{points}", (0.4, 1.0, 0.7)))
        print(f"[HUNT] +{points} | Fish: {self.fish_score} | Total: {self.total_score}")

    def add_pearl_score(self, points, x=None, y=None):
        self.pearl_score += points
        self._recalc()
        if x is not None:
            floating_texts.append(FloatingText(x - 20, y + 18, f"+{points} PEARL!", (1.0, 0.95, 0.4)))
        print(f"[PEARL] +{points} | Pearl: {self.pearl_score} | Total: {self.total_score}")

    def add_bonus_score(self, points, label, x=None, y=None):
        self.bonus_score += points
        self._recalc()
        if x is not None:
            floating_texts.append(FloatingText(x - 18, y + 18, f"+{points} {label}", (1.0, 0.55, 0.45)))

    def reset(self):
        self.food_score = 0
        self.fish_score = 0
        self.pearl_score = 0
        self.bonus_score = 0
        self.total_score = 0


# ---------------- SMALL FISH (SCHOOLING + EVASION) ----------------
class SmallFish:
    def __init__(self, x=None, y=None):
        self.x = random.randint(60, WIDTH - 60) if x is None else x
        self.y = random.randint(100, WATER_TOP - 50) if y is None else y
        self.dir = random.choice([1, -1])
        self.vx = random.uniform(1.0, 1.9) * self.dir
        self.vy = random.uniform(-0.35, 0.35)
        self.scale = random.uniform(0.55, 0.72)
        self.color = (
            random.uniform(0.45, 0.95),
            random.uniform(0.65, 1.0),
            random.uniform(0.55, 1.0),
        )
        self.tail_phase = random.uniform(0, 2 * math.pi)
        self.is_selected = False
        self.selection_glow = 0

    def move(self):
        if self.is_selected:
            return

        # Boids-lite schooling: separation & gentle alignment with nearby small fish
        sep_x, sep_y = 0.0, 0.0
        align_vx, align_vy, neighbors = 0.0, 0.0, 0
        for other in small_fish_list:
            if other is self:
                continue
            dx = self.x - other.x
            dy = self.y - other.y
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 34:
                sep_x += (dx / dist) * 0.22
                sep_y += (dy / dist) * 0.22
            if dist < 95:
                align_vx += other.vx
                align_vy += other.vy
                neighbors += 1

        if neighbors > 0:
            self.vx += ((align_vx / neighbors) - self.vx) * 0.02
            self.vy += ((align_vy / neighbors) - self.vy) * 0.02

        self.vx += sep_x
        self.vy += sep_y

        # Flee from big fish
        fleeing = False
        for bf in fish_list:
            dx = self.x - bf.x
            dy = self.y - bf.y
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 85:
                self.vx += (dx / dist) * 0.35
                self.vy += (dy / dist) * 0.35
                fleeing = True

        # Flee strongly from shark
        if shark_enabled and shark:
            dx = self.x - shark.x
            dy = self.y - shark.y
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 150:
                self.vx += (dx / dist) * 0.65
                self.vy += (dy / dist) * 0.65
                fleeing = True

        # Subtle wandering
        self.vy += math.sin(sim_time * 2.0 + self.tail_phase * 0.05) * 0.015

        # Normalize velocity limits
        spd = math.hypot(self.vx, self.vy)
        max_spd = 3.2 if fleeing else 1.8
        min_spd = 0.85
        if spd > max_spd:
            self.vx = (self.vx / spd) * max_spd
            self.vy = (self.vy / spd) * max_spd
        elif spd < min_spd:
            self.vx = self.dir * min_spd

        step = speed * small_fish_speed_multiplier
        self.x += self.vx * step + get_current_strength() * 0.35
        self.y += self.vy * step

        if abs(self.vx) > 0.1:
            self.dir = 1 if self.vx > 0 else -1

        # Wall handling
        if bounce_mode:
            if self.x < 28:
                self.x = 28
                self.vx = abs(self.vx)
                self.dir = 1
            elif self.x > WIDTH - 28:
                self.x = WIDTH - 28
                self.vx = -abs(self.vx)
                self.dir = -1
        else:
            if self.x > WIDTH + 20:
                self.x = -20
            elif self.x < -20:
                self.x = WIDTH + 20

        if self.y < 82:
            self.y = 82
            self.vy = abs(self.vy)
        elif self.y > WATER_TOP - 24:
            self.y = WATER_TOP - 24
            self.vy = -abs(self.vy)

        self.tail_phase += (0.48 if fleeing else 0.28) * max(0.6, speed)

    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.selection_glow = 24

    def update_selection_glow(self):
        if self.selection_glow > 0:
            self.selection_glow -= 1

    def is_point_inside(self, px, py):
        rx = 28 * self.scale + 10
        ry = 18 * self.scale + 10
        return ((px - self.x) ** 2) / (rx ** 2) + ((py - self.y) ** 2) / (ry ** 2) <= 1.0

    def draw(self, is_night=False):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)

        if self.selection_glow > 0 or self.is_selected:
            glow_alpha = 0.48 if self.is_selected else (self.selection_glow / 24.0) * 0.45
            glColor4f(1.0, 1.0, 0.25, glow_alpha)
            draw_ellipse(0, 0, 32 * self.scale, 22 * self.scale, 24)

        glScalef(self.scale * self.dir, self.scale, 1)
        brightness = 0.72 if is_night else 1.0
        wag = math.sin(self.tail_phase) * 5.0

        # Tail
        glColor3f(self.color[0] * 0.78 * brightness, self.color[1] * 0.78 * brightness, self.color[2] * 0.78 * brightness)
        glBegin(GL_TRIANGLES)
        glVertex2f(-16, 0)
        glVertex2f(-35, 13 + wag)
        glVertex2f(-35, -13 + wag)
        glEnd()

        # Body (centered around 0,0)
        glColor3f(self.color[0] * brightness, self.color[1] * brightness, self.color[2] * brightness)
        draw_ellipse(2, 0, 22, 11, 20)

        # Tiny dorsal fin
        glColor3f(self.color[0] * 0.85 * brightness, self.color[1] * 0.85 * brightness, self.color[2] * 0.85 * brightness)
        glBegin(GL_TRIANGLES)
        glVertex2f(-4, 9)
        glVertex2f(-12, 18)
        glVertex2f(6, 9)
        glEnd()

        # Neon shimmer stripe at night
        if is_night:
            glColor4f(0.5, 1.0, 1.0, 0.55)
            glLineWidth(2.0)
            glBegin(GL_LINES)
            glVertex2f(-12, 0)
            glVertex2f(14, 0)
            glEnd()
            glLineWidth(1.0)

        # Eye
        glColor3f(1.0, 1.0, 1.0)
        draw_ellipse(13, 3, 3.2, 3.2, 12)
        glColor3f(0.05, 0.05, 0.08)
        draw_ellipse(14, 3, 1.6, 1.6, 10)

        glPopMatrix()


# ---------------- BIG FISH (GROWTH, ENERGY, ANIMATED FINS, PANIC) ----------------
class Fish:
    def __init__(self, x=None, y=None, color_index=None):
        self.x = random.randint(100, WIDTH - 100) if x is None else x
        self.y = random.randint(120, WATER_TOP - 60) if y is None else y
        self.dir = random.choice([1, -1])
        self.dx = random.uniform(0.75, 1.55)
        self.bob_phase = random.uniform(0, 2 * math.pi)
        self.tail_phase = random.uniform(0, 2 * math.pi)
        self.scale = random.uniform(0.88, 1.02)
        self.max_scale = 1.45
        self.energy = random.uniform(68.0, 100.0)
        self.eating_animation = 0
        self.panic_timer = 0
        self.is_selected = False
        self.selection_glow = 0

        self.color_schemes = [
            ((1.0, 0.30, 0.30), (1.0, 0.55, 0.50), (0.08, 0.08, 0.1), (1.0, 0.85, 0.80)),
            ((1.0, 0.58, 0.18), (1.0, 0.78, 0.32), (0.08, 0.08, 0.1), (1.0, 0.92, 0.60)),
            ((1.0, 0.82, 0.20), (1.0, 0.92, 0.45), (0.08, 0.08, 0.1), (1.0, 0.97, 0.68)),
            ((0.25, 0.82, 0.40), (0.48, 0.96, 0.58), (0.08, 0.08, 0.1), (0.72, 1.0, 0.72)),
            ((0.20, 0.55, 1.00), (0.45, 0.76, 1.00), (0.08, 0.08, 0.1), (0.68, 0.88, 1.0)),
            ((0.78, 0.30, 0.88), (0.92, 0.56, 0.98), (0.08, 0.08, 0.1), (0.95, 0.75, 1.0)),
            ((1.0, 0.42, 0.68), (1.0, 0.68, 0.84), (0.08, 0.08, 0.1), (1.0, 0.82, 0.92)),
            ((0.22, 0.88, 0.90), (0.50, 0.98, 1.00), (0.08, 0.08, 0.1), (0.72, 1.0, 1.0)),
        ]
        if color_index is None:
            idx = random.randrange(len(self.color_schemes))
        else:
            idx = color_index % len(self.color_schemes)
        self.color_index = idx
        self.colors = self.color_schemes[idx]
        self.has_stripes = random.choice([True, False])
        self.stripe_color = (
            clamp01(self.colors[0][0] * 0.4 + 0.55),
            clamp01(self.colors[0][1] * 0.4 + 0.55),
            clamp01(self.colors[0][2] * 0.4 + 0.55),
        )

    def _find_nearest(self, items, max_dist):
        if not items:
            return None
        nearest = min(items, key=lambda o: math.hypot(o.x - self.x, o.y - self.y))
        if math.hypot(nearest.x - self.x, nearest.y - self.y) < max_dist:
            return nearest
        return None

    def move_towards(self, tx, ty, boost=2.1):
        # Move mouth position toward target
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist > 4.0:
            step = boost * speed
            self.x += (dx / dist) * step
            self.y += (dy / dist) * step
            if abs(dx) > 1.5:
                self.dir = 1 if dx > 0 else -1
        return dist < (26 * self.scale)

    def eat(self, energy_gain=22.0, growth=0.035):
        self.eating_animation = 14
        self.energy = min(100.0, self.energy + energy_gain)
        if self.scale < self.max_scale:
            self.scale = min(self.max_scale, self.scale + growth)
        # Bubble puff on gulp
        mouth_x = self.x + self.dir * (42 * self.scale)
        spawn_burst(mouth_x, self.y, (0.9, 0.96, 1.0), count=5, speed_max=1.6, gravity=0.05)

    def move(self):
        if self.eating_animation > 0:
            self.eating_animation -= 1
        if self.panic_timer > 0:
            self.panic_timer -= 1
        if self.is_selected:
            self.tail_phase += 0.35
            return None

        # Slow energy decay (never dies, just gets hungry and seeks food harder)
        self.energy = max(12.0, self.energy - 0.018 * max(0.5, speed))

        chasing = False

        # Highest priority: flee from Shark
        if shark_enabled and shark:
            dx = self.x - shark.x
            dy = self.y - shark.y
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 145:
                flee_spd = 2.9 * max(0.7, speed)
                self.x += (dx / dist) * flee_spd
                self.y += (dy / dist) * flee_spd
                if abs(dx) > 1.0:
                    self.dir = 1 if dx > 0 else -1
                if self.panic_timer == 0:
                    floating_texts.append(FloatingText(self.x - 10, self.y + 30 * self.scale, "!", (1.0, 0.35, 0.35)))
                    ripples.append(Ripple(self.x, self.y, (1.0, 0.55, 0.55), 32, 2.2))
                self.panic_timer = 26
                self.tail_phase += 0.55 * max(0.7, speed)
                self._clamp_bounds()
                return None

        # Priority 1: Golden Pearls (high value!)
        target_pearl = self._find_nearest(pearls, 190)
        if target_pearl:
            chasing = True
            if self.move_towards(target_pearl.x, target_pearl.y, boost=2.55):
                self.tail_phase += 0.42
                return ("pearl", target_pearl)

        # Priority 2: Small Fish
        if not chasing:
            target_sf = self._find_nearest(small_fish_list, 115)
            if target_sf:
                chasing = True
                if self.move_towards(target_sf.x, target_sf.y, boost=2.25):
                    self.tail_phase += 0.42
                    return ("small_fish", target_sf)

        # Priority 3: Food
        if not chasing:
            sense_range = 175 if self.energy < 45 else 135
            target_food = self._find_nearest(foods, sense_range)
            if target_food:
                chasing = True
                if self.move_towards(target_food.x, target_food.y, boost=2.15):
                    self.tail_phase += 0.38
                    return ("food", target_food)

        # Default relaxed swimming
        if not chasing:
            self.x += self.dx * self.dir * speed + get_current_strength() * 0.4
            self.y += math.sin(sim_time * 1.4 + self.bob_phase) * 0.32

        self.tail_phase += (0.38 if chasing else 0.20) * max(0.6, speed)
        self._clamp_bounds()
        return None

    def _clamp_bounds(self):
        margin_x = 50 * self.scale
        if bounce_mode:
            if self.x < margin_x:
                self.x = margin_x
                self.dir = 1
            elif self.x > WIDTH - margin_x:
                self.x = WIDTH - margin_x
                self.dir = -1
        else:
            if self.x > WIDTH + margin_x:
                self.x = -margin_x
            elif self.x < -margin_x:
                self.x = WIDTH + margin_x

        self.y = max(92.0, min(WATER_TOP - 34.0 * self.scale, self.y))

    def is_point_inside(self, px, py):
        rx = 48 * self.scale
        ry = 26 * self.scale
        return ((px - self.x) ** 2) / (rx ** 2) + ((py - self.y) ** 2) / (ry ** 2) <= 1.0

    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.selection_glow = 24

    def update_selection_glow(self):
        if self.selection_glow > 0:
            self.selection_glow -= 1

    def draw(self, is_night=False):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)

        brightness = 0.68 if is_night else 1.0

        # Subtle panic outline when fleeing shark
        if self.panic_timer > 0:
            glColor4f(1.0, 0.3, 0.25, 0.28)
            draw_ellipse(0, 0, 56 * self.scale, 32 * self.scale, 28)

        # Selection glow
        if self.selection_glow > 0 or self.is_selected:
            glow_alpha = 0.50 if self.is_selected else (self.selection_glow / 24.0) * 0.45
            glColor4f(1.0, 0.95, 0.25, glow_alpha)
            draw_ellipse(0, 0, 58 * self.scale, 33 * self.scale, 32)

        # Hungry indicator bar (only shown when energy < 40%)
        if self.energy < 40.0 and not self.is_selected:
            bw = 38.0
            by = 30.0 * self.scale
            draw_rect(-bw / 2, by, bw / 2, by + 5, (0.05, 0.05, 0.1, 0.65))
            ratio = clamp01(self.energy / 100.0)
            bar_col = (1.0, 0.32, 0.25, 0.9) if ratio < 0.25 else (1.0, 0.78, 0.2, 0.9)
            draw_rect(-bw / 2 + 1, by + 1, -bw / 2 + 1 + (bw - 2) * ratio, by + 4, bar_col)

        glScalef(self.scale * self.dir, self.scale, 1)
        wag = math.sin(self.tail_phase) * 8.0
        fin_flutter = math.sin(self.tail_phase * 1.3) * 3.0

        # Dorsal fin
        glColor3f(self.colors[1][0] * brightness, self.colors[1][1] * brightness, self.colors[1][2] * brightness)
        glBegin(GL_POLYGON)
        glVertex2f(-16, 16)
        glVertex2f(-26, 31)
        glVertex2f(6, 26)
        glVertex2f(14, 15)
        glEnd()

        # Ventral fin
        glBegin(GL_TRIANGLES)
        glVertex2f(-6, -15)
        glVertex2f(-20, -27)
        glVertex2f(5, -18)
        glEnd()

        # Animated tail fin
        glColor3f(self.colors[1][0] * brightness, self.colors[1][1] * brightness, self.colors[1][2] * brightness)
        glBegin(GL_POLYGON)
        glVertex2f(-36, 0)
        glVertex2f(-64, 24 + wag)
        glVertex2f(-54, wag * 0.4)
        glVertex2f(-64, -24 + wag)
        glEnd()

        # Main organic body
        glColor3f(self.colors[0][0] * brightness, self.colors[0][1] * brightness, self.colors[0][2] * brightness)
        draw_ellipse(2, 0, 42, 20, 32)

        # Brighter upper belly highlight
        glColor3f(
            clamp01(self.colors[0][0] + 0.16) * brightness,
            clamp01(self.colors[0][1] + 0.16) * brightness,
            clamp01(self.colors[0][2] + 0.16) * brightness,
        )
        draw_ellipse(4, 6, 30, 8, 22)

        # Stripes (clipped visually inside body)
        if self.has_stripes:
            glColor4f(
                self.stripe_color[0] * brightness,
                self.stripe_color[1] * brightness,
                self.stripe_color[2] * brightness,
                0.78,
            )
            for sx, sh in [(-18, 13), (-3, 17), (12, 15)]:
                glBegin(GL_QUADS)
                glVertex2f(sx, -sh)
                glVertex2f(sx + 6, -sh)
                glVertex2f(sx + 4, sh)
                glVertex2f(sx - 2, sh)
                glEnd()

        # Fluttering pectoral fin
        glColor4f(
            self.colors[3][0] * brightness,
            self.colors[3][1] * brightness,
            self.colors[3][2] * brightness,
            0.85,
        )
        glBegin(GL_TRIANGLES)
        glVertex2f(6, -2)
        glVertex2f(-12, -8 + fin_flutter)
        glVertex2f(-8, -16 + fin_flutter)
        glEnd()

        # Gill curve
        glColor4f(0.15, 0.08, 0.08, 0.55)
        glLineWidth(1.6)
        glBegin(GL_LINE_STRIP)
        for i in range(9):
            t = (i / 8.0) - 0.5
            glVertex2f(17 - abs(t) * 6, t * 20)
        glEnd()
        glLineWidth(1.0)

        # Eye
        glColor3f(1.0, 1.0, 1.0)
        draw_ellipse(27, 6, 5.2, 4.6, 16)
        glColor3f(*self.colors[2])
        draw_ellipse(28.5, 6, 2.7, 2.7, 14)
        glColor3f(1.0, 1.0, 1.0)
        glPointSize(2.2)
        glBegin(GL_POINTS)
        glVertex2f(27.5, 7.5)
        glEnd()

        # Mouth (opens on eating!)
        if self.eating_animation > 0:
            glColor3f(0.28, 0.06, 0.06)
            glBegin(GL_TRIANGLES)
            glVertex2f(35, 0)
            glVertex2f(46, 6)
            glVertex2f(46, -6)
            glEnd()
        else:
            glColor4f(0.25, 0.1, 0.1, 0.7)
            glBegin(GL_LINES)
            glVertex2f(37, -2)
            glVertex2f(43, -1)
            glEnd()

        glPopMatrix()


# ---------------- PREDATOR SHARK ----------------
class Shark:
    def __init__(self):
        self.x = WIDTH * 0.25
        self.y = HEIGHT * 0.62
        self.dir = 1
        self.vx = 1.6
        self.vy = 0.0
        self.tail_phase = 0.0
        self.jaw_open = 0.0

    def move(self):
        target = None
        if small_fish_list:
            nearest = min(small_fish_list, key=lambda sf: math.hypot(sf.x - self.x, sf.y - self.y))
            if math.hypot(nearest.x - self.x, nearest.y - self.y) < 220:
                target = nearest

        if target:
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.hypot(dx, dy)
            if dist > 4:
                spd = 2.15 * max(0.7, speed)
                self.vx = (dx / dist) * spd
                self.vy = (dy / dist) * spd
                self.x += self.vx
                self.y += self.vy
                if abs(dx) > 1.5:
                    self.dir = 1 if dx > 0 else -1
            self.jaw_open = min(1.0, self.jaw_open + 0.08)
            self.tail_phase += 0.36 * max(0.7, speed)

            if dist < 44:
                # Eat small fish!
                small_fish_list.remove(target)
                spawn_burst(target.x, target.y, (1.0, 0.5, 0.45), count=10, speed_max=2.4)
                ripples.append(Ripple(target.x, target.y, (1.0, 0.45, 0.45), 38, 2.0))
                floating_texts.append(FloatingText(self.x - 16, self.y + 38, "CHOMP!", (1.0, 0.4, 0.35)))
                print("[SHARK] Caught a small fish!")
        else:
            self.x += self.dir * 1.65 * max(0.6, speed)
            self.y += math.sin(sim_time * 1.1) * 0.45
            self.jaw_open = max(0.0, self.jaw_open - 0.05)
            self.tail_phase += 0.22 * max(0.6, speed)

        # Bounce neatly inside aquarium
        if self.x < 95:
            self.x = 95
            self.dir = 1
        elif self.x > WIDTH - 95:
            self.x = WIDTH - 95
            self.dir = -1
        self.y = max(135.0, min(WATER_TOP - 55.0, self.y))

    def draw(self, is_night=False):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glScalef(self.dir, 1, 1)

        b = 0.72 if is_night else 1.0
        wag = math.sin(self.tail_phase) * 12.0

        # Subtle menacing aura when hunting
        if self.jaw_open > 0.2:
            glColor4f(1.0, 0.2, 0.2, 0.14 * self.jaw_open)
            draw_ellipse(0, 0, 96, 46, 30)

        # Crescent tail fin
        glColor3f(0.30 * b, 0.37 * b, 0.46 * b)
        glBegin(GL_POLYGON)
        glVertex2f(-68, 0)
        glVertex2f(-106, 34 + wag)
        glVertex2f(-90, 2 + wag * 0.35)
        glVertex2f(-102, -26 + wag)
        glEnd()

        # Tall dorsal fin
        glColor3f(0.28 * b, 0.35 * b, 0.44 * b)
        glBegin(GL_POLYGON)
        glVertex2f(-14, 18)
        glVertex2f(-32, 50)
        glVertex2f(14, 22)
        glEnd()

        # Small rear dorsal fin
        glBegin(GL_TRIANGLES)
        glVertex2f(-48, 10)
        glVertex2f(-58, 22)
        glVertex2f(-38, 12)
        glEnd()

        # Upper body
        glColor3f(0.34 * b, 0.42 * b, 0.52 * b)
        draw_ellipse(0, 2, 74, 24, 34)

        # Pale belly
        glColor3f(0.76 * b, 0.80 * b, 0.86 * b)
        draw_ellipse(6, -9, 54, 12, 26)

        # Pectoral fin
        glColor3f(0.27 * b, 0.34 * b, 0.43 * b)
        glBegin(GL_TRIANGLES)
        glVertex2f(12, -8)
        glVertex2f(-18, -36)
        glVertex2f(-10, -10)
        glEnd()

        # Gill slits
        glColor4f(0.12, 0.14, 0.18, 0.75)
        glLineWidth(2.0)
        for gx in [22, 29, 36]:
            glBegin(GL_LINES)
            glVertex2f(gx, -4)
            glVertex2f(gx - 3, 10)
            glEnd()
        glLineWidth(1.0)

        # Mouth + sharp teeth
        jaw = 4.0 + self.jaw_open * 7.0
        glColor3f(0.18, 0.04, 0.05)
        glBegin(GL_TRIANGLES)
        glVertex2f(42, -5)
        glVertex2f(69, -2 + jaw * 0.4)
        glVertex2f(64, -9 - jaw * 0.5)
        glEnd()

        glColor3f(0.95, 0.95, 0.92)
        for tx in [48, 55, 62]:
            glBegin(GL_TRIANGLES)
            glVertex2f(tx, -3)
            glVertex2f(tx + 3, -3)
            glVertex2f(tx + 1.5, -8)
            glEnd()

        # Fierce eye
        glColor3f(0.05, 0.05, 0.08)
        draw_ellipse(52, 8, 3.6, 2.8, 12)
        glColor3f(1.0, 0.25, 0.2) if self.jaw_open > 0.35 else glColor3f(0.95, 0.95, 0.95)
        glPointSize(2.0)
        glBegin(GL_POINTS)
        glVertex2f(53, 8.8)
        glEnd()

        glPopMatrix()


# ---------------- BIOLUMINESCENT JELLYFISH ----------------
class Jellyfish:
    def __init__(self, x=None, y=None):
        self.x = random.randint(90, WIDTH - 90) if x is None else x
        self.y = random.randint(180, WATER_TOP - 80) if y is None else y
        self.phase = random.uniform(0, 2 * math.pi)
        self.vx = random.uniform(-0.25, 0.25)
        self.size = random.uniform(18, 26)
        self.palette = random.choice([
            (0.95, 0.42, 0.85),  # neon magenta
            (0.35, 0.88, 1.00),  # electric cyan
            (0.68, 0.50, 1.00),  # violet
            (1.00, 0.62, 0.45),  # coral peach
        ])
        self.is_selected = False
        self.selection_glow = 0

    def move(self):
        if self.is_selected:
            self.phase += 0.08
            return
        self.phase += 0.06 * max(0.5, speed)
        pulse_lift = max(0.0, math.sin(self.phase)) * 0.72 - 0.30
        self.y += pulse_lift * max(0.6, speed)
        self.x += self.vx + get_current_strength() * 0.35 + math.sin(sim_time * 0.8 + self.phase * 0.2) * 0.18

        if self.y > WATER_TOP - 42:
            self.y = WATER_TOP - 42
        elif self.y < 135:
            self.y = 135
        if self.x < 40:
            self.x = 40
            self.vx = abs(self.vx)
        elif self.x > WIDTH - 40:
            self.x = WIDTH - 40
            self.vx = -abs(self.vx)

    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.selection_glow = 20

    def update_selection_glow(self):
        if self.selection_glow > 0:
            self.selection_glow -= 1

    def is_point_inside(self, px, py):
        return math.hypot(px - self.x, py - self.y) <= self.size * 1.25

    def draw(self, is_night=False):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)

        pulse = math.sin(self.phase)
        bell_rx = self.size * (1.0 - 0.12 * pulse)
        bell_ry = self.size * (0.68 + 0.16 * pulse)
        c = self.palette

        if self.is_selected or self.selection_glow > 0:
            glColor4f(1.0, 1.0, 0.4, 0.35)
            draw_ellipse(0, 0, bell_rx + 10, bell_ry + 10, 24)

        # Bioluminescent halo at night
        if is_night:
            glColor4f(c[0], c[1], c[2], 0.22 + 0.08 * pulse)
            draw_ellipse(0, 0, bell_rx * 1.65, bell_ry * 1.65, 24)

        # Flowing tentacles
        glLineWidth(2.0)
        for i in range(5):
            tx = (i - 2) * (bell_rx * 0.34)
            alpha = 0.72 if is_night else 0.52
            glColor4f(c[0], c[1], c[2], alpha)
            glBegin(GL_LINE_STRIP)
            for s in range(12):
                t = s / 11.0
                wave = math.sin(self.phase * 1.4 - t * 4.5 + i * 0.7) * (6.0 * t)
                glVertex2f(tx + wave, -bell_ry * 0.1 - t * self.size * 2.1)
            glEnd()
            # Glowing tentacle tip at night
            if is_night:
                wave_end = math.sin(self.phase * 1.4 - 4.5 + i * 0.7) * 6.0
                glColor4f(1.0, 1.0, 1.0, 0.85)
                glPointSize(3.0)
                glBegin(GL_POINTS)
                glVertex2f(tx + wave_end, -bell_ry * 0.1 - self.size * 2.1)
                glEnd()
        glLineWidth(1.0)

        # Dome bell (top semicircle)
        bell_alpha = 0.78 if is_night else 0.56
        glColor4f(c[0], c[1], c[2], bell_alpha)
        glBegin(GL_POLYGON)
        for i in range(21):
            ang = math.pi * (i / 20.0)
            glVertex2f(bell_rx * math.cos(ang), bell_ry * math.sin(ang))
        glEnd()

        # Inner bright dome highlight
        glColor4f(min(1.0, c[0] + 0.3), min(1.0, c[1] + 0.3), min(1.0, c[2] + 0.3), 0.55)
        glBegin(GL_POLYGON)
        for i in range(17):
            ang = math.pi * (i / 16.0)
            glVertex2f(bell_rx * 0.58 * math.cos(ang), bell_ry * 0.58 * math.sin(ang) + 2)
        glEnd()

        glPopMatrix()


# ---------------- FOOD & GOLDEN PEARLS ----------------
class Food:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.size = 5.5
        self.sink_speed = random.uniform(0.45, 1.15)
        self.life = 420
        self.color = (random.uniform(0.75, 0.95), random.uniform(0.42, 0.65), random.uniform(0.18, 0.35))
        self.sway_phase = random.uniform(0, 2 * math.pi)
        self.crumbs = [(random.uniform(-6, 6), random.uniform(-6, 6), random.uniform(1.2, 2.6)) for _ in range(5)]

    def update(self):
        if self.y > 58:
            self.y -= self.sink_speed
            self.x += get_current_strength() * 0.5 + math.sin(sim_time * 3.0 + self.sway_phase) * 0.25
        self.x = max(16, min(WIDTH - 16, self.x))
        self.life -= 1
        return self.life > 0

    def draw(self):
        fade = min(1.0, self.life / 60.0)
        glColor4f(1.0, 0.85, 0.4, 0.28 * fade)
        draw_ellipse(self.x, self.y, 9.5, 9.5, 18)

        glColor4f(self.color[0], self.color[1], self.color[2], fade)
        draw_ellipse(self.x, self.y, self.size, self.size * 0.72, 14)

        glColor4f(clamp01(self.color[0] + 0.18), clamp01(self.color[1] + 0.18), clamp01(self.color[2] + 0.1), fade)
        for ox, oy, sz in self.crumbs:
            glPointSize(sz)
            glBegin(GL_POINTS)
            glVertex2f(self.x + ox, self.y + oy)
            glEnd()


class GoldenPearl:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-0.7, 0.7)
        self.vy = random.uniform(0.9, 1.45)
        self.target_y = random.uniform(180, WATER_TOP - 90)
        self.life = 520
        self.phase = random.uniform(0, 2 * math.pi)

    def update(self):
        self.phase += 0.1
        if self.y < self.target_y:
            self.y += self.vy
        else:
            self.y += math.sin(self.phase) * 0.35
        self.x += self.vx * 0.35 + get_current_strength() * 0.25
        self.x = max(40, min(WIDTH - 40, self.x))
        self.life -= 1
        return self.life > 0

    def draw(self, is_night=False):
        fade = min(1.0, self.life / 70.0)
        pulse = 1.0 + 0.2 * math.sin(self.phase * 1.8)
        glColor4f(1.0, 0.92, 0.35, (0.36 if is_night else 0.26) * fade)
        draw_ellipse(self.x, self.y, 15 * pulse, 15 * pulse, 20)

        glColor4f(1.0, 0.88, 0.28, fade)
        draw_ellipse(self.x, self.y, 8.2, 8.2, 18)

        glColor4f(1.0, 1.0, 0.9, fade)
        draw_ellipse(self.x - 2.5, self.y + 2.5, 2.8, 2.8, 12)


# ---------------- TREASURE CHEST & WALKING CRAB ----------------
class TreasureChest:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.is_open = True
        self.lid_angle = 1.0  # 0 = closed, 1 = open
        self.pearl_timer = 140
        self.bubble_timer = 0

    def toggle(self):
        self.is_open = not self.is_open
        spawn_burst(self.x, self.y + 28, (1.0, 0.9, 0.35), count=14, speed_max=2.6)
        label = "OPEN!" if self.is_open else "CLOSED"
        floating_texts.append(FloatingText(self.x - 26, self.y + 52, label, (1.0, 0.88, 0.35)))
        print(f"[CHEST] Treasure chest {label.lower()}")

    def is_point_inside(self, px, py):
        return (self.x - 42 <= px <= self.x + 42) and (self.y - 6 <= py <= self.y + 54)

    def update(self):
        target = 1.0 if self.is_open else 0.0
        self.lid_angle += (target - self.lid_angle) * 0.1

        if self.is_open:
            self.bubble_timer += 1
            if self.bubble_timer >= 14:
                self.bubble_timer = 0
                bubbles.append(Bubble(self.x + random.randint(-14, 14), self.y + 26, small=True))

            self.pearl_timer -= 1
            if self.pearl_timer <= 0 and len(pearls) < 3:
                pearls.append(GoldenPearl(self.x + random.uniform(-10, 10), self.y + 30))
                spawn_burst(self.x, self.y + 30, (1.0, 0.95, 0.4), count=8, speed_max=1.8)
                self.pearl_timer = 260

    def draw(self, is_night=False):
        x, y = self.x, self.y
        b = 0.72 if is_night else 1.0

        # Golden light beam shining upward when open
        if self.lid_angle > 0.15:
            beam_alpha = self.lid_angle * (0.20 if is_night else 0.13)
            glBegin(GL_POLYGON)
            glColor4f(1.0, 0.9, 0.35, beam_alpha)
            glVertex2f(x - 28, y + 26)
            glVertex2f(x + 28, y + 26)
            glColor4f(1.0, 0.9, 0.35, 0.0)
            glVertex2f(x + 74, y + 170)
            glVertex2f(x - 74, y + 170)
            glEnd()

        # Chest base
        draw_rect(x - 36, y, x + 36, y + 28, (0.45 * b, 0.26 * b, 0.10 * b, 1.0))
        # Gold bands
        draw_rect(x - 36, y + 23, x + 36, y + 28, (0.92 * b, 0.74 * b, 0.22 * b, 1.0))
        draw_rect(x - 20, y, x - 14, y + 28, (0.85 * b, 0.66 * b, 0.18 * b, 1.0))
        draw_rect(x + 14, y, x + 20, y + 28, (0.85 * b, 0.66 * b, 0.18 * b, 1.0))

        # Gold coins glowing inside when open
        if self.lid_angle > 0.1:
            glColor3f(1.0, 0.85, 0.2)
            for cx, cy in [(-18, 28), (-6, 30), (6, 29), (18, 28), (0, 32)]:
                draw_ellipse(x + cx, y + cy, 7.5, 4.5, 14)

        # Lid (rotates up behind box)
        lid_h = 16.0
        glPushMatrix()
        glTranslatef(x - 36, y + 28, 0)
        glRotatef(self.lid_angle * 62.0, 0, 0, 1)
        draw_rect(0, 0, 72, lid_h, (0.40 * b, 0.22 * b, 0.08 * b, 1.0))
        draw_rect(0, 0, 72, 4, (0.92 * b, 0.74 * b, 0.22 * b, 1.0))
        draw_rect(16, 0, 22, lid_h, (0.85 * b, 0.66 * b, 0.18 * b, 1.0))
        draw_rect(50, 0, 56, lid_h, (0.85 * b, 0.66 * b, 0.18 * b, 1.0))
        glPopMatrix()

        # Lock plate
        draw_rect(x - 6, y + 16, x + 6, y + 25, (0.96, 0.80, 0.22, 1.0))
        draw_rect(x - 2, y + 18, x + 2, y + 22, (0.2, 0.12, 0.05, 1.0))


class Crab:
    def __init__(self, x=240, y=56):
        self.x = x
        self.y = y
        self.dir = 1
        self.leg_phase = 0.0
        self.hop_y = 0.0
        self.hop_vy = 0.0

    def update(self):
        self.x += self.dir * 0.58 * max(0.5, speed)
        if self.x < 70:
            self.x = 70
            self.dir = 1
        elif self.x > WIDTH - 70:
            self.x = WIDTH - 70
            self.dir = -1
        self.leg_phase += 0.16 * max(0.5, speed)

        if self.hop_y > 0 or self.hop_vy > 0:
            self.hop_y += self.hop_vy
            self.hop_vy -= 0.45
            if self.hop_y <= 0:
                self.hop_y = 0
                self.hop_vy = 0

    def poke(self):
        self.dir *= -1
        self.hop_vy = 5.5
        spawn_burst(self.x, self.y + 12, (0.95, 0.98, 1.0), count=8, speed_max=2.0)
        score_system.add_bonus_score(5, "CRAB!", self.x, self.y + 24)

    def is_point_inside(self, px, py):
        return math.hypot(px - self.x, py - (self.y + self.hop_y)) <= 28

    def draw(self, is_night=False):
        b = 0.72 if is_night else 1.0
        x, y = self.x, self.y + self.hop_y
        glPushMatrix()
        glTranslatef(x, y, 0)

        # Legs (scurrying)
        glColor3f(0.82 * b, 0.25 * b, 0.16 * b)
        glLineWidth(2.4)
        for side in (-1, 1):
            for i in range(3):
                step = math.sin(self.leg_phase + i * 1.4 + side) * 4.0
                glBegin(GL_LINE_STRIP)
                glVertex2f(side * (10 + i * 4), 2)
                glVertex2f(side * (20 + i * 4), 4 + step * 0.5)
                glVertex2f(side * (24 + i * 5), -8 + step)
                glEnd()
        glLineWidth(1.0)

        # Claws
        snap = abs(math.sin(self.leg_phase * 0.7)) * 4.0
        for side in (-1, 1):
            glColor3f(0.92 * b, 0.28 * b, 0.16 * b)
            glLineWidth(3.0)
            glBegin(GL_LINES)
            glVertex2f(side * 12, 8)
            glVertex2f(side * 22, 18)
            glEnd()
            glLineWidth(1.0)
            draw_ellipse(side * 23, 21, 7.5, 5.5, 14)
            glColor3f(0.65 * b, 0.15 * b, 0.08 * b)
            glBegin(GL_TRIANGLES)
            glVertex2f(side * 22, 21)
            glVertex2f(side * 28, 25 + snap * 0.5)
            glVertex2f(side * 28, 17 - snap * 0.5)
            glEnd()

        # Shell body
        glColor3f(0.92 * b, 0.30 * b, 0.18 * b)
        draw_ellipse(0, 6, 17, 11, 22)
        glColor3f(1.0 * b, 0.50 * b, 0.34 * b)
        draw_ellipse(-2, 9, 9, 4.5, 16)

        # Eye stalks
        glColor3f(0.90 * b, 0.28 * b, 0.16 * b)
        glLineWidth(2.0)
        glBegin(GL_LINES)
        glVertex2f(-6, 14)
        glVertex2f(-8, 22)
        glVertex2f(6, 14)
        glVertex2f(8, 22)
        glEnd()
        glLineWidth(1.0)
        for ex in (-8, 8):
            glColor3f(1.0, 1.0, 1.0)
            draw_ellipse(ex, 23, 3.0, 3.0, 10)
            glColor3f(0.05, 0.05, 0.05)
            draw_ellipse(ex + self.dir * 0.8, 23, 1.4, 1.4, 8)

        glPopMatrix()


# ---------------- TIME OF DAY SYSTEM ----------------
class TimeOfDay:
    def __init__(self):
        self.time = 1.15  # Start in bright Day
        self.cycle_speed = 0.0014
        self.last_period = 1

    def update(self):
        self.time += self.cycle_speed
        if self.time >= 4.0:
            self.time = 0.0
        period = int(self.time)
        if period != self.last_period:
            self.last_period = period
            periods = ["Dawn", "Day", "Dusk", "Night"]
            print(f"[TIME] Changed to: {periods[period]}")

    def get_period_name(self):
        return ["Dawn", "Day", "Dusk", "Night"][int(self.time) % 4]

    def get_water_colors(self):
        t = self.time
        # Returns (top_color, bottom_color, sky_color)
        if t < 1.0:  # Dawn
            m = t
            top = (0.28 + m * 0.06, 0.50 + m * 0.16, 0.72 + m * 0.16)
            bot = (0.10 + m * 0.04, 0.24 + m * 0.10, 0.42 + m * 0.14)
            sky = (0.95 - m * 0.30, 0.58 + m * 0.26, 0.48 + m * 0.48)
        elif t < 2.0:  # Day
            m = t - 1.0
            top = (0.34 - m * 0.08, 0.66 - m * 0.16, 0.88 - m * 0.18)
            bot = (0.14 - m * 0.04, 0.34 - m * 0.09, 0.56 - m * 0.12)
            sky = (0.65 + m * 0.25, 0.84 - m * 0.32, 0.96 - m * 0.52)
        elif t < 3.0:  # Dusk
            m = t - 2.0
            top = (0.26 - m * 0.19, 0.50 - m * 0.38, 0.70 - m * 0.46)
            bot = (0.10 - m * 0.07, 0.25 - m * 0.19, 0.44 - m * 0.30)
            sky = (0.90 - m * 0.82, 0.52 - m * 0.45, 0.44 - m * 0.26)
        else:  # Night
            top = (0.06, 0.11, 0.24)
            bot = (0.02, 0.05, 0.13)
            sky = (0.05, 0.06, 0.16)
        return top, bot, sky

    def get_light_intensity(self):
        if self.time < 1.0:
            return 0.45 + self.time * 0.55
        elif self.time < 2.0:
            return 1.0
        elif self.time < 3.0:
            return max(0.1, 1.0 - (self.time - 2.0) * 0.8)
        return 0.18

    def is_night(self):
        return int(self.time) == 3


# ---------------- ENVIRONMENT OBJECTS ----------------
class GlowingCreature:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.phase = random.uniform(0, 2 * math.pi)
        self.size = random.uniform(2.5, 5.2)
        self.color = random.choice([
            (0.20, 0.95, 0.55),
            (0.25, 0.85, 1.00),
            (0.85, 0.45, 1.00),
        ])

    def update(self):
        self.phase += 0.045
        self.x += math.sin(self.phase * 0.5) * 0.12 + get_current_strength() * 0.15
        if self.x > WIDTH:
            self.x = 0
        elif self.x < 0:
            self.x = WIDTH

    def draw(self, is_night):
        if not is_night:
            return
        glow = 0.45 + 0.35 * math.sin(self.phase)
        c = self.color
        glColor4f(c[0], c[1], c[2], glow * 0.35)
        draw_ellipse(self.x, self.y, self.size * 2.4, self.size * 2.4, 14)
        glColor4f(c[0], c[1], c[2], glow)
        draw_ellipse(self.x, self.y, self.size, self.size, 12)


class SunRay:
    def __init__(self, x):
        self.x = x
        self.width = random.uniform(55, 110)
        self.angle = random.uniform(-0.22, 0.22)
        self.alpha = random.uniform(0.045, 0.095)
        self.phase = random.uniform(0, 2 * math.pi)

    def draw(self, intensity, is_night=False):
        shift = math.sin(sim_time * 0.6 + self.phase) * 28.0 + get_current_strength() * 35.0
        a = self.alpha * intensity * (0.6 if is_night else 1.0)
        col = (0.75, 0.85, 1.0) if is_night else (1.0, 0.96, 0.82)
        glBegin(GL_POLYGON)
        glColor4f(col[0], col[1], col[2], a)
        glVertex2f(self.x + shift, WATER_TOP)
        glVertex2f(self.x + self.width + shift, WATER_TOP)
        glColor4f(col[0], col[1], col[2], 0.0)
        glVertex2f(self.x + self.width + self.angle * 260 + shift, 50)
        glVertex2f(self.x + self.angle * 260 + shift, 50)
        glEnd()


class Star:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(WATER_TOP + 10, HEIGHT - 6)
        self.phase = random.uniform(0, 2 * math.pi)
        self.size = random.uniform(1.4, 2.8)

    def draw(self):
        tw = 0.35 + 0.55 * (0.5 + 0.5 * math.sin(sim_time * 2.5 + self.phase))
        glColor4f(1.0, 1.0, 0.92, tw)
        glPointSize(self.size)
        glBegin(GL_POINTS)
        glVertex2f(self.x, self.y)
        glEnd()


class Moon:
    def __init__(self):
        self.x = WIDTH - 115
        self.y = HEIGHT - 28

    def draw(self):
        glColor4f(0.95, 0.95, 0.82, 0.20)
        draw_ellipse(self.x, self.y, 34, 34, 28)
        glColor3f(0.95, 0.95, 0.82)
        draw_ellipse(self.x, self.y, 19, 19, 28)
        glColor3f(0.76, 0.76, 0.66)
        draw_ellipse(self.x - 5, self.y + 3, 6, 6, 16)


class BigStone:
    def __init__(self, x, y, size, stone_type):
        self.x = x
        self.y = y
        self.size = size
        colors = [
            ((0.76, 0.32, 0.30), (0.90, 0.45, 0.40), (0.55, 0.20, 0.18)),
            ((0.30, 0.55, 0.72), (0.44, 0.70, 0.88), (0.20, 0.38, 0.52)),
            ((0.68, 0.66, 0.24), (0.84, 0.82, 0.38), (0.48, 0.46, 0.14)),
            ((0.58, 0.34, 0.68), (0.74, 0.48, 0.84), (0.40, 0.22, 0.48)),
            ((0.24, 0.64, 0.42), (0.36, 0.80, 0.56), (0.16, 0.46, 0.28)),
            ((0.76, 0.48, 0.22), (0.92, 0.64, 0.34), (0.55, 0.32, 0.12)),
            ((0.48, 0.50, 0.54), (0.66, 0.68, 0.72), (0.30, 0.32, 0.35)),
        ]
        self.main, self.light, self.dark = colors[stone_type % len(colors)]

    def draw(self, is_night=False):
        b = 0.60 if is_night else 1.0
        glColor3f(self.main[0] * b, self.main[1] * b, self.main[2] * b)
        glBegin(GL_POLYGON)
        for i in range(40):
            angle = 2.0 * math.pi * i / 40
            rv = 1.0 + math.sin(angle * 4) * 0.13 + math.cos(angle * 7) * 0.07
            glVertex2f(self.x + self.size * rv * math.cos(angle), self.y + self.size * 0.62 * rv * math.sin(angle))
        glEnd()

        glColor3f(self.dark[0] * b, self.dark[1] * b, self.dark[2] * b)
        draw_ellipse(self.x + 6, self.y - 4, self.size * 0.55, self.size * 0.34, 20)
        glColor3f(self.light[0] * b, self.light[1] * b, self.light[2] * b)
        draw_ellipse(self.x - 10, self.y + 10, self.size * 0.32, self.size * 0.20, 16)


class ColorfulPebble:
    def __init__(self, x, y, size):
        self.x = x
        self.y = y
        self.size = size
        self.color = (random.uniform(0.4, 0.88), random.uniform(0.32, 0.78), random.uniform(0.24, 0.68))

    def draw(self, is_night=False):
        b = 0.58 if is_night else 1.0
        glColor3f(self.color[0] * b, self.color[1] * b, self.color[2] * b)
        draw_ellipse(self.x, self.y, self.size, self.size * 0.66, 14)


class GrassBlade:
    def __init__(self, x, base_y, height, curve):
        self.x = x
        self.base_y = base_y
        self.height = height
        self.curve = curve
        self.phase = random.uniform(0, 2 * math.pi)

    def draw(self, is_night=False):
        b = 0.62 if is_night else 1.0
        sway = math.sin(sim_time * 1.9 + self.phase) * 9.0 + get_current_strength() * 14.0
        glBegin(GL_TRIANGLE_STRIP)
        for t in range(13):
            tn = t / 12.0
            y = self.base_y + self.height * tn
            xo = self.curve * math.sin(tn * math.pi) * (1 - tn) + sway * (tn ** 1.6)
            w = 3.2 * (1 - tn)
            glColor3f((0.18 + tn * 0.16) * b, (0.55 + tn * 0.25) * b, (0.12 + tn * 0.08) * b)
            glVertex2f(self.x - w + xo, y)
            glVertex2f(self.x + w + xo, y)
        glEnd()


class GrassGroup:
    def __init__(self):
        self.blades = []
        for patch in range(22):
            bx = patch * 48 + random.randint(-12, 12)
            for _ in range(4):
                self.blades.append(GrassBlade(bx + random.randint(-12, 12), 12, random.randint(36, 72), random.uniform(-8, 8)))

    def draw(self, is_night=False):
        for blade in self.blades:
            blade.draw(is_night)


class Seaweed:
    def __init__(self, x, base_y, height=None, tint=1.0):
        self.x = x
        self.base_y = base_y
        self.height = random.randint(105, 195) if height is None else height
        self.phase = random.uniform(0, 2 * math.pi)
        self.tint = tint

    def draw(self, is_night=False):
        b = (0.55 if is_night else 1.0) * self.tint
        cur_lean = get_current_strength() * 28.0
        glColor3f(0.10 * b, 0.52 * b, 0.22 * b)
        glLineWidth(4.5)
        glBegin(GL_LINE_STRIP)
        pts = []
        for i in range(20):
            t = i / 19.0
            y = self.base_y + self.height * t
            xo = math.sin(t * math.pi * 2.2 + sim_time * 1.6 + self.phase) * t * 18.0 + cur_lean * (t ** 1.4)
            pts.append((self.x + xo, y))
            glVertex2f(self.x + xo, y)
        glEnd()
        glLineWidth(1.0)

        glColor3f(0.16 * b, 0.66 * b, 0.26 * b)
        for i in range(3, 18, 3):
            px, py = pts[i]
            side = 1 if (i % 2 == 0) else -1
            glBegin(GL_TRIANGLES)
            glVertex2f(px, py)
            glVertex2f(px + side * 14, py + 14)
            glVertex2f(px - side * 8, py + 10)
            glEnd()


class Bubble:
    def __init__(self, x=None, y=None, small=False):
        self.x = random.randint(40, WIDTH - 40) if x is None else x
        self.y = random.randint(0, WATER_TOP - 40) if y is None else y
        self.r = random.uniform(2.5, 5.2) if small else random.uniform(3.2, 8.8)
        self.speed = random.uniform(0.8, 2.1)
        self.phase = random.uniform(0, 2 * math.pi)
        self.temporary = small

    def move(self):
        self.y += self.speed * max(0.5, speed * 0.85)
        self.x += math.sin(sim_time * 2.2 + self.phase) * 0.4 + get_current_strength() * 0.65
        if self.x > WIDTH:
            self.x -= WIDTH
        elif self.x < 0:
            self.x += WIDTH
        if self.y > WATER_TOP:
            if self.temporary:
                return False
            self.y = 8
            self.x = random.randint(40, WIDTH - 40)
        return True

    def draw(self):
        glColor4f(0.82, 0.94, 1.0, 0.42)
        draw_ellipse(self.x, self.y, self.r, self.r, 18)
        glColor4f(1.0, 1.0, 1.0, 0.68)
        draw_ellipse_outline(self.x, self.y, self.r, self.r, 18)
        glColor4f(1.0, 1.0, 1.0, 0.88)
        draw_ellipse(self.x + self.r * 0.3, self.y + self.r * 0.3, self.r * 0.28, self.r * 0.28, 10)


class RainDrop:
    def __init__(self):
        self.reset(random_y=True)

    def reset(self, random_y=False):
        self.x = random.randint(0, WIDTH + 80)
        self.y = random.randint(WATER_TOP, HEIGHT + 120) if random_y else HEIGHT + random.randint(0, 80)
        self.len = random.uniform(12, 22)
        self.speed = random.uniform(8.0, 13.0)

    def update(self):
        self.x -= 2.0
        self.y -= self.speed
        sy = water_surface_y(self.x)
        if self.y <= sy:
            if random.random() < 0.35:
                ripples.append(Ripple(max(10, min(WIDTH - 10, self.x)), sy, (0.85, 0.95, 1.0), 22, 1.6))
            self.reset()

    def draw(self):
        glColor4f(0.75, 0.88, 1.0, 0.65)
        glBegin(GL_LINES)
        glVertex2f(self.x, self.y)
        glVertex2f(self.x + 3.0, self.y + self.len)
        glEnd()


# ---------------- SAND & CAUSTICS & WATER SURFACE ----------------
def draw_sand(is_night=False):
    b = 0.56 if is_night else 1.0
    glBegin(GL_POLYGON)
    glColor3f(0.84 * b, 0.76 * b, 0.56 * b)
    for i in range(41):
        x = WIDTH * (i / 40.0)
        y = 68 + math.sin(x * 0.012) * 8.0 + math.cos(x * 0.029) * 4.0
        glVertex2f(x, y)
    glColor3f(0.70 * b, 0.60 * b, 0.42 * b)
    glVertex2f(WIDTH, 0)
    glVertex2f(0, 0)
    glEnd()

    # Pre-generated sand grains (no flickering!)
    glColor3f(0.58 * b, 0.50 * b, 0.35 * b)
    glPointSize(1.8)
    glBegin(GL_POINTS)
    for gx, gy in sand_grains:
        glVertex2f(gx, gy)
    glEnd()


def draw_caustics(intensity):
    if intensity < 0.25:
        return
    a = 0.09 * intensity
    glColor4f(0.9, 1.0, 1.0, a)
    for i in range(9):
        cx = ((i * 135 + sim_time * 28.0) % (WIDTH + 160)) - 80
        glBegin(GL_POLYGON)
        glVertex2f(cx, 66)
        glVertex2f(cx + 55, 66)
        glVertex2f(cx + 42, 42)
        glVertex2f(cx - 12, 42)
        glEnd()


def draw_water_surface(top_color, is_night=False):
    # Subtle animated top shimmer band
    glBegin(GL_QUAD_STRIP)
    for i in range(61):
        x = WIDTH * (i / 60.0)
        sy = water_surface_y(x)
        glColor4f(min(1.0, top_color[0] + 0.30), min(1.0, top_color[1] + 0.30), min(1.0, top_color[2] + 0.32), 0.70)
        glVertex2f(x, sy + 2)
        glColor4f(top_color[0], top_color[1], top_color[2], 0.0)
        glVertex2f(x, sy - 20)
    glEnd()

    # Crisp foam crest line
    glColor4f(0.95, 0.99, 1.0, 0.65 if not is_night else 0.38)
    glLineWidth(2.4)
    glBegin(GL_LINE_STRIP)
    for i in range(61):
        x = WIDTH * (i / 60.0)
        glVertex2f(x, water_surface_y(x) + 1)
    glEnd()
    glLineWidth(1.0)


def draw_background_gradient(top_color, bot_color, sky_color, is_night=False):
    # Sky above water
    draw_rect(0, WATER_TOP - 8, WIDTH, HEIGHT, (sky_color[0], sky_color[1], sky_color[2], 1.0))

    # Sun or Moon
    if is_night:
        moon.draw()
        for star in stars:
            star.draw()
    else:
        sun_t = time_of_day.time / 3.0
        sun_x = 120 + sun_t * (WIDTH - 240)
        sun_y = WATER_TOP + 22 + math.sin(sun_t * math.pi) * 20
        glColor4f(1.0, 0.95, 0.65, 0.30)
        draw_ellipse(sun_x, sun_y, 32, 32, 24)
        glColor3f(1.0, 0.96, 0.72)
        draw_ellipse(sun_x, sun_y, 17, 17, 24)

    # Underwater vertical gradient following animated wave surface
    glBegin(GL_QUAD_STRIP)
    for i in range(61):
        x = WIDTH * (i / 60.0)
        glColor3f(*top_color)
        glVertex2f(x, water_surface_y(x))
        glColor3f(*bot_color)
        glVertex2f(x, 0)
    glEnd()


def draw_tank_frame():
    glColor4f(0.18, 0.24, 0.30, 0.95)
    glLineWidth(6.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(2, 2)
    glVertex2f(WIDTH - 2, 2)
    glVertex2f(WIDTH - 2, HEIGHT - 2)
    glVertex2f(2, HEIGHT - 2)
    glEnd()
    glLineWidth(1.0)


# ---------------- HUD ----------------
def draw_hud():
    if not show_hud:
        draw_text(12, HEIGHT - 20, "Press 'h' to show HUD", GLUT_BITMAP_HELVETICA_12, (1.0, 1.0, 1.0, 0.65))
        return

    # Top translucent bar
    draw_rect(0, HEIGHT - 36, WIDTH, HEIGHT, (0.04, 0.08, 0.14, 0.62))
    top_text = (
        f"SCORE: {score_system.total_score}  "
        f"(Food:{score_system.food_score}  Fish:{score_system.fish_score}  Pearl:{score_system.pearl_score}  Best:{score_system.high_score})   |   "
        f"Big:{len(fish_list)}  Small:{len(small_fish_list)}  Jelly:{len(jellyfish_list)}   |   "
        f"Spd:{speed:.1f}   |   {time_of_day.get_period_name()}   |   "
        f"Cur:{current_labels[current_idx]}   |   "
        f"{'Rain' if weather_mode == 'rain' else 'Clear'}   |   "
        f"{'Bounce' if bounce_mode else 'Wrap'}"
        f"{'   |   SHARK!' if shark_enabled else ''}"
    )
    draw_text(14, HEIGHT - 23, top_text, GLUT_BITMAP_HELVETICA_12, (0.95, 0.98, 1.0, 0.96))

    # Bottom compact keybind strip
    draw_rect(0, 0, WIDTH, 24, (0.04, 0.08, 0.14, 0.62))
    controls = (
        "L-Click: Drag/Feed/Chest/Crab  |  R-Click: Food Shower  |  "
        "A/X: Big Fish +/-  S/C: Small +/-  J: +Jelly  K: Shark  W: Current  M: Rain  "
        "B: Wall  T/R: Time  I/D: Speed  P: Pause  H: HUD  Z: Reset"
    )
    draw_text(14, 8, controls, GLUT_BITMAP_HELVETICA_12, (0.86, 0.93, 1.0, 0.92))

    if paused:
        draw_rect(WIDTH / 2 - 78, HEIGHT / 2 - 22, WIDTH / 2 + 78, HEIGHT / 2 + 22, (0.05, 0.08, 0.15, 0.80))
        draw_text(WIDTH / 2 - 38, HEIGHT / 2 - 6, "PAUSED", GLUT_BITMAP_HELVETICA_18, (1.0, 0.92, 0.4, 1.0))


# ---------------- SPAWN HELPERS ----------------
def create_fish_without_overlap(color_index=None):
    for _ in range(100):
        x = random.randint(90, WIDTH - 90)
        y = random.randint(120, WATER_TOP - 70)
        if all(math.hypot(x - f.x, y - f.y) >= 115 for f in fish_list):
            return Fish(x, y, color_index)
    return Fish(color_index=color_index)


def create_small_fish_without_overlap():
    for _ in range(80):
        x = random.randint(50, WIDTH - 50)
        y = random.randint(100, WATER_TOP - 50)
        if all(math.hypot(x - f.x, y - f.y) >= 70 for f in fish_list):
            return SmallFish(x, y)
    return SmallFish()


def add_new_fish():
    nf = create_fish_without_overlap(len(fish_list))
    fish_list.append(nf)
    print(f"[ADD] Big fish #{len(fish_list)} ({COLOR_NAMES[nf.color_index]})")


def add_new_small_fish():
    sf = create_small_fish_without_overlap()
    small_fish_list.append(sf)
    print(f"[ADD] Small fish total: {len(small_fish_list)}")


def add_new_jellyfish():
    if len(jellyfish_list) < 8:
        jellyfish_list.append(Jellyfish())
        print(f"[ADD] Jellyfish total: {len(jellyfish_list)}")


def remove_last_fish():
    if len(fish_list) > 1:
        fish_list.pop()
        print(f"[DEL] Big fish removed. Remaining: {len(fish_list)}")
    else:
        print("[WARN] At least 1 big fish must remain.")


def remove_last_small_fish():
    if small_fish_list:
        small_fish_list.pop()
        print(f"[DEL] Small fish removed. Remaining: {len(small_fish_list)}")


def spawn_food(x=None, y=None):
    fx = random.randint(60, WIDTH - 60) if x is None else x
    fy = random.randint(int(WATER_TOP * 0.65), WATER_TOP - 14) if y is None else min(y, WATER_TOP - 8)
    foods.append(Food(fx, fy))


def spawn_food_shower(cx, cy):
    for _ in range(5):
        ox = random.uniform(-32, 32)
        oy = random.uniform(-16, 16)
        spawn_food(max(20, min(WIDTH - 20, cx + ox)), max(80, min(WATER_TOP - 10, cy + oy)))
    ripples.append(Ripple(cx, min(cy, WATER_TOP - 8), (1.0, 0.88, 0.45), 48, 2.2))


# ---------------- INIT & RESET ----------------
def init_environment():
    global grass_group, moon, treasure_chest, crab, shark, time_of_day, score_system

    score_system = ScoreSystem()
    time_of_day = TimeOfDay()
    big_stones.clear()
    colorful_pebbles.clear()
    seaweeds.clear()
    back_seaweeds.clear()
    sand_grains.clear()
    glowing_creatures.clear()
    sun_rays.clear()
    stars.clear()
    rain_drops.clear()

    stone_positions = [
        (75, 42, 54, 0), (205, 34, 62, 1), (360, 44, 56, 2),
        (520, 36, 68, 3), (675, 42, 52, 4), (860, 38, 62, 5),
        (145, 22, 42, 6), (445, 25, 46, 0), (930, 26, 48, 2),
    ]
    for x, y, sz, st in stone_positions:
        big_stones.append(BigStone(x, y, sz, st))

    for _ in range(95):
        colorful_pebbles.append(ColorfulPebble(random.randint(10, WIDTH - 10), random.randint(8, 56), random.uniform(5, 11)))

    for _ in range(650):
        sand_grains.append((random.randint(0, WIDTH), random.randint(0, 66)))

    for x in [35, 115, 225, 340, 455, 560, 650, 815, 900, 965]:
        seaweeds.append(Seaweed(x, 12))

    for x in [70, 175, 295, 410, 505, 610, 745, 860, 935]:
        back_seaweeds.append(Seaweed(x, 18, height=random.randint(145, 230), tint=0.68))

    grass_group = GrassGroup()
    treasure_chest = TreasureChest(WIDTH * 0.75, 44)
    crab = Crab(250, 50)
    shark = Shark()

    for _ in range(28):
        glowing_creatures.append(GlowingCreature(random.randint(0, WIDTH), random.randint(90, WATER_TOP - 40)))

    for x in range(40, WIDTH, 115):
        sun_rays.append(SunRay(x))

    for _ in range(55):
        stars.append(Star())

    for _ in range(75):
        rain_drops.append(RainDrop())

    moon = Moon()
    reset_entities()


def reset_entities():
    global speed, food_spawn_timer, shark_enabled, current_idx, weather_mode
    fish_list.clear()
    small_fish_list.clear()
    jellyfish_list.clear()
    bubbles.clear()
    foods.clear()
    pearls.clear()
    particles.clear()
    ripples.clear()
    floating_texts.clear()

    speed = 1.0
    food_spawn_timer = 0
    shark_enabled = False
    current_idx = 0
    weather_mode = "clear"
    score_system.reset()

    for i in range(6):
        fish_list.append(create_fish_without_overlap(i))
    for _ in range(6):
        small_fish_list.append(create_small_fish_without_overlap())
    for _ in range(2):
        jellyfish_list.append(Jellyfish())
    for _ in range(36):
        bubbles.append(Bubble())


# ---------------- SIMULATION UPDATE (FIXED TIMESTEP IN TIMER) ----------------
def update_simulation():
    global sim_time, food_spawn_timer
    if paused:
        return

    sim_time += 0.03
    time_of_day.update()

    # Auto spawn food & small fish
    food_spawn_timer += 1
    if food_spawn_timer > 180 and len(foods) < 8:
        spawn_food()
        food_spawn_timer = 0

    if random.randint(1, 340) == 1 and len(small_fish_list) < 14:
        small_fish_list.append(create_small_fish_without_overlap())

    # Update glows
    for f in fish_list:
        f.update_selection_glow()
    for sf in small_fish_list:
        sf.update_selection_glow()
    for jf in jellyfish_list:
        jf.update_selection_glow()

    # Update world props
    treasure_chest.update()
    crab.update()
    for gc in glowing_creatures:
        gc.update()

    if weather_mode == "rain":
        for drop in rain_drops:
            drop.update()

    # Update foods & pearls safely
    foods[:] = [fd for fd in foods if fd.update()]
    pearls[:] = [p for p in pearls if p.update()]
    bubbles[:] = [b for b in bubbles if b.move()]
    particles[:] = [pt for pt in particles if pt.update()]
    ripples[:] = [rp for rp in ripples if rp.update()]
    floating_texts[:] = [ft for ft in floating_texts if ft.update()]

    # Move small fish & jellyfish
    for sf in small_fish_list:
        sf.move()
    for jf in jellyfish_list:
        jf.move()

    # Move shark if enabled
    if shark_enabled and shark:
        shark.move()

    # Move big fish & handle eating
    for f in fish_list:
        result = f.move()
        if not result:
            continue
        kind, obj = result
        if kind == "food" and obj in foods:
            f.eat(energy_gain=24.0, growth=0.032)
            spawn_burst(obj.x, obj.y, (1.0, 0.80, 0.35), count=7, speed_max=1.8)
            foods.remove(obj)
            score_system.add_food_score(10, f.x, f.y)
        elif kind == "small_fish" and obj in small_fish_list:
            f.eat(energy_gain=35.0, growth=0.05)
            spawn_burst(obj.x, obj.y, obj.color, count=10, speed_max=2.2)
            small_fish_list.remove(obj)
            score_system.add_small_fish_score(30, f.x, f.y)
        elif kind == "pearl" and obj in pearls:
            f.eat(energy_gain=45.0, growth=0.06)
            spawn_burst(obj.x, obj.y, (1.0, 0.95, 0.35), count=14, speed_max=2.8)
            pearls.remove(obj)
            score_system.add_pearl_score(50, f.x, f.y)


# ---------------- DISPLAY ----------------
def display():
    glClear(GL_COLOR_BUFFER_BIT)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    is_night = time_of_day.is_night()
    intensity = time_of_day.get_light_intensity()
    top_col, bot_col, sky_col = time_of_day.get_water_colors()

    draw_background_gradient(top_col, bot_col, sky_col, is_night)

    # Light rays underwater
    for ray in sun_rays:
        ray.draw(intensity, is_night)

    # Parallax background kelp
    for sw in back_seaweeds:
        sw.draw(is_night)

    draw_caustics(intensity)
    draw_sand(is_night)

    for stone in big_stones:
        stone.draw(is_night)
    for pebble in colorful_pebbles:
        pebble.draw(is_night)

    treasure_chest.draw(is_night)

    for sw in seaweeds:
        sw.draw(is_night)
    grass_group.draw(is_night)

    for gc in glowing_creatures:
        gc.draw(is_night)

    for b in bubbles:
        b.draw()

    for sf in small_fish_list:
        sf.draw(is_night)

    for jf in jellyfish_list:
        jf.draw(is_night)

    crab.draw(is_night)

    for fd in foods:
        fd.draw()
    for p in pearls:
        p.draw(is_night)

    for f in fish_list:
        f.draw(is_night)

    if shark_enabled and shark:
        shark.draw(is_night)

    for pt in particles:
        pt.draw()
    for rp in ripples:
        rp.draw()

    draw_water_surface(top_col, is_night)

    if weather_mode == "rain":
        for drop in rain_drops:
            drop.draw()

    for ft in floating_texts:
        ft.draw()

    draw_tank_frame()
    draw_hud()

    glutSwapBuffers()


# ---------------- INPUT CALLBACKS ----------------
def get_entity_at(wx, wy):
    for f in reversed(fish_list):
        if f.is_point_inside(wx, wy):
            return ("big", f)
    for jf in reversed(jellyfish_list):
        if jf.is_point_inside(wx, wy):
            return ("jelly", jf)
    for sf in reversed(small_fish_list):
        if sf.is_point_inside(wx, wy):
            return ("small", sf)
    return None


def mouse(button, state, x, y):
    global selected_fish, selected_small_fish, selected_jellyfish
    global mouse_dragging, last_mouse_x, last_mouse_y

    wx, wy = screen_to_world(x, y)

    if button == GLUT_LEFT_BUTTON:
        if state == GLUT_DOWN:
            hit = get_entity_at(wx, wy)
            if hit:
                kind, obj = hit
                mouse_dragging = True
                last_mouse_x, last_mouse_y = wx, wy
                selected_fish = selected_small_fish = selected_jellyfish = None
                if kind == "big":
                    selected_fish = obj
                elif kind == "small":
                    selected_small_fish = obj
                else:
                    selected_jellyfish = obj
                obj.set_selected(True)
            elif crab.is_point_inside(wx, wy):
                crab.poke()
                ripples.append(Ripple(wx, wy, (1.0, 0.72, 0.5), 34, 2.0))
            elif treasure_chest.is_point_inside(wx, wy):
                treasure_chest.toggle()
            else:
                spawn_food(wx, min(wy, WATER_TOP - 8))
                ripples.append(Ripple(wx, min(wy, WATER_TOP - 8), (0.85, 0.96, 1.0), 40, 2.0))
                print(f"[FEED] Pellet dropped at ({int(wx)}, {int(wy)})")
        elif state == GLUT_UP:
            for obj in (selected_fish, selected_small_fish, selected_jellyfish):
                if obj:
                    obj.set_selected(False)
            selected_fish = selected_small_fish = selected_jellyfish = None
            mouse_dragging = False

    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        spawn_food_shower(wx, wy)
        print(f"[FEED] Food shower dropped at ({int(wx)}, {int(wy)})")


def motion(x, y):
    global last_mouse_x, last_mouse_y
    if not mouse_dragging:
        return

    wx, wy = screen_to_world(x, y)
    dx = wx - last_mouse_x
    dy = wy - last_mouse_y

    target = selected_fish or selected_small_fish or selected_jellyfish
    if target:
        target.x = max(35, min(WIDTH - 35, target.x + dx))
        target.y = max(85, min(WATER_TOP - 28, target.y + dy))
        if hasattr(target, "dir") and abs(dx) > 0.2:
            target.dir = 1 if dx > 0 else -1

    last_mouse_x, last_mouse_y = wx, wy
    glutPostRedisplay()


def mouse_wheel(wheel, direction, x, y):
    global speed
    if direction > 0:
        speed = min(3.5, speed + 0.2)
    else:
        speed = max(0.3, speed - 0.2)
    print(f"[SPEED] {speed:.1f}")


def keyboard(key, x, y):
    global speed, shark_enabled, paused, show_hud, bounce_mode, current_idx, weather_mode

    k = key.lower()
    if k == b'i':
        speed = min(3.5, speed + 0.3)
        print(f"[SPEED] Increased to {speed:.1f}")
    elif k == b'd':
        speed = max(0.3, speed - 0.3)
        print(f"[SPEED] Decreased to {speed:.1f}")
    elif k == b't':
        time_of_day.time = (time_of_day.time + 1.0) % 4.0
        time_of_day.last_period = int(time_of_day.time)
        print(f"[TIME] Skipped to {time_of_day.get_period_name()}")
    elif k == b'r':
        time_of_day.time = 1.15
        time_of_day.last_period = 1
        print("[TIME] Reset to Day")
    elif k == b'f':
        spawn_food()
    elif k == b'a':
        add_new_fish()
    elif k == b's':
        add_new_small_fish()
    elif k == b'j':
        add_new_jellyfish()
    elif k == b'x':
        remove_last_fish()
    elif k == b'c':
        remove_last_small_fish()
    elif k == b'k':
        shark_enabled = not shark_enabled
        print(f"[SHARK] {'ENABLED' if shark_enabled else 'DISABLED'}")
    elif k == b'w':
        current_idx = (current_idx + 1) % len(current_labels)
        print(f"[CURRENT] {current_labels[current_idx]}")
    elif k == b'm':
        weather_mode = "rain" if weather_mode == "clear" else "clear"
        print(f"[WEATHER] {weather_mode.upper()}")
    elif k == b'b':
        bounce_mode = not bounce_mode
        print(f"[WALL MODE] {'Bounce' if bounce_mode else 'Wrap'}")
    elif k == b'p' or k == b' ':
        paused = not paused
        print(f"[STATE] {'PAUSED' if paused else 'RUNNING'}")
    elif k == b'h':
        show_hud = not show_hud
    elif k == b'z':
        reset_entities()
        print("[RESET] Aquarium reset!")
    elif k == b'\x1b':
        sys.exit(0)

    glutPostRedisplay()


def reshape(w, h):
    global win_w, win_h
    win_w = max(1, w)
    win_h = max(1, h)
    glViewport(0, 0, win_w, win_h)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIDTH, 0, HEIGHT)
    glMatrixMode(GL_MODELVIEW)


def timer(v):
    update_simulation()
    glutPostRedisplay()
    glutTimerFunc(28, timer, 0)


def init_gl():
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIDTH, 0, HEIGHT)
    glMatrixMode(GL_MODELVIEW)


def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA)
    glutInitWindowSize(WIDTH, HEIGHT)
    glutCreateWindow(b"Animated Aquarium v2.0 - PyOpenGL")

    init_gl()
    init_environment()

    print("=" * 60)
    print("  ANIMATED AQUARIUM v2.0 (PyOpenGL + GLUT)")
    print("=" * 60)
    print("  Left Click        : Drag Fish / Jellyfish, Click Chest/Crab, or Feed")
    print("  Right Click       : Drop 5-pellet Food Shower")
    print("  'a' / 'x'         : Add / Remove Big Fish")
    print("  's' / 'c'         : Add / Remove Small Fish")
    print("  'j'               : Add Bioluminescent Jellyfish")
    print("  'k'               : Toggle Predator Shark")
    print("  'w'               : Cycle Water Current (Calm / Right / Left)")
    print("  'm'               : Toggle Rain Weather")
    print("  'b'               : Toggle Wall Mode (Bounce / Wrap)")
    print("  'f'               : Spawn Food")
    print("  'i' / 'd' / Wheel : Speed Up / Slow Down")
    print("  't' / 'r'         : Skip Time / Reset to Day")
    print("  'p' / Space       : Pause / Resume")
    print("  'h'               : Toggle HUD")
    print("  'z'               : Reset Tank")
    print("  ESC               : Exit")
    print("=" * 60)

    glutDisplayFunc(display)
    glutReshapeFunc(reshape)
    glutKeyboardFunc(keyboard)
    glutMouseFunc(mouse)
    glutMotionFunc(motion)
    try:
        glutMouseWheelFunc(mouse_wheel)
    except Exception:
        pass
    glutTimerFunc(28, timer, 0)
    glutMainLoop()


if __name__ == "__main__":
    main()
