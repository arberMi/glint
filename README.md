<h1 align="center"><img src="docs/title.gif" alt="glint" width="900"></h1>

Animated ASCII art for your terminal, and for your desktop. Every scene is drawn
live with plain characters and color, and fits itself to whatever size your
window is.

| | |
|---|---|
| ![A sailing ship in heavy seas](docs/boat.gif) | ![A ruin being rebuilt into a castle](docs/castle.gif) |
| `glint show boat` | `glint show castle` |
| ![A spinning steel ball between two hands](docs/spin.gif) | ![A BMW E30 M3 poster drawing itself](docs/bmw.gif) |
| `glint show spin` | `glint show bmw` |
| ![A towering cloud in evening light](docs/cloud.gif) | ![An ink plum tree growing and blooming](docs/blossom.gif) |
| `glint show cloud` | `glint show blossom` |
| ![A black cat watching a firefly](docs/cat.gif) | ![An ink dragon flying as the background changes](docs/dragon.gif) |
| `glint show cat` | `glint show dragon` |
| ![Koi gathering in a lily pond](docs/koi.gif) | |
| `glint show koi` | |

## Install

```sh
git clone https://github.com/arberMi/glint
cd glint
mkdir -p ~/.local/bin
ln -s "$PWD/glint" ~/.local/bin/glint
```

Make sure `~/.local/bin` is on your `PATH`. The link points at the folder, so
keep the folder where it is.

