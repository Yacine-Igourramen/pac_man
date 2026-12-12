from ghosts import Ghost
import pyglet
from pyglet import shapes
from pyglet import gl
from pyglet.math import Mat4
import os
from enum import Enum, auto
import random
BG_COLOR = (40, 89, 161)
WALL_TILE = 64
PATCH_TILE = 32
## chance for E1 of the 4 quarters of cell patch to be active in a floor cell
PATCH_CHANCE = 0.7
## chance for 1 of the 4 quarters of grass to be active in a floor cell
GRASS_CHANCE = 0.2


class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSE = auto()
    WIN = auto()
    GAME_OVER = auto()
    LEADER_BOARD = auto()
    CHARACTER_SELECT = auto()


def wall_node_masks(maze):
    """
    walls live on the CORNERS between cells instead of taking a tile of their own.
    for a maze of w x h cells there are (w+1) x (h+1) corners, each one gets a maze.png
    tile chosen with the same bitmask logic as before:  1 = arm going up, 2 = right, 4 = down, 8 = left
    a corner (i, j) is the bottom left corner of cell (row j, col i)
    returns a dict {(i, j): mask} (corners with no wall touching them are left out)
    """
    h_cells = len(maze)
    w_cells = len(maze[0])
    ## horiz[j][i] : wall piece going from corner (i, j) to corner (i + 1, j)
    horiz = [[False] * w_cells for _ in range(h_cells + 1)]
    ## vert[j][i]  : wall piece going from corner (i, j) to corner (i, j + 1)
    vert = [[False] * (w_cells + 1) for _ in range(h_cells)]
    for c in range(h_cells):
        for i in range(w_cells):
            cell = maze[c][i]
            if cell & 1:  ## north
                horiz[c + 1][i] = True
            if cell & 2:  ## east
                vert[c][i + 1] = True
            if cell & 4:  ## south
                horiz[c][i] = True
            if cell & 8:  ## west
                vert[c][i] = True
    masks = {}
    for j in range(h_cells + 1):
        for i in range(w_cells + 1):
            mask = 0
            if j < h_cells and vert[j][i]:
                mask |= 1
            if i < w_cells and horiz[j][i]:
                mask |= 2
            if j > 0 and vert[j - 1][i]:
                mask |= 4
            if i > 0 and horiz[j][i - 1]:
                mask |= 8
            if mask:
                masks[(i, j)] = mask
    return masks


