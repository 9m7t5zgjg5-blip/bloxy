"""
Blox Obby - a Roblox-style 3D obstacle course (obby) built with Python + Ursina.

Run:
    pip install ursina
    python main.py

Controls:
    WASD  - move
    Space - jump
    Mouse - look around
    Esc   - quit

Reach the golden platform at the top. Avoid the lava!
"""

import math
import os

from panda3d.core import loadPrcFileData
loadPrcFileData('', 'gl-version 3 3')

import re

from ursina import *
from ursina.shaders.unlit_with_fog_shader import unlit_with_fog_shader
from ursina.shaders.unlit_shader import unlit_shader
from ursina.shaders.text_shader import text_shader

for _shader in (unlit_with_fog_shader, unlit_shader, text_shader):
    for _part in ('vertex', 'fragment'):
        _src = getattr(_shader, _part)
        _src = re.sub(r'^\s*#version\s+1[34]0', '#version 150', _src)
        setattr(_shader, _part, _src)

app = Ursina(title='Blox Obby', borderless=False,
             window_type=os.environ.get('URSINA_WINDOW_TYPE', 'onscreen'))
window.color = color.hex('#87ceeb')
if application.window_type != 'none':
    window.fps_counter.enabled = False
    window.exit_button.visible = False
    mouse.locked = True

if application.window_type != 'none':
    Sky()

GRAVITY = 25
SPEED = 6
JUMP_VELOCITY = 11
KILL_Y = -25

solids = []
lava_blocks = []
checkpoints = []
coins = []

game = {'coins': 0, 'time': 0.0, 'won': False}


def lerp_angle(a, b, t):
    diff = (b - a + 180) % 360 - 180
    return a + diff * min(t, 1)


def platform(x, y, z, sx=3, sz=3, col=color.gray, sy=0.5, kind='normal'):
    """Create a solid block whose top surface sits at height `y`."""
    e = Entity(model='cube', color=col, position=Vec3(x, y - sy / 2, z),
               scale=(sx, sy, sz), collider='box')
    e.kind = kind
    solids.append(e)
    if kind == 'lava':
        lava_blocks.append(e)
    return e


def checkpoint(x, y, z):
    pad = Entity(model='cube', color=color.gray, position=Vec3(x, y + 0.1, z),
                 scale=(2, 0.2, 2), collider='box')
    pad.activated = False
    checkpoints.append(pad)
    return pad


def coin(x, y, z):
    c = Entity(model='sphere', color=color.gold, position=Vec3(x, y, z),
               scale=(0.55, 0.1, 0.55), collider='box')
    c.base_y = y
    coins.append(c)


class MovingPlatform(Entity):
    def __init__(self, x, y, z, sx, sz, distance, speed, col=color.orange):
        super().__init__(model='cube', color=col, position=Vec3(x, y - 0.25, z),
                         scale=(sx, 0.5, sz), collider='box')
        self.origin_x = x
        self.distance = distance
        self.speed = speed
        self.delta_x = 0
        solids.append(self)

    def update(self):
        prev_x = self.x
        self.x = self.origin_x + math.sin(time.time() * self.speed) * self.distance
        self.delta_x = self.x - prev_x