| For | You need |
|---|---|
| Playing scenes | Linux, a recent Python 3 (made on 3.14) and a truecolor terminal |
| Live wallpaper | [kitty](https://sw.kovidgoyal.net/kitty/), and a Wayland compositor with layer-shell |
| Recording | ffmpeg and Pillow |

There is nothing to install from pip just to play scenes. Live wallpaper has
been tested on Hyprland.

## Use

```sh
glint                           # the title, live: point at its letters
glint list                      # what is there
glint show castle               # play a scene; q or Ctrl+C quits
glint show castle --speed 3     # three times as fast
glint show boat --match         # in your wallpaper's colors
```

Bigger windows show much more detail. Go fullscreen, or make the font smaller.

In [foot](https://codeberg.org/dnkl/foot), scenes open in a window of their own
without padding, so the picture reaches the edges. Add `--here` to stay in the
window you are in.

### Play with the mouse

Four scenes notice your mouse, in a terminal and as a live wallpaper:

- `dragon` flies to it. Click, and the next background floods in from there:
  paper, sunrise, moonlight, bamboo and waves.
- `koi` swim to it and circle there. Click to startle them and change the pond:
  lilies, autumn, night, shallows and ink.
- `title` is the big GLINT above. The letter under the mouse fills with color,
  and goes back to steel when you move on.
- `cat` watches a firefly that follows it. Click to repaint the wall.

Leave the mouse alone for a while and the dragon goes back to rest, the
koi drift apart, and the firefly flies off by itself.

As a wallpaper, clicks count where the desktop is showing. On Hyprland, scenes
follow the mouse over your windows too.

### Live wallpaper

```sh
glint wallpaper boat --match
glint wallpaper stop
```

It covers your normal wallpaper without changing it. On Hyprland it pauses while
a window is fullscreen, and on battery it draws at half speed.

- `--fps 5` makes it lighter (the default is 10); `--fps 20` makes `dragon` and `koi` smoother
- `--font-size 8` adds detail, and work (the default is 11)
- `--output eDP-1` picks one monitor (the default is all of them)
- `glint wallpaper castle --speed 0.03` builds the castle over about 45 minutes

### Match your wallpaper's colors

Add `--match` to `show`, `wallpaper` or `record`. A running scene follows along
when the colors change. glint reads the most recently written of:

- `~/.config/quickshell/colors.json`
- `~/.cache/wal/colors.json` (pywal)
- `~/.local/state/caelestia/scheme.json`

If yours are somewhere else, have your tool write `~/.config/glint/colors.json`,
which always wins. For [matugen](https://github.com/InioX/matugen), save this as
`~/.config/matugen/templates/glint.json`:

```json
{
  "primary": "{{colors.primary.default.hex}}",
  "secondary": "{{colors.secondary.default.hex}}",
  "tertiary": "{{colors.tertiary.default.hex}}",
  "background": "{{colors.background.default.hex}}",
  "foreground": "{{colors.on_surface.default.hex}}"
}
```

and add this to `~/.config/matugen/config.toml`:

```toml
[templates.glint]
input_path = "~/.config/matugen/templates/glint.json"
output_path = "~/.config/glint/colors.json"
```

### Record

```sh
glint record castle                          # glint-castle.mp4
glint record spin -o spin.gif --seconds 6    # GIFs get big quickly
glint record boat --size 160x48 --match
```

## Make your own scene

A scene is one Python file in `scenes/`. The file name is the scene's name, and
there is nothing to register. Save this as `scenes/rain.py`:

```python
"""Rain falling past the moon."""
import math
import random

from engine import mix

ABOUT = "rain falling past the moon"


class Scene:
    def __init__(self, w, h):
        """Called once for each window size. Do the slow work here."""
        self.w, self.h = w, h
        rng = random.Random(1)  # a fixed seed: the same rain every time
        self.drops = [(rng.randrange(w), rng.random() * h, rng.uniform(12, 30))
                      for _ in range(w * h // 25)]
        self.sky = [mix((8, 12, 30), (40, 52, 84), y / h) for y in range(h)]

    def draw(self, canvas, t):
        """Called for every frame. t is the time in seconds."""
        for y in range(self.h):
            for x in range(self.w):
                # cells are twice as tall as they are wide, so count rows double
                far = math.hypot(x - self.w * .7, (y - self.h * .3) * 2)
                glow = max(0, 1 - far / (self.h * .9))
                color = mix(self.sky[y], (240, 236, 205), 1 if far < self.h * .22 else glow * .4)
                canvas.put(x, y, " ", color, color)
        for x, start, speed in self.drops:
            y = int(start + t * speed) % self.h
            canvas.put(x, y, "|" if speed > 20 else ":", (150, 180, 230))
```

Then run it:

```sh
glint show rain
```

It already works with `wallpaper`, `record` and `--match` too.

### The rules

- `ABOUT` is the line `glint list` shows.
- `Scene(w, h)` gets the size in characters. When the window is resized, a new
  one is made, so work out your layout from `w` and `h`.
- `draw(canvas, t)` paints the whole picture for time `t`. The canvas still holds
  the last frame, so cover all of it. Work everything out from `t` instead of
  counting frames, and speed, recording and pausing will just work.
- `canvas.put(x, y, char, color, background)` draws one character. Colors are
  `(red, green, blue)` from 0 to 255. Leave out the background to keep the one
  already there. Drawing outside the canvas is fine; it is ignored.
- `point(x, y)` and `click(x, y)` are optional. Add them to `Scene` to hear when
  the mouse moves or its left button is pressed, in characters. They are called
  between frames.
- `RECORD = (seconds, speed)` is optional, and sets what `glint record` does by
  default.

### Tools in `engine.py`

| | |
|---|---|
| `mix(a, b, k)`, `scale(color, k)` | blend two colors; make one brighter or darker |
| `smooth(k)` | ease from 0 to 1 instead of moving in a straight line |
| `line_cells(x0, y0, x1, y1)` | the cells of a line, with characters that follow its slope |
| `Mask(w, h)` | fill polygons at 2x4 dots per character, for clean curved shapes |
| `GLYPH_FOR_MASK[bits]` | the character that best fits a partly filled cell |
| `two_tone(colors)` | fit eight dots of color into one character, for fine detail |
| `Spread(w, h, cells)` | let a new background flow over the old one from a point |
| `paint_rows(at, w, h)` | paint a detailed background from a function that colors each dot |
| `brush`, `fill`, `settle` | draw loose strokes and shapes in dots, then put them on the canvas |
| `NOISE`, `cloud(x, y, period)` | repeatable randomness; soft cloudy patches |

### Tips

- **Look at a still first.** Colors and shapes are easier to judge in a frame of
  `glint record rain --seconds 1` than in motion.
- **Start with big shapes, then shade them.** Light from one side does more than
  extra detail.
- **Trace a picture.** Put a grid over it, read off the corners, and type them in
  as polygons. The ship, the hands and the car were all made this way.
- **Keep it fast.** Work out anything that doesn't move in `__init__`. At 20
  frames a second you have 50 ms for each frame.
- **Try small and huge windows**, like 80x24 and 220x60.

Good ones to read: `boat.py` for polygons and layers, `castle.py` for things that
change over time, `spin.py` for 3D, `bmw.py` for a layout that adapts,
and `dragon.py` and `koi.py` for ones that react to the mouse.

## Credits

All reference pictures are from Pinterest. The scenes were drawn in code after
them. If one is yours, please get in touch so it can be credited.

`cat` is based on a drawing signed SERAMARS.

`bmw` is fan art. BMW, the BMW logo and M are trademarks of BMW AG, which has
nothing to do with this project.

## License

The code is under the [MIT license](LICENSE): use it, change it and share it, as
long as you keep the license notice. It does not cover BMW's trademarks or the
original artwork the scenes were based on.