def load_wall_tiles():
    """cuts maze.png (4 x 4 tiles of 64 px) into the 16 wall tiles, tile index = the bitmask"""
    here = os.path.dirname(__file__)
    for path in (os.path.join(here, "maze.png"), os.path.join(here, "..", "maze.png")):
        if os.path.exists(path):
            break
    texture = pyglet.image.load(path).get_texture()
    ## keep the pixel art crisp when it gets scaled
    gl.glBindTexture(texture.target, texture.id)
    gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST)
    gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST)
    ## same layout as the old sheet: column = mask // 4, row (from the bottom) = mask % 4
    return [texture.get_region((v // 4) * WALL_TILE, (v % 4) * WALL_TILE, WALL_TILE, WALL_TILE) for v in range(16)]

def load_patch_quarters(filename="cell_patch.png"):
    """cuts a patch image (64 x 64) into its 4 quarters of 32 px: [bottom left, bottom right, top left, top right]
    looked for in src/ then in the project root, returns [] (and warns) if it can't be found"""
    here = os.path.dirname(__file__)
    for path in (os.path.join(here, filename), os.path.join(here, "..", filename)):
        if os.path.exists(path):
            break
    else:
        print(f"warning: {filename} not found, skipping it")
        return []
    texture = pyglet.image.load(path).get_texture()
    ## keep the pixel art crisp when it gets scaled
    gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST)
    gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST)
    return [texture.get_region(x * PATCH_TILE, y * PATCH_TILE, PATCH_TILE, PATCH_TILE) for y in range(2) for x in range(2)]


## the maze stuff
class maze_assets():
    def __init__(self, maze, size, width, height, num_pac_gum):
        ## a special batch
        self.main_batch = pyglet.graphics.Batch()
        self.ghost_batch = pyglet.graphics.Batch()
        ## groups to control draw order (floor below walls and pacgums)
        self.background = pyglet.graphics.Group(order=0)
        self.floor_group = pyglet.graphics.Group(order=1)
        self.grass_group = pyglet.graphics.Group(order=1.25)
        self.patch_group = pyglet.graphics.Group(order=1.5)
        self.wall_group = pyglet.graphics.Group(order=2)
        self.maze_group = pyglet.graphics.Group(order=3)
        self.ghost_group = pyglet.graphics.Group(order=3)
        self.bg= pyglet.shapes.Rectangle(
            x=0,
            y=0,
            width=width,
            height=height,
            color=BG_COLOR,
            batch=self.main_batch,
            group=self.background
        )
        ## this dictionary is gonna be used by the player to translate their position from a maze cell to screen coordinates
        self.translator = {}
        ## and this one holds the cell and the corresponding pac-gum
        self.pac_gums = {}
        ## just a list to hold the maze drawings
        self.objects = []
        ## the maze because the player needs it even tho its not used here
        self.maze = maze
        self.size = size
        ## ★★★ store screen dimensions for placing indicators
        self.width = width
        self.height = height
        image_path = os.path.join(os.path.dirname(__file__), "floor.png")
        image = pyglet.image.load(image_path)
        patch_quarters = load_patch_quarters("cell_patch.png")
        grass_quarters = load_patch_quarters("grass_patch.png")
        shield_path = os.path.join(os.path.dirname(__file__), "shield.png")
        shield_image = pyglet.image.load(shield_path)
        shield_sh = os.path.join(os.path.dirname(__file__), "shield.shadow.png")
        shield_shadow = pyglet.image.load(shield_sh)
        shield_offset_x = (size - shield_image.width) // 2
        shield_offset_y = (size - shield_image.height) // 2
        rupee_path = os.path.join(os.path.dirname(__file__), "pacgum_rupee.png")
        rupee_image = pyglet.image.load(rupee_path)
        rupee_offset_x = (size - rupee_image.width) // 2
        rupee_offset_y = (size - rupee_image.height) // 2
        ## a lot of calculations are happening below
        w_cells = len(maze[0])
        h_cells = len(maze)
        w_start = (width-(w_cells*size))//2
        h_start = (height-(h_cells*size))//2
        randomiser = []
        for c, line in enumerate(maze):
            for i, cell in enumerate(line):
                ## we fill the translator with the coodinates the player can be in
                self.translator[(c, i)] = (w_start + i * size, h_start + c * size)
                if cell != 15:
                    randomiser.append((c, i))
        def get_open_cell(r, c):
            if maze[r][c] != 15:
                return (r, c)
            for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h_cells and 0 <= nc < w_cells and maze[nr][nc] != 15:
                    return (nr, nc)
            return (r, c)

        self.super_pac_gums = {
            get_open_cell(h_cells - 1, 0),
            get_open_cell(h_cells - 1, w_cells - 1),
            get_open_cell(0, 0),
            get_open_cell(0, w_cells - 1),
        }

        random.shuffle(randomiser)
        randomiser = [pos for pos in randomiser if pos not in self.super_pac_gums][:num_pac_gum]
        ## ★★★ 4 ghosts in each corner
        ghost_configs = [
            ((h_cells - 1, 0), (255, 0, 0, 255), "bfs"),            ## ★★★ top left
            ((h_cells - 1, w_cells - 1), (255, 184, 255, 255), "greedy"),  ## ★★★ top right
            ((0, 0), (0, 255, 255, 255), "bfs"),                    ## ★★★ bottom left
            ((0, w_cells - 1), (255, 184, 82, 255), "bfs"),         ## ★★★ bottom rright
        ]
        ## ★★★ list holding all 4 ghosts
        self.ghosts = []
        for corner, color, algo in ghost_configs:
            self.ghosts.append(Ghost(corner, self.translator, maze, size, self.ghost_batch, color=color, group=self.ghost_group, algo=algo))
        for cord in self.translator.values():
            ## we use the same player coordinates to fill the floor of the cell
            self.objects.append(pyglet.sprite.Sprite(image, x=cord[0], y=cord[1], batch=self.main_batch, group=self.floor_group))
            ## and scale it accordingly 
            self.objects[-1].scale = size / image.width
            quarter_size = size / 2
            ## grass,, every quarter is on or off on its own, but a cell always keeps at least one (1 to 4)
            if grass_quarters:
                active = [random.random() < GRASS_CHANCE for _ in grass_quarters]
                if not any(active):
                    active[random.randrange(len(active))] = True
                for k, quarter in enumerate(grass_quarters):
                    if active[k]:
                        grass_sprite = pyglet.sprite.Sprite(
                            quarter,
                            x=cord[0] + (k % 2) * quarter_size,
                            y=cord[1] + (k // 2) * quarter_size,
                            batch=self.main_batch,
                            group=self.grass_group,
                        )
                        grass_sprite.scale = quarter_size / PATCH_TILE
                        self.objects.append(grass_sprite)
            ## every cell quarter is switched on or off on its own, any combination0 to 4 is possible
            for k, quarter in enumerate(patch_quarters):
                if random.random() < PATCH_CHANCE:
                    quarter_sprite = pyglet.sprite.Sprite(
                        quarter,
                        x=cord[0] + (k % 2) * quarter_size,
                        y=cord[1] + (k // 2) * quarter_size,
                        batch=self.main_batch,
                        group=self.patch_group,
                    )
                    quarter_sprite.scale = quarter_size / PATCH_TILE
                    self.objects.append(quarter_sprite)
        ## we added the floors first now the walls so they're above them
        ## walls are drawn on the cell CORNERS with the maze.png tiles (one sprite per corner), so they
        ## take no room of their own: the cells keep the full size and the walls overlap their edges
        wall_tiles = load_wall_tiles()
        wall_scale = size / WALL_TILE
        for (i, j), mask in wall_node_masks(maze).items():
            sprite = pyglet.sprite.Sprite(
                wall_tiles[mask],
                x=w_start + i * size - size // 2,
                y=h_start + j * size - size // 2,
                batch=self.main_batch,
                group=self.wall_group,
            )
            sprite.scale = wall_scale
            self.objects.append(sprite)
        for c, line in enumerate(maze):
            for i, cell in enumerate(line):
                ## here we fill the pac-gums dictionary
                if (c, i) in self.super_pac_gums:
                    shadow = pyglet.sprite.Sprite(shield_shadow, 
                                x=w_start + i * size + shield_offset_x + 10,
                                y=(h_start + c * size + shield_offset_y)-5,
                                batch=self.main_batch,
                                group=self.maze_group,)
                    shadow.color = (100, 100, 100)
                    shadow.scale = 0.7
                    self.pac_gums[(c, i)] = [pyglet.sprite.Sprite(shield_image, 
                                            x=w_start + i * size + shield_offset_x,
                                            y=h_start + c * size + shield_offset_y,
                                            batch=self.main_batch,
                                            group=self.maze_group,),
                                            shadow]
                elif (c, i) in randomiser:
                    sp = pyglet.sprite.Sprite(
                        rupee_image,
                        x=w_start + i * size + rupee_offset_x,
                        y=h_start + c * size + rupee_offset_y,
                        batch=self.main_batch,
                        group=self.maze_group,
                    )
                    sp.scale = 1.0
                    self.pac_gums[(c, i)] = [sp]
                else:
                    self.pac_gums[(c, i)] = None