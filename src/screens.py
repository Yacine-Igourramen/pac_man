import random
import pyglet
from pyglet import gl
from pyglet.window import key
import json
from maze import maze_assets, GameState
import time
from player_class import player
from pathlib import Path
import os
from pyglet.window import mouse
pyglet.font.add_file("src/JacquardaBastarda9-Regular.ttf")
pyglet.font.add_file("src/Micro5-Regular.ttf")
pyglet.font.add_file("src/Jacquard24-Regular.ttf")
pyglet.font.add_file("src/jacquard.12.ttf")
pyglet.font.add_file("src/windows_command_prompt.ttf")
pyglet.font.add_file("src/determination.ttf")
BG_COLOR = (40, 73, 60)
MENU_IMAGE = "menu.png"
## (x_min, y_min, x_max, y_max)
SPECK_AREA = (240, 82, 328, 150)
SPECK_LIFETIME = 4 #obvious (seconds)
SPECK_SPAWN_EVERY = (1, 2)  ## a new speck every random time between these (seconds)


def start_light_specks(window, batch, area, image_path='spec.png', group=None):

    sheet = pyglet.image.load(image_path)
    grid = pyglet.image.ImageGrid(sheet, rows=1, columns=3)

    for frame in grid:
        frame.anchor_x = frame.width // 2
        frame.anchor_y = frame.height // 2

    speck_anim = pyglet.image.Animation.from_image_sequence(grid, duration=SPECK_LIFETIME, loop=False)
    active_specks = []
    x_min, y_min, x_max, y_max = area

    def spawn_speck(dt):
        ## only draw new specks while the menu is showing, otherwise just keep waiting
        if window.state == GameState.MENU:
            x = random.uniform(x_min, x_max)
            y = random.uniform(y_min, y_max)

            sprite = pyglet.sprite.Sprite(speck_anim, x=x, y=y, batch=batch, group=group)

            speck_data = {
                'sprite': sprite,
                'vx': random.uniform(-6, 6),
                'vy': random.uniform(-12, -4)
            }
            active_specks.append(speck_data)

            @sprite.event
            def on_animation_end():
                if speck_data in active_specks:
                    active_specks.remove(speck_data)
                sprite.delete()

        pyglet.clock.schedule_once(spawn_speck, random.uniform(*SPECK_SPAWN_EVERY))

    def update(dt):
        for speck in active_specks:
            sprite = speck['sprite']
            ## they drift a little but never leave the area
            sprite.x = min(max(sprite.x + speck['vx'] * dt, x_min), x_max)
            sprite.y = min(max(sprite.y + speck['vy'] * dt, y_min), y_max)

    pyglet.clock.schedule_interval(update, 1 / 60)
    pyglet.clock.schedule_once(spawn_speck, 0.1)

class button:
    def __init__(self, name, button, label):
        self.name = name
        self.button = button
        self.label = label

