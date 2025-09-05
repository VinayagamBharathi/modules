import pygame
import random
import sys

# ---------- SETTINGS ----------
WIDTH, HEIGHT = 800, 300
FPS = 60
GROUND_Y = HEIGHT - 40
GRAVITY = 0.9
JUMP_VELOCITY = -14
OBSTACLE_INTERVAL_MIN = 900   # milliseconds
OBSTACLE_INTERVAL_MAX = 1800
SPEED_START = 6
SPEED_INCREASE_EVERY_SCORE = 100  # score points
SPEED_INCREASE_AMOUNT = 0.5

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GROUND_COLOR = (83, 83, 83)
DINO_COLOR = (30, 144, 255)
OBSTACLE_COLOR = (34, 139, 34)

# ---------- CLASSES ----------
class Dino:
    def __init__(self, x=60, y=GROUND_Y):
        self.width = 44
        self.height = 44
        self.x = x
        self.y = y - self.height
        self.vel_y = 0
        self.on_ground = True
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.ducking = False

    def jump(self):
        if self.on_ground:
            self.vel_y = JUMP_VELOCITY
            self.on_ground = False

    def duck(self, start: bool):
        # simple duck: shrink height while key pressed
        if start and self.on_ground:
            if not self.ducking:
                self.ducking = True
                self.height = 28
                self.y = GROUND_Y - self.height
        else:
            if self.ducking:
                self.ducking = False
                self.height = 44
                self.y = GROUND_Y - self.height

    def update(self):
        self.vel_y += GRAVITY
        self.y += self.vel_y

        if self.y >= GROUND_Y - self.height:
            self.y = GROUND_Y - self.height
            self.vel_y = 0
            self.on_ground = True

        self.rect.topleft = (self.x, int(self.y))

    def draw(self, surf):
        # Draw a rounded-ish dino using rect + small circle for head
        pygame.draw.rect(surf, DINO_COLOR, self.rect)
        # eye
        eye_x = self.rect.x + int(self.rect.width * 0.65)
        eye_y = self.rect.y + 10
        pygame.draw.circle(surf, WHITE, (eye_x, eye_y), 4)

class Obstacle:
    def __init__(self, x, ground_y=GROUND_Y, speed=6):
        self.width = random.choice([18, 24, 30, 36])
        self.height = random.choice([28, 34, 40])
        self.x = x
        self.y = ground_y - self.height
        self.speed = speed
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

    def update(self, speed):
        self.x -= speed
        self.rect.topleft = (int(self.x), int(self.y))

    def draw(self, surf):
        pygame.draw.rect(surf, OBSTACLE_COLOR, self.rect)
        # small top spike sometimes
        if random.random() < 0.3:
            pygame.draw.polygon(surf, OBSTACLE_COLOR, [
                (self.x + self.width / 2, self.y - 8),
                (self.x + self.width / 2 - 6, self.y),
                (self.x + self.width / 2 + 6, self.y)
            ])

# ---------- GAME ----------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Dino Runner - Pygame")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 28)
    big_font = pygame.font.SysFont(None, 48)

    # Game state
    dino = Dino()
    obstacles = []
    speed = SPEED_START
    score = 0
    last_obstacle_time = pygame.time.get_ticks()
    next_obstacle_delay = random.randint(OBSTACLE_INTERVAL_MIN, OBSTACLE_INTERVAL_MAX)
    running = True
    game_over = False

    # Simple sound placeholders (pygame beep may not exist on all systems)
    try:
        jump_sound = pygame.mixer.Sound(pygame.mixer.Sound(buffer=b'\x00'))
    except Exception:
        jump_sound = None

    while running:
        dt = clock.tick(FPS)
        now = pygame.time.get_ticks()

        # ---------- EVENTS ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if not game_over:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_SPACE, pygame.K_UP):
                        dino.jump()
                        if jump_sound:
                            try:
                                jump_sound.play()
                            except Exception:
                                pass
                    if event.key == pygame.K_DOWN:
                        dino.duck(True)
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_DOWN:
                        dino.duck(False)
            else:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        # restart
                        dino = Dino()
                        obstacles.clear()
                        speed = SPEED_START
                        score = 0
                        last_obstacle_time = now
                        next_obstacle_delay = random.randint(OBSTACLE_INTERVAL_MIN, OBSTACLE_INTERVAL_MAX)
                        game_over = False

        # ---------- UPDATE ----------
        if not game_over:
            dino.update()

            # spawn obstacles
            if now - last_obstacle_time > next_obstacle_delay:
                obstacles.append(Obstacle(WIDTH + 20, speed=speed))
                last_obstacle_time = now
                next_obstacle_delay = random.randint(OBSTACLE_INTERVAL_MIN, OBSTACLE_INTERVAL_MAX)

            # update obstacles and remove off-screen
            for obs in obstacles[:]:
                obs.update(speed)
                if obs.x + obs.width < -10:
                    obstacles.remove(obs)
                    score += 10  # reward when an obstacle passes off-screen

            # increase speed based on score
            speed = SPEED_START + (score // SPEED_INCREASE_EVERY_SCORE) * SPEED_INCREASE_AMOUNT

            # collision check
            for obs in obstacles:
                if dino.rect.colliderect(obs.rect):
                    game_over = True
                    break

        # ---------- DRAW ----------
        screen.fill(WHITE)

        # ground
        pygame.draw.rect(screen, GROUND_COLOR, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

        # dashed line on ground to mimic chrome
        dash_w = 20
        gap = 12
        for i in range(0, WIDTH, dash_w + gap):
            pygame.draw.rect(screen, (140, 140, 140), (i, GROUND_Y + 18, dash_w, 4))

        # draw dino & obstacles
        dino.draw(screen)
        for obs in obstacles:
            obs.draw(screen)

        # score
        score_text = font.render(f"Score: {score}", True, BLACK)
        screen.blit(score_text, (WIDTH - 140, 10))

        # speed (for debug / fun)
        speed_text = font.render(f"Speed: {speed:.1f}", True, BLACK)
        screen.blit(speed_text, (10, 10))

        if game_over:
            over_text = big_font.render("GAME OVER", True, (200, 30, 30))
            restart_text = font.render("Press Enter to restart", True, BLACK)
            screen.blit(over_text, (WIDTH // 2 - over_text.get_width() // 2, HEIGHT // 2 - 40))
            screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 10))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
