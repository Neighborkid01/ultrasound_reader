# Ultrasound Viewer

Web-based viewer for GE Healthcare DSFF ultrasound files.

## Quick Start

```bash
python3 web_viewer.py
```

Then open your browser to: **http://localhost:8000**

## What You Need

- Python 3.7+
- numpy
- Pillow

## Your File

- **Format**: DSFF 1.4 (GE Healthcare)
- **Frames**: 578 JPEG-compressed frames
- **Resolution**: 1024 × 768 pixels

## Controls

- Previous/Next buttons or arrow keys
- Play/Pause (Space bar)
- Adjustable framerate (1-60 fps)
- Brightness/Contrast/Zoom sliders
- Export current frame
- Export all frames to disk

Press Ctrl+C to stop the server.