## the menu screen and its 2 texts
class menu_screen():
    def __init__(self, screen_w, screen_h, parent):
        self.menu_batch = pyglet.graphics.Batch()
        self.selected = None
        self.bg_group = pyglet.graphics.Group(order=0)
        self.foreground = pyglet.graphics.Group(order=1) 
        self.ui_group = pyglet.graphics.Group(order=2)
        self.fade_group = pyglet.graphics.Group(order=3)
        ## the bg i scaled it a bit to cover the entire screen
        menu_image = pyglet.image.load(MENU_IMAGE)
        texture = menu_image.get_texture()
        gl.glBindTexture(texture.target, texture.id)
        gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST)
        gl.glTexParameteri(texture.target, gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST)
        self.bg_scale = max(screen_w / menu_image.width, screen_h / menu_image.height)
        self.bg_x = (screen_w - menu_image.width * self.bg_scale) / 2
        self.bg_y = (screen_h - menu_image.height * self.bg_scale) / 2
        self.background = pyglet.sprite.Sprite(
            menu_image,
            x=self.bg_x,
            y=self.bg_y,
            batch=self.menu_batch,
            group=self.bg_group
        )
        self.background.scale = self.bg_scale
        sx_min, sy_min, sx_max, sy_max = SPECK_AREA
        self.specks_area = (
            self.bg_x + sx_min * self.bg_scale,
            self.bg_y + (menu_image.height - sy_max) * self.bg_scale,
            self.bg_x + sx_max * self.bg_scale,
            self.bg_y + (menu_image.height - sy_min) * self.bg_scale,
        )
        ## everything (title and buttons) is lined up on the left margin of the screen
        margin = screen_w // 20
        button_margin = screen_w // 12
        ## how far the buttons are moved down from where they were
        drop = screen_h // 5
        # i put every button and label on layer 1 (elf.ui_group)
        start_button = pyglet.shapes.Rectangle(
            x=button_margin,
            y=(screen_h - 50) // 1.9 - drop,
            width=screen_w//6,
            height=50,
            color=(104, 145, 74, 0),
            batch=self.menu_batch,
            group=self.ui_group
        )
        start_label = pyglet.text.Label(
            "PLAY",
            x=start_button.x,
            y=start_button.y+5 + start_button.height / 2,
            font_name="windows command prompt",
            font_size=(screen_h + screen_w)//70,
            anchor_x="left",
            anchor_y="center",
            batch=self.menu_batch,
            group=self.ui_group,
            color=(150, 150, 150)
        )
        self.start_button = button("start", start_button, start_label)

        Exit_button = pyglet.shapes.Rectangle(
            x=button_margin,
            y=(screen_h - 50) // 2.9 - drop,
            width=screen_w//6,
            height=50,
            color=(104, 145, 74, 0),
            batch=self.menu_batch,
            group=self.ui_group
        )
        Exit_label = pyglet.text.Label(
            "EXIT",
            x=Exit_button.x,
            y=Exit_button.y+5 + Exit_button.height / 2,
            font_size=(screen_h + screen_w) //70,
            font_name="windows command prompt",
            anchor_x="left",
            anchor_y="center",
            batch=self.menu_batch,
            group=self.ui_group,
            color=(150, 150, 150)
        )
        self.exit_button = button("exit", Exit_button, Exit_label)

        leaderboard_button = pyglet.shapes.Rectangle(
            x=button_margin,
            y=(screen_h - 50) // 2.3 - drop,
            width=screen_w//6,
            height=50,
            color=(104, 145, 74, 0),
            batch=self.menu_batch,
            group=self.ui_group
        )
        leaderboard_label = pyglet.text.Label(
            "LEADERBOARD",
            x=leaderboard_button.x,
            y=leaderboard_button.y+5 + leaderboard_button.height / 2,
            font_name="windows command prompt",
            font_size=(screen_h + screen_w)//70,
            anchor_x="left",
            anchor_y="center",
            batch=self.menu_batch,
            group=self.ui_group,
            color=(150, 150, 150)
        )
        self.leaderboard_button = button("leaderboard", leaderboard_button, leaderboard_label)

        self.buttons = [self.exit_button, self.leaderboard_button, self.start_button]
        txt = "Maze of  \n       Hyrule"
        self.title2 = pyglet.text.Label(
            text=txt,
            font_name="Jacquard 12",
            font_size=150,
            color=(155, 155, 155, 255),
            width=900,
            x=margin-3,
            y=(screen_h//1.5)+3,
            anchor_x='left',
            anchor_y='center',
            align='left',
            multiline=True,
            batch=self.menu_batch,
            group=self.ui_group
        )
        self.title = pyglet.text.Label(
            text=txt,
            font_name="Jacquard 12",
            font_size=150,
            color=(255, 255, 255, 255),
            width=900,
            x=margin,
            y=screen_h//1.5,
            anchor_x='left',
            anchor_y='center',
            align='left',
            multiline=True,
            batch=self.menu_batch,
            group=self.ui_group
        )
        self.fade = pyglet.shapes.Rectangle(x=0, y=0, width=screen_w, height=screen_h, color=(0, 0, 0, 240), batch=self.menu_batch)
        self.anim = 1
        self.parent = parent
    ## starts the specks of light on the menu only, call it once with the window
    def start_specks(self, window):
        start_light_specks(window, self.menu_batch, self.specks_area, group=self.foreground)

    def on_key_press(self, symbol, modifiers, parent):

        label_color = (150, 150, 150)
        selected_label_color = (255, 255, 255)

        if symbol == key.W:
            if self.selected == None:
                self.selected = self.start_button
            else:
                num = self.buttons.index(self.selected) + 1 if self.buttons.index(self.selected) + 1 < len(self.buttons) else 0
                self.selected = self.buttons[num]
            for i in self.buttons:
                i.label.color = label_color
            self.selected.label.color = selected_label_color
        if symbol == key.S:
            if self.selected == None:
                self.selected = self.start_button
            else:
                num = self.buttons.index(self.selected) - 1 if self.buttons.index(self.selected) - 1 >= 0 else len(self.buttons)-1
                self.selected = self.buttons[num]
            for i in self.buttons:
                i.label.color = label_color
            self.selected.label.color = selected_label_color
        if symbol == key.ENTER:
            if self.selected is not None:
                if self.selected.name == "start":
                    self.anim = 2
                elif self.selected.name == "exit":
                    parent.state = parent.close()
                elif self.selected.name == "leaderboard":
                    parent.state = GameState.LEADER_BOARD
        if symbol == key.ESCAPE:
            parent.state = parent.close()

    def on_mouse_press(self, x, y, button, modifiers, parent):
        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):
            parent.close()

        if (self.start_button.button.x <= x <= self.start_button.button.x + self.start_button.button.width and
            self.start_button.button.y <= y <= self.start_button.button.y + self.start_button.button.height):
            self.anim = 2
            
        
        if (self.leaderboard_button.button.x <= x <= self.leaderboard_button.button.x + self.leaderboard_button.button.width and
            self.leaderboard_button.button.y <= y <= self.leaderboard_button.button.y + self.leaderboard_button.button.height):
            parent.state = GameState.LEADER_BOARD

    def on_mouse_motion(self, x, y, dx, dy):

        label_color = (150, 150, 150)
        selected_label_color = (255, 255, 255)

        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):

            self.exit_button.label.color = selected_label_color
            self.selected = None
        else:
            if self.selected == None:
                self.exit_button.label.color = label_color

        if (self.start_button.button.x <= x <= self.start_button.button.x + self.start_button.button.width and
            self.start_button.button.y <= y <= self.start_button.button.y + self.start_button.button.height):

            self.start_button.label.color = selected_label_color
            self.selected = None
        else:
            if self.selected == None:
                self.start_button.label.color = label_color

        if (self.leaderboard_button.button.x <= x <= self.leaderboard_button.button.x + self.leaderboard_button.button.width and
            self.leaderboard_button.button.y <= y <= self.leaderboard_button.button.y + self.leaderboard_button.button.height):

            self.leaderboard_button.label.color = selected_label_color
            self.selected = None
        else:
            if self.selected == None:
                self.leaderboard_button.label.color = label_color
    def animate(self):
        if self.anim == 1:
            if self.fade.opacity > 0:
                self.fade.opacity -= 40
                time.sleep(0.1)
            else:
                self.anim = 0
        elif self.anim == 2:
            self.fade.group = self.fade_group
            if self.fade.opacity < 255:
                self.fade.opacity += 40
                time.sleep(0.1)
            else:
                self.anim = 1
                self.parent.state = GameState.CHARACTER_SELECT


