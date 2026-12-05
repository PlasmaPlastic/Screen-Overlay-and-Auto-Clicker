# Screen Cover & Auto-Clicker

A lightweight, always-on-top Windows desktop utility built with **PyQt6** and native **Windows API (`ctypes`)**. It combines customizable **Screen Cover Shapes & Highlighters** (ideal for studying, presentations, screen sharing, and privacy) with a precision **Multi-Point Auto-Clicker**.

---

## ✨ Key Features

### 1. Screen Cover Shapes & Highlighters (`■ Shapes`)
- **Multiple Shape Styles:** Create Rectangle, Rounded Rectangle, Ellipse, Triangle, Diamond, Star, and Speech Bubble overlays.
- **Translucent Highlighters (`🖍️ Highlighter`):** One-click translucent highlighter bars in Yellow, Pink, Green, Blue, Purple, or custom colors for reading and studying on screen.
- **Custom Colors & Screen Eyedropper (`✎`):** Pick any color with alpha transparency or sample a pixel color directly from anywhere on your screen to seamlessly blend covers into any background.
- **On-Shape Text Annotations:** Double-click any shape (or right-click → *Add / Edit Text*) to type notes directly inside the cover with customizable font size and text color.
- **Click-Through Lock Mode (`🔒 Locked`):** Lock all covers in place so mouse clicks pass right through them to underlying windows.
- **Quick Visibility Toggle (`👁️ Hide All`):** Instantly hide or restore all covers with a single click.
- **Easy Manipulation:** Drag to move, drag 8-point handles to resize, press `Ctrl+D` to duplicate, `Delete` to remove, or double-click outside to deselect.

### 2. Multi-Point Auto-Clicker (`⚡ AutoClick`)
- **Visual Target Markers:** Place numbered, draggable circular markers (`1`, `2`, `3`...) anywhere on your screen.
- **Two Execution Modes:**
  - **Sequential (`1 → 2 → 3`):** Clicks each point in order with configurable delays.
  - **Synchronized (Simultaneous):** Fires all placed points together per cycle.
- **Per-Point Customization (Right-Click Marker → `⚙️ Edit`):**
  - Choose **Left Click**, **Right Click** (`R`), or **Double Click** (`D`) per point.
  - Override global timing with custom **Hold Duration**, **Interval Delay**, and **Click Count** per point (marked with `*`).
- **Human-Like Random Jitter (`± ms`):** Add random variance to click intervals.
- **Global Hotkeys & Emergency Stop:** Start/Stop anytime using customizable function keys (`F1`–`F12`, default `F6`) or immediately halt execution with **`ESC`**.
- **DPI-Aware Accuracy:** Automatically adapts to Windows display scaling (`100%`, `125%`, `150%`, etc.) for exact pixel-level clicks.

### 3. Preset Save & Load (`💾 Presets`)
- Export and import your entire workspace (all shapes, positions, colors, text, auto-click coordinates, and timing settings) as a `.json` preset file.

---

## 🛠️ Requirements & Installation

- **OS:** Windows 10 / 11 (uses `user32.dll` / `shcore.dll` for click-through overlays, global hotkeys, and hardware-level mouse input)
- **Python:** Python 3.9+

### Install Dependencies
```bash
pip install PyQt6

