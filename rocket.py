import pygame
import random
import math
from collections import deque

# quick settings, tweak these to mess with how the sim behaves
WIDTH, HEIGHT = 1000, 800
POP_SIZE = 100
LIFESPAN = 500       # how many frames a generation gets to live
MUTATION_RATE = 0.01
TRAIL_SECONDS = 2
TRAIL_FRAMES = TRAIL_SECONDS * 60  # assumes we're running at 60fps
GRID_SPACING = 50

TARGET = pygame.Vector2(WIDTH // 2, 50)
TARGET_RADIUS = 50

# just a bar sitting in the middle of the screen for now, could add more later
OBSTACLE = pygame.Rect(WIDTH // 2 - 200, 300, 400, 30)
OBSTACLES = [OBSTACLE]

# pad the rockets launch from at the bottom of the screen
LAUNCH_PAD_SIZE = (80, 16)
LAUNCH_PAD = pygame.Rect(0, 0, *LAUNCH_PAD_SIZE)
LAUNCH_PAD.midtop = (WIDTH // 2, HEIGHT - 20)


class DNA:
    """A rocket's "genome" - basically just a list of push directions, one per frame."""

    def __init__(self, genes=None):
        if genes:
            self.genes = genes
        else:
            self.genes = []
            for _ in range(LIFESPAN):
                angle = random.uniform(0, 2 * math.pi)
                force = random.uniform(0, 0.5)
                self.genes.append(pygame.Vector2(math.cos(angle) * force, math.sin(angle) * force))

    def crossover(self, partner):
        # pick a random cut point and splice the two gene lists together
        midpoint = random.randint(0, LIFESPAN - 1)
        new_genes = self.genes[:midpoint] + partner.genes[midpoint:]
        return DNA(new_genes)

    def mutate(self):
        # small random chance per-gene to just throw in a totally new force vector
        for i in range(LIFESPAN):
            if random.random() < MUTATION_RATE:
                angle = random.uniform(0, 2 * math.pi)
                force = random.uniform(0, 0.5)
                self.genes[i] = pygame.Vector2(math.cos(angle) * force, math.sin(angle) * force)


class Rocket:
    def __init__(self, dna=None):
        self.pos = pygame.Vector2(WIDTH // 2, HEIGHT - 50)
        self.vel = pygame.Vector2(0, 0)
        self.acc = pygame.Vector2(0, 0)
        self.dna = dna if dna else DNA()
        self.fitness = 0
        self.crashed = False
        self.completed = False
        self.trail = deque()  # (frame_born, pos) so we can fade the trail out over time

    def update(self, frame_count):
        # pop off trail points that are older than ~2 seconds - since we push
        # in order, the deque is basically already sorted so this is cheap
        while self.trail and frame_count - self.trail[0][0] > TRAIL_FRAMES:
            self.trail.popleft()

        if self.crashed or self.completed:
            return

        self.acc += self.dna.genes[frame_count]
        self.vel += self.acc
        self.vel.scale_to_length(min(self.vel.length(), 6))  # cap top speed
        self.pos += self.vel
        self.acc *= 0

        self.trail.append((frame_count, self.pos.copy()))

        if self.pos.distance_to(TARGET) < TARGET_RADIUS:
            self.completed = True

        # went off screen or smacked into something -> dead
        hit_obstacle = any(obs.collidepoint(self.pos.x, self.pos.y) for obs in OBSTACLES)
        out_of_bounds = self.pos.x < 0 or self.pos.x > WIDTH or self.pos.y < 0 or self.pos.y > HEIGHT
        if hit_obstacle or out_of_bounds:
            self.crashed = True

    def calc_fitness(self):
        d = self.pos.distance_to(TARGET)
        if d < 1:
            d = 1  # avoid dividing by zero for rockets basically on top of the target

        self.fitness = 1.0 / d

        if self.completed:
            self.fitness *= 10
        if self.crashed:
            self.fitness /= 10

    def draw(self, screen):
        # fading trail behind the rocket, dimmer near the tail
        if len(self.trail) > 1:
            count = len(self.trail)
            for i in range(count - 1):
                _, p1 = self.trail[i]
                _, p2 = self.trail[i + 1]
                alpha = int(255 * (i + 1) / count)
                fade_color = (alpha, alpha, alpha)
                pygame.draw.line(screen, fade_color, (int(p1.x), int(p1.y)), (int(p2.x), int(p2.y)), 2)

        if self.completed:
            color = (0, 255, 0)
        elif self.crashed:
            color = (255, 0, 0)
        else:
            color = (100, 150, 255)
        pygame.draw.circle(screen, color, (int(self.pos.x), int(self.pos.y)), 4)


class Population:
    def __init__(self):
        self.rockets = [Rocket() for _ in range(POP_SIZE)]
        self.mating_pool = []

    def evaluate(self):
        max_fit = 0
        for rocket in self.rockets:
            rocket.calc_fitness()
            if rocket.fitness > max_fit:
                max_fit = rocket.fitness

        # build a mating pool where fitter rockets show up more often
        self.mating_pool = []
        for rocket in self.rockets:
            n = int((rocket.fitness / max_fit) * 100)
            self.mating_pool.extend([rocket] * n)

    def selection(self):
        new_rockets = []
        for _ in range(POP_SIZE):
            parent_a = random.choice(self.mating_pool).dna
            parent_b = random.choice(self.mating_pool).dna
            child_dna = parent_a.crossover(parent_b)
            child_dna.mutate()
            new_rockets.append(Rocket(child_dna))
        self.rockets = new_rockets


def draw_grid(screen, font):
    # background coordinate grid, mostly here so you can eyeball positions/trajectories
    grid_color = (45, 45, 60)
    label_color = (110, 110, 130)

    for x in range(0, WIDTH + 1, GRID_SPACING):
        pygame.draw.line(screen, grid_color, (x, 0), (x, HEIGHT))
        if x % (GRID_SPACING * 2) == 0:
            label = font.render(str(x), True, label_color)
            screen.blit(label, (x + 2, 2))

    for y in range(0, HEIGHT + 1, GRID_SPACING):
        pygame.draw.line(screen, grid_color, (0, y), (WIDTH, y))
        if y % (GRID_SPACING * 2) == 0:
            label = font.render(str(y), True, label_color)
            screen.blit(label, (2, y + 2))


def draw_launch_pad(screen):
    pad_color = (80, 80, 90)
    stripe_color = (230, 200, 60)
    pygame.draw.rect(screen, pad_color, LAUNCH_PAD)
    pygame.draw.rect(screen, stripe_color, LAUNCH_PAD, 2)
    pygame.draw.circle(screen, stripe_color, LAUNCH_PAD.center, 4, 1)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Smart Rockets Evolution Sandbox")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 18)
    grid_font = pygame.font.SysFont("Arial", 12)

    population = Population()
    frame_count = 0
    generation = 1
    total_reached = 0  # how many rockets have ever made it to the target, across all gens

    running = True
    while running:
        clock.tick(60)
        screen.fill((20, 20, 30))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        draw_grid(screen, grid_font)

        pygame.draw.circle(screen, (40, 220, 100), (int(TARGET.x), int(TARGET.y)), TARGET_RADIUS)
        for obs in OBSTACLES:
            pygame.draw.rect(screen, (220, 60, 60), obs)
        draw_launch_pad(screen)

        all_stopped = True
        for rocket in population.rockets:
            rocket.update(frame_count)
            rocket.draw(screen)
            if not rocket.crashed and not rocket.completed:
                all_stopped = False

        frame_count += 1

        reached_this_gen = sum(1 for rocket in population.rockets if rocket.completed)

        # generation's over once we run out of frames or every rocket is dead/done
        if frame_count >= LIFESPAN or all_stopped:
            total_reached += reached_this_gen
            population.evaluate()
            population.selection()
            frame_count = 0
            generation += 1

        gen_text = font.render(f"Generation: {generation}", True, (255, 255, 255))
        frame_text = font.render(f"Fuel/Frame: {frame_count}/{LIFESPAN}", True, (255, 255, 255))
        reached_text = font.render(
            f"Reached Target: {reached_this_gen}/{POP_SIZE} (this gen)  |  {total_reached} all-time",
            True, (255, 255, 255)
        )
        screen.blit(gen_text, (10, 10))
        screen.blit(frame_text, (10, 30))
        screen.blit(reached_text, (10, 50))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