class Pause_screen():
    def __init__(self, screen_w, screen_h):
        self.pause_batch = pyglet.graphics.Batch()
        self.selected = None
        self.assets = []
        self.assets.append(pyglet.shapes.Rectangle(x=0, y=0, width=screen_w, height=screen_h, color=(0, 0, 0), batch=self.pause_batch))
        self.assets[-1].opacity = 150
        self.assets.append(pyglet.shapes.Rectangle(x=screen_w//4, y=screen_h//4, width=screen_w//2, height=screen_h//2, color=(0, 0, 0), batch=self.pause_batch))
        self.title = pyglet.text.Label(text="PAUSED", font_size=50, color=(255, 255, 255, 255), x=screen_w//2, y=screen_h//1.5, anchor_x='center', anchor_y='center', align='center', multiline=False, batch=self.pause_batch, group=None)
        continue_button = pyglet.shapes.Rectangle(
            x=(screen_w - screen_w//6) / 2,
            y=(screen_h - 50) // 1.9,
            width=screen_w//6,
            height=50,
            color=(50, 100, 200),
            batch=self.pause_batch
        )
        continue_label = pyglet.text.Label(
            "CONTINUE",
            x=continue_button.x + continue_button.width / 2,
            y=continue_button.y + continue_button.height / 2,
            font_size= (screen_h + screen_w)//100,
            anchor_x="center",
            anchor_y="center",
            batch=self.pause_batch
        )
        self.continue_button = button("continue", continue_button, continue_label)
        restart_button = pyglet.shapes.Rectangle(
            x=(screen_w - screen_w//6) / 2,
            y=(screen_h - 50) // 2.3,
            width=screen_w//6,
            height=50,
            color=(50, 100, 200),
            batch=self.pause_batch
        )
        restart_label = pyglet.text.Label(
            "RESTART",
            x=restart_button.x + restart_button.width / 2,
            y=restart_button.y + restart_button.height / 2,
            font_size= (screen_h + screen_w)//100,
            anchor_x="center",
            anchor_y="center",
            batch=self.pause_batch
        )
        self.restart_button = button("restart", restart_button, restart_label)
        exit_button = pyglet.shapes.Rectangle(
            x=(screen_w - screen_w//6) / 2,
            y=(screen_h - 50) // 2.9,
            width=screen_w//6,
            height=50,
            color=(50, 100, 200),
            batch=self.pause_batch
        )
        exit_label = pyglet.text.Label(
            "EXIT",
            x=exit_button.x + exit_button.width / 2,
            y=exit_button.y + exit_button.height / 2,
            font_size= (screen_h + screen_w)//100,
            anchor_x="center",
            anchor_y="center",
            batch=self.pause_batch
        )
        self.exit_button = button("exit", exit_button, exit_label)
        self.buttons = [self.exit_button, self.restart_button, self.continue_button]

    def on_key_press(self, symbol, modifiers, parent):
        if symbol == key.W:
            if self.selected == None:
                self.selected = self.continue_button
            else:
                num = self.buttons.index(self.selected) + 1 if self.buttons.index(self.selected) + 1 < len(self.buttons) else 0
                self.selected = self.buttons[num]
            for i in self.buttons:
                i.button.color =  (50, 100, 200)
            self.selected.button.color = (100, 150, 255)
        if symbol == key.S:
            if self.selected == None:
                self.selected = self.continue_button
            else:
                num = self.buttons.index(self.selected) - 1 if self.buttons.index(self.selected) - 1 >= 0 else len(self.buttons)-1
                self.selected = self.buttons[num]
            for i in self.buttons:
                i.button.color =  (50, 100, 200)
            self.selected.button.color = (100, 150, 255)
        if symbol == key.ENTER:
            if self.selected is not None:
                if self.selected.name == "continue":
                    parent.state = GameState.PLAYING
                elif self.selected.name == "exit":
                    parent.game_play = None
                    parent.state = GameState.MENU
                elif self.selected.name == "restart":
                    parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
                    parent.player.lvl_score = 0
                    parent.player.change_maze(parent.game_play)
                    parent.ready_timer = 3.0
                    parent.state = GameState.PLAYING
        if symbol == key.ESCAPE:
            parent.game_play = None
            parent.state = GameState.MENU
    
    def on_mouse_press(self, x, y, button, modifiers, parent):
        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):
            parent.game_play = None
            parent.state = GameState.MENU

        if (self.continue_button.button.x <= x <= self.continue_button.button.x + self.continue_button.button.width and
            self.continue_button.button.y <= y <= self.continue_button.button.y + self.continue_button.button.height):
            parent.state = GameState.PLAYING
        
        if (self.restart_button.button.x <= x <= self.restart_button.button.x + self.restart_button.button.width and
            self.restart_button.button.y <= y <= self.restart_button.button.y + self.restart_button.button.height):
            parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
            parent.player.lvl_score = 0
            parent.player.change_maze(parent.game_play)
            parent.ready_timer = 3.0
            parent.state = GameState.PLAYING

    def on_mouse_motion(self, x, y, dx, dy):
        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):

            self.exit_button.button.color = (100, 150, 255)
            self.selected = None
        else:
            if self.selected == None:
                self.exit_button.button.color = (50, 100, 200)

        if (self.continue_button.button.x <= x <= self.continue_button.button.x + self.continue_button.button.width and
            self.continue_button.button.y <= y <= self.continue_button.button.y + self.continue_button.button.height):

            self.continue_button.button.color = (100, 150, 255)
            self.selected = None
        else:
            if self.selected == None:
                self.continue_button.button.color = (50, 100, 200)

        if (self.restart_button.button.x <= x <= self.restart_button.button.x + self.restart_button.button.width and
            self.restart_button.button.y <= y <= self.restart_button.button.y + self.restart_button.button.height):

            self.restart_button.button.color = (100, 150, 255)
            self.selected = None
        else:
            if self.selected == None:
                self.restart_button.button.color = (50, 100, 200)


class Win_screen():
    def __init__(self, screen_w, screen_h):
        self.win_batch = pyglet.graphics.Batch()
        self.bg_group = pyglet.graphics.Group(order=0)
        self.background = pyglet.shapes.Rectangle(
        x=0,
        y=0,
        width=screen_w,
        height=screen_h,
        color=BG_COLOR,
        batch=self.win_batch,
        group=self.bg_group
    )
        self.assets = []
        self.assets.append(pyglet.text.Label(text=f'you won', font_name=None,font_size=100, color=(255, 255, 255, 255),x=screen_w//2-150,y=screen_h//2+50,width=None,height=None,anchor_x='left',anchor_y='baseline',align='left',multiline=False,batch=self.win_batch))
        self.player_name = ""
        self.assets.append(pyglet.text.Label(text=f'enter your name', font_name=None,font_size=20, color=(255, 255, 255, 255),x=screen_w//2-100,y=screen_h//2,width=None,height=None,anchor_x='left',anchor_y='baseline',align='left',multiline=False,batch=self.win_batch))
        self.name_label = pyglet.text.Label(
                            self.player_name,
                            font_size=70,
                            x=screen_w/2-100, y=screen_h//2-100,
                            anchor_x="center",
                            batch=self.win_batch,
                        )
        self.score = pyglet.text.Label(text=f"score: 0",
                                       font_name="windows command prompt",
                                       font_size=30, color=(255, 255, 255, 255),
                                       x=screen_w//2-200,
                                       y=screen_h//2-150,
                                       width=None,
                                       height=None,
                                       anchor_x='left',
                                       anchor_y='baseline',
                                       align='left',
                                       multiline=False,
                                       batch=self.win_batch)

    def update_score(self, score):
        self.score.text = f"SCORE: {score}"
    def on_text(self, text):
        self.player_name += text
        self.name_label.text = self.player_name
    def on_key_press(self, symbol, modifiers, parent, data):
        if symbol == key.BACKSPACE:
            self.player_name = self.player_name[:-1]
            self.name_label.text = self.player_name
        if symbol == key.ENTER:
            if self.player_name != "":
                file_path = Path(__file__).parent.parent / parent.score_file
                data.append({self.player_name: parent.player.score})
                with open(file_path, "w") as file:
                    json.dump(data, file, indent=4)
            parent.state = GameState.MENU
        if symbol == key.ESCAPE:
            parent.state = GameState.MENU


class lose_screen():
    def __init__(self, screen_w, screen_h):
        self.lose_batch = pyglet.graphics.Batch()
        self.bg_group = pyglet.graphics.Group(order=0)
        self.background = pyglet.shapes.Rectangle(
        x=0,
        y=0,
        width=screen_w,
        height=screen_h,
        color=BG_COLOR,
        batch=self.lose_batch,
        group=self.bg_group
    )
        self.assets = []
        self.assets.append(pyglet.text.Label(text=f'you are dead', font_name=None,font_size=100, color=(255, 255, 255, 255),x=screen_w//2-150,y=screen_h//2+50,width=None,height=None,anchor_x='left',anchor_y='baseline',align='left',multiline=False,batch=self.lose_batch))
        self.player_name = ""
        self.assets.append(pyglet.text.Label(text=f'enter your name', font_name=None,font_size=20, color=(255, 255, 255, 255),x=screen_w//2-100,y=screen_h//2,width=None,height=None,anchor_x='left',anchor_y='baseline',align='left',multiline=False,batch=self.lose_batch))
        self.name_label = pyglet.text.Label(
                            self.player_name,
                            font_size=70,
                            x=screen_w/2-100, y=screen_h//2-100,
                            anchor_x="center",
                            batch=self.lose_batch,
                        )
        self.score = pyglet.text.Label(text=f"score: 0", font_name=None,font_size=30, color=(255, 255, 255, 255),x=screen_w//2-200,y=screen_h//2-150,width=None,height=None,anchor_x='left',anchor_y='baseline',align='left',multiline=False,batch=self.lose_batch)

    def update_score(self, score):
        self.score.text = f"SCORE: {score}"
    def on_text(self, text):
        self.player_name += text
        self.name_label.text = self.player_name
    def on_key_press(self, symbol, modifiers, parent, data):
        if symbol == key.BACKSPACE:
            self.player_name = parent.lose.player_name[:-1]
            self.name_label.text = self.player_name
        if symbol == key.ENTER:
            if self.player_name != "":
                file_path = Path(__file__).parent.parent / parent.score_file
                data.append({self.player_name: parent.player.score})
                with open(file_path, "w") as file:
                    json.dump(data, file, indent=4)
            parent.state = GameState.MENU
        if symbol == key.ESCAPE:
            parent.state = GameState.MENU

class leaderboard_screen():
    def __init__(self, screen_w, screen_h, data):
        self.data = sorted(data, key=lambda x: list(x.values())[0], reverse=True)
        self.lead_batch = pyglet.graphics.Batch()
        cell_size = (screen_h-300)//10
        self.obj = []
        offset = 0
        self.bg_group = pyglet.graphics.Group(order=0)
        self.background = pyglet.shapes.Rectangle(
        x=0,
        y=0,
        width=screen_w,
        height=screen_h,
        color=BG_COLOR,
        batch=self.lead_batch,
        group=self.bg_group
    )

        for i, score in enumerate(self.data):
            shape = pyglet.shapes.Rectangle(
                        x=(screen_w - screen_w//3) / 2,
                        y=(screen_h-100) - offset,
                        width=screen_w//3,
                        height=cell_size,
                        color=(150, 100, 250),
                        batch=self.lead_batch
                    )
            self.obj.append(shape)
            self.obj.append(pyglet.text.Label(
                            f"{list(score.keys())[0]} : {list(score.values())[0]}",
                            x=shape.x + shape.width / 2,
                            y=shape.y + shape.height / 2,
                            font_size= (screen_h + screen_w)//100,
                            anchor_x="center",
                            anchor_y="center",
                            batch=self.lead_batch
                            ))
            offset += cell_size + 10
        exit_button = pyglet.shapes.Rectangle(
                            x=screen_w // 100,
                            y=screen_h//100,
                            width=screen_w//10,
                            height=screen_h//8,
                            color=(250, 100, 250),
                            batch=self.lead_batch
                        )
        exit_label = pyglet.text.Label(
                        f"MENU",
                        x=exit_button.x + exit_button.width / 2,
                        y=exit_button.y + exit_button.height / 2,
                        font_size= (screen_h + screen_w)//100,
                        anchor_x="center",
                        anchor_y="center",
                        batch=self.lead_batch
                    )
        self.exit_button = button("menu", exit_button, exit_label)

    def on_mouse_motion(self, x, y, dx, dy):
        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):

            self.exit_button.button.color = (250, 100, 250)
        else:
            self.exit_button.button.color = (200, 50, 200)

    def on_mouse_press(self, x, y, button, modifiers, parent):
        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):
            parent.game_play = None
            parent.state = GameState.MENU

    def on_key_press(self, symbol, modifiers, parent):
        if symbol == key.ESCAPE:
            parent.game_play = None
            parent.state = GameState.MENU


class character_selection:
    def __init__(self, screen_w, screen_h, parent):
        self.char_sel_batch = pyglet.graphics.Batch()
        self.bg_group = pyglet.graphics.Group(order=0)
        self.fr_group = pyglet.graphics.Group(order=1)
        self.selected = None
        self.background = pyglet.shapes.Rectangle(
            x=0,
            y=0,
            width=screen_w,
            height=screen_h,
            color=BG_COLOR,
            batch=self.char_sel_batch,
            group=self.bg_group
        )
        ###### first button
        self.zelda = pyglet.shapes.Rectangle(
            x=screen_w//4 - 250//2,
            y=screen_h//2 - 250//2,
            width=250,
            height=250,
            color = (201, 166, 144),
            batch=self.char_sel_batch
        )
        image_path = os.path.join(os.path.dirname(__file__), "zelda.png")
        sheet = pyglet.image.load(image_path)
        self.z_grid = pyglet.image.ImageGrid(sheet, 4, 4)
        self.player1 = pyglet.sprite.Sprite(
            self.z_grid[15],
            x=self.zelda.x,
            y=self.zelda.y,
            batch=self.char_sel_batch
        )
        scale_x = self.zelda.width / self.player1.width
        scale_y = self.zelda.height / self.player1.height

        self.player1.scale = min(scale_x, scale_y)
        self.zelda_button = button("zelda", self.zelda, self.player1)

        ###### second button
        self.link = pyglet.shapes.Rectangle(
            x=screen_w - (screen_w//4) - 250//2,
            y=screen_h//2 - 250//2,
            width=250,
            height=250,
            color = (201, 166, 144),
            batch=self.char_sel_batch
        )
        image_path = os.path.join(os.path.dirname(__file__), "link.png")
        sheet = pyglet.image.load(image_path)
        self.l_grid = pyglet.image.ImageGrid(sheet, 4, 4)
        self.player2 = pyglet.sprite.Sprite(
            self.l_grid[15],
            x=self.link.x,
            y=self.link.y,
            batch=self.char_sel_batch
        )
        exit_button = pyglet.shapes.Rectangle(
            x=screen_w // 100,
            y=screen_h//100,
            width=screen_w//10,
            height=screen_h//8,
            color=(250, 100, 250),
            batch=self.char_sel_batch
        )
        exit_label = pyglet.text.Label(
            f"MENU",
            x=exit_button.x + exit_button.width / 2,
            y=exit_button.y + exit_button.height / 2,
            font_size= (screen_h + screen_w)//100,
            anchor_x="center",
            anchor_y="center",
            batch=self.char_sel_batch
        )
        self.exit_button = button("menu", exit_button, exit_label)
        # Scale to fit inside the button (90% of its dimensions)
        scale_x = self.link.width / self.player2.width
        scale_y = self.link.height / self.player2.height

        self.player2.scale = min(scale_x, scale_y)
        self.link_button = button("link", self.link, self.player2)
        self.buttons = [self.link_button, self.zelda_button]
        self.fade = pyglet.shapes.Rectangle(x=0, y=0, width=screen_w, height=screen_h, color=(0, 0, 0, 240), batch=self.char_sel_batch, group=self.fr_group)
        self.anim = 1
        self.parent = parent
        self.where_to = None

    def sleep(self, dt):
        time.sleep(3)

    def on_key_press(self, symbol, modifiers, parent):
        if symbol == key.D:
            if self.selected == None:
                self.selected = self.link_button
            elif self.selected == self.link_button:
                self.selected = self.zelda_button
            elif self.selected == self.zelda_button:
                self.selected = self.link_button
            for i in self.buttons:
                i.button.color =  (201, 166, 144)
            self.selected.button.color = (201, 166, 200)
        if symbol == key.A:
            if self.selected == None:
                self.selected = self.zelda_button
            elif self.selected == self.link_button:
                self.selected = self.zelda_button
            elif self.selected == self.zelda_button:
                self.selected = self.link_button
            for i in self.buttons:
                i.button.color =  (201, 166, 144)
            self.selected.button.color = (201, 166, 200)
        if symbol == key.ENTER:
            if self.selected is not None:
                if self.selected.name == "zelda":
                    parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
                    parent.player = player(parent.health, maze=parent.game_play, costs=[parent.pac_gum_cost, parent.super_pac_gum_cost, parent.ghost_cost], grid=self.z_grid)
                elif self.selected.name == "link":
                    parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
                    parent.player = player(parent.health, maze=parent.game_play, costs=[parent.pac_gum_cost, parent.super_pac_gum_cost, parent.ghost_cost], grid=self.l_grid)
                self.anim = 2
                self.where_to = GameState.PLAYING
        if symbol == key.ESCAPE:
            parent.game_play = None
            parent.state = GameState.MENU

    def on_mouse_press(self, x, y, button, modifiers, parent):
        if (self.zelda.x <= x <= self.zelda.x + self.zelda.width and
            self.zelda.y <= y <= self.zelda.y + self.zelda.height):
            parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
            parent.player = player(parent.health, maze=parent.game_play, costs=[parent.pac_gum_cost, parent.super_pac_gum_cost, parent.ghost_cost], grid=self.z_grid)
            self.anim = 2
            self.where_to = GameState.PLAYING

        if (self.link.x <= x <= self.link.x + self.link.width and
            self.link.y <= y <= self.link.y + self.link.height):
            parent.game_play = maze_assets(parent.info[0][0], parent.info[0][1], parent.info[0][2], parent.info[0][3], parent.number_of_gum)
            parent.player = player(parent.health, maze=parent.game_play, costs=[parent.pac_gum_cost, parent.super_pac_gum_cost, parent.ghost_cost], grid=self.l_grid)
            self.anim = 2
            self.where_to = GameState.PLAYING

        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):
            parent.game_play = None
            self.anim = 2
            self.where_to = GameState.MENU

    def on_mouse_motion(self, x, y, dx, dy):
        if (self.zelda.x <= x <= self.zelda.x + self.zelda.width and
            self.zelda.y <= y <= self.zelda.y + self.zelda.height):

            self.zelda.color = (201, 166, 144)
            self.selected = None
        else:
            if self.selected == None:
                self.zelda.color = (201, 166, 120)

        if (self.link.x <= x <= self.link.x + self.link.width and
            self.link.y <= y <= self.link.y + self.link.height):

            self.link.color = (201, 166, 144)
            self.selected = None
        else:
            if self.selected == None:
                self.link.color = (201, 166, 120)

        if (self.exit_button.button.x <= x <= self.exit_button.button.x + self.exit_button.button.width and
            self.exit_button.button.y <= y <= self.exit_button.button.y + self.exit_button.button.height):

            self.exit_button.button.color = (250, 100, 250)
        else:
            self.exit_button.button.color = (200, 50, 200)

    def animate(self):
        if self.anim == 1:
            if self.fade.opacity > 0:
                self.fade.opacity -= 40
                time.sleep(0.1)
            else:
                self.anim = 0
        elif self.anim == 2:
            if self.fade.opacity < 255:
                self.fade.opacity += 40
                time.sleep(0.1)
            else:
                self.anim = 0
                self.parent.state = self.where_to
                if self.where_to == GameState.PLAYING:
                    self.parent.ready_timer = 3.0