class Player(Entity):
    def __init__(self, position):
        super().__init__(position=position)
        self.velocity_y = 0
        self.grounded = False
        self.platform = None
        self.respawn_point = Vec3(position)
        self.walk_time = 0
        self.frozen = False

        self.model_root = Entity(parent=self)
        self.build_body()

        self.collider = BoxCollider(self, center=Vec3(0, 1.05, 0),
                                    size=Vec3(0.9, 2.1, 0.9))

        self.camera_pivot = Entity(position=self.position + Vec3(0, 2, 0))
        camera.parent = self.camera_pivot
        camera.position = Vec3(0, 2.2, -7)
        camera.rotation_x = -14

    def build_body(self):
        r = self.model_root
        Entity(parent=r, model='cube', color=color.hex('#1f6fd6'),
               scale=(0.8, 0.9, 0.45), position=(0, 1.35, 0))
        Entity(parent=r, model='cube', color=color.yellow,
               scale=(0.55, 0.5, 0.55), position=(0, 2.0, 0))
        for eye_x in (-0.13, 0.13):
            Entity(parent=r, model='cube', color=color.black,
                   scale=(0.09, 0.13, 0.05), position=(eye_x, 2.03, 0.29))
        self.arm_l = Entity(parent=r, model='cube', color=color.yellow,
                            scale=(0.25, 0.85, 0.45), position=(-0.55, 1.35, 0))
        self.arm_r = Entity(parent=r, model='cube', color=color.yellow,
                            scale=(0.25, 0.85, 0.45), position=(0.55, 1.35, 0))
        self.leg_l = Entity(parent=r, model='cube', color=color.lime,
                            scale=(0.34, 0.9, 0.45), position=(-0.22, 0.45, 0))
        self.leg_r = Entity(parent=r, model='cube', color=color.lime,
                            scale=(0.34, 0.9, 0.45), position=(0.22, 0.45, 0))

    def input(self, key):
        if self.frozen:
            return
        if key == 'space' and self.grounded:
            self.velocity_y = JUMP_VELOCITY

    def hits_solid(self):
        return any(self.intersects(s) for s in solids)

    def update(self):
        if self.frozen:
            return

        dt = min(time.dt, 1 / 30)

        self.camera_pivot.rotation_y += mouse.velocity[0] * 40
        camera.rotation_x = clamp(camera.rotation_x + mouse.velocity[1] * 40, -70, 25)
        self.camera_pivot.position = self.position + Vec3(0, 2, 0)

        if isinstance(self.platform, MovingPlatform):
            self.x += self.platform.delta_x

        ax = held_keys['d'] - held_keys['a']
        az = held_keys['w'] - held_keys['s']
        moving = bool(ax or az)

        if moving:
            direction = Vec3(ax, 0, az).normalized()
            yaw = math.radians(self.camera_pivot.rotation_y)
            move_x = direction.x * math.cos(yaw) + direction.z * math.sin(yaw)
            move_z = -direction.x * math.sin(yaw) + direction.z * math.cos(yaw)

            step = SPEED * dt
            self.x += move_x * step
            if self.hits_solid():
                self.x -= move_x * step
            self.z += move_z * step
            if self.hits_solid():
                self.z -= move_z * step

            target = math.degrees(math.atan2(move_x, move_z))
            self.model_root.rotation_y = lerp_angle(self.model_root.rotation_y,
                                                    target, 10 * dt)

        swing = math.sin(self.walk_time) * 40
        if moving and self.grounded:
            self.walk_time += dt * 10
            self.arm_l.rotation_x = swing
            self.arm_r.rotation_x = -swing
            self.leg_l.rotation_x = -swing
            self.leg_r.rotation_x = swing
        else:
            for part in (self.arm_l, self.arm_r, self.leg_l, self.leg_r):
                part.rotation_x = lerp(part.rotation_x, 0, 10 * dt)

        self.velocity_y -= GRAVITY * dt
        old_y = self.y
        self.y += self.velocity_y * dt

        self.grounded = False
        self.platform = None
        player_height = 2.1
        for s in solids:
            if not self.intersects(s):
                continue
            s_top = s.y + s.scale_y / 2
            s_bottom = s.y - s.scale_y / 2
            if self.velocity_y <= 0 and old_y >= s_top - 0.01:
                self.y = s_top + 0.001
                self.velocity_y = 0
                self.grounded = True
                self.platform = s
            elif self.velocity_y > 0 and old_y + player_height <= s_bottom + 0.01:
                self.y = s_bottom - player_height
                self.velocity_y = 0
            else:
                self.y = old_y
                self.velocity_y = 0

        for block in lava_blocks:
            if self.platform is block or self.intersects(block):
                self.die()
                return

        if self.y < KILL_Y:
            self.die()

    def die(self):
        self.position = self.respawn_point
        self.velocity_y = 0


