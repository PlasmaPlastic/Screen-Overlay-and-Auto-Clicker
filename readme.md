# Screen Cover & Auto-Clicker

<p align="center">
  <img src="./Screenshot%202026-12-04%20202545.png" alt="Main Toolbar" width="500">
</p>

A Windows desktop application made with Python and PyQt6. It lets you place shapes and highlighters over your screen, add text to them, and set up automated mouse clicks at specific positions.

## Features

### 1. Screen Covers
<p align="center">
  <img src="./Screenshot%202026-12-04%20202550.png" alt="Screen Covers Menu" width="600">
</p>

- Add rectangles, rounded rectangles, ellipses, triangles, diamonds, stars, and speech bubbles.
- Draw and place translucent highlighter bars in different colors.
- Choose custom colors or use the eyedropper to pick a color from the screen.
- Add text inside shapes.
- Move, resize, duplicate, and delete shapes.
- Lock covers so clicks pass through them.
- Hide or show all covers at once.

### 2. Auto-Clicker
<p align="center">
  <img src="./Screenshot%202026-12-04%20202601.png" alt="Auto-Clicker Menu" width="500">
</p>

- Place multiple click points anywhere on the screen.
- Run clicks sequentially or at the same time.
- Set left click, right click, or double click for each point.
- Adjust click intervals, hold duration, and click count.
- Add random variation to click intervals.
- Use global hotkeys to start or stop clicking.
- Press `ESC` to stop immediately.

### 3. Presets
- Save and load shapes, positions, colors, text, click points, and timing settings using JSON files.

## Requirements

- Windows 10 / 11
- Python 3.9+

## Installation

```bash
pip install PyQt6