def build_level():
    platform(0, 0, 0, sx=30, sz=30, sy=1, col=color.hex('#7a9a4f'))
    platform(0, 0.2, 0, sx=4, sz=4, sy=0.2, col=color.azure)

    platform(0, 1, 8)
    coin(0, 2.2, 8)

    platform(3, 2, 12)
    coin(3, 3.2, 12)

    platform(0, 3, 16)
    checkpoint(0, 3, 16)

    platform(0, 2.8, 19, sx=3, sz=2, col=color.hex('#ff4d00'), kind='lava')
    platform(0, 4, 23)
    coin(0, 5.2, 23)

    platform(-3, 5, 27)

    platform(0, 6, 31)
    checkpoint(0, 6, 31)

    MovingPlatform(0, 6.5, 38, sx=2.5, sz=2.5, distance=3, speed=1.2)
    coin(0, 8, 38)

    platform(0, 8, 45)
    platform(3, 9, 49)
    checkpoint(3, 9, 49)

    platform(3, 8.7, 52.5, sx=3, sz=2, col=color.hex('#ff4d00'), kind='lava')
    platform(3, 10, 56)
    coin(3, 11.2, 56)

    platform(-3, 11, 60)
    platform(0, 12, 64)
    coin(0, 13.2, 64)

    win_pad = platform(0, 12.5, 69, sx=4, sz=4, col=color.gold)

    for pos in ((-9, 16, 12), (13, 20, 32), (-15, 18, 52), (11, 22, 68)):
        for offset, s in (((0, 0, 0), (6, 1.2, 3)), ((3, 0.4, 0.5), (3, 1, 2))):
            Entity(model='cube', color=color.white,
                   position=Vec3(*pos) + Vec3(*offset), scale=s)

    return win_pad


def build_ui():
    Text('WASD move  ·  Space jump  ·  Mouse look  ·  Esc quit',
         origin=(0, 0), position=(0, -0.47), scale=0.9)
    game['coin_text'] = Text('Coins: 0', origin=(-0.5, 0), position=(-0.86, 0.47), scale=1.2)
    game['time_text'] = Text('Time: 0.0s', origin=(-0.5, 0), position=(-0.86, 0.42), scale=1.2)
    game['win_text'] = Text('YOU WIN!', origin=(0, 0), position=(0, 0.08),
                            scale=4, color=color.gold, enabled=False)
    game['win_sub'] = Text('Press Esc to quit', origin=(0, 0), position=(0, -0.08),
                           scale=1.2, enabled=False)


def win():
    if game['won']:
        return
    game['won'] = True
    player.frozen = True
    mouse.locked = False
    game['win_text'].enabled = True
    game['win_sub'].enabled = True


win_pad = build_level()
build_ui()
player = Player(Vec3(0, 0.5, 0))
game['win_pad'] = win_pad


def update():
    for c in coins:
        c.rotation_y += 200 * time.dt
        c.y = c.base_y + math.sin(time.time() * 2 + c.x) * 0.1

    for pad in checkpoints:
        if not pad.activated and player.intersects(pad):
            pad.activated = True
            pad.color = color.lime
            player.respawn_point = Vec3(pad.x, pad.y + 0.6, pad.z)

    if not game['won']:
        game['time'] += time.dt
        game['time_text'].text = f"Time: {game['time']:.1f}s"

    for c in list(coins):
        if player.intersects(c):
            coins.remove(c)
            destroy(c)
            game['coins'] += 1
            game['coin_text'].text = f"Coins: {game['coins']}"

    if not game['won'] and player.intersects(game['win_pad']):
        win()


def input(key):
    if key == 'escape':
        application.quit()


if os.environ.get('BLOX_DEBUG'):
    from panda3d.core import Filename

    def _debug_report():
        base = application.base
        gsg = base.win.gsg
        print('DEBUG renderer:', gsg.getRendererName() if gsg else 'NO GSG')
        print('DEBUG GL version:', gsg.getRendererVersion() if gsg else 'NO GSG')
        print('DEBUG window active:', base.win.is_active())
        print('DEBUG window size:', base.win.getProperties().getXSize(),
              'x', base.win.getProperties().getYSize())
        out = Filename.from_os_specific(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'debug_screenshot.png'))
        print('DEBUG screenshot saved:', base.win.saveScreenshot(out), '->', out)

    invoke(_debug_report, delay=3)


if os.environ.get('BLOX_SMOKE_TEST'):
    held_keys['w'] = 1
    for _ in range(30):
        app.taskMgr.step()
    player.velocity_y = JUMP_VELOCITY
    for _ in range(250):
        app.taskMgr.step()
    print(f"SMOKE OK  pos=({player.x:.2f}, {player.y:.2f}, {player.z:.2f})  "
          f"coins={game['coins']}  t={game['time']:.1f}s")
else:
    app.run()
