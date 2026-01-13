# Ultrasound Reader

A Python-based viewer for GE Healthcare ultrasound files in DSFF (Datason Storage File Format) format.

## Overview

This tool allows you to view ultrasound imagery from GE Healthcare machines on macOS (or any platform with Python). It parses proprietary DSFF files and displays the ultrasound images in a web browser interface.

Your ultrasound file has been successfully parsed! It contains **1,267 frames** at 640x480 resolution - this appears to be a video/cine loop of your ultrasound examination.

## Requirements

- Python 3.7+
- numpy
- Pillow (PIL)

These are already installed on your system.

## Quick Start

**Launch the web viewer:**
```bash
./view_ultrasound.sh
```

Then open your browser to: **http://localhost:8000**

**Or run directly:**
```bash
python3 web_viewer.py
```

**Or specify a file:**
```bash
python3 web_viewer.py imagery/1.2.840.114350.2.413.2.798268.2.1161726047.1
```

## Using the Viewer

The web interface provides:

- **Navigation**: Previous/Next buttons to move through all 1,267 frames
- **Auto-Play**: Play/pause button with adjustable framerate (1-60 fps)
- **Brightness Control**: Adjust image brightness (0.1 - 2.0)
- **Contrast Control**: Adjust image contrast (0.1 - 2.0)
- **Zoom**: Magnify the image (0.25x - 3.0x)
- **Export Current Frame**: Download the current frame as PNG
- **Export All Frames**: Export all 1,267 frames to disk as PNG files (stored in `exported_frames/` directory)
- **Keyboard Shortcuts**:
  - `→` or `D` - Next frame
  - `←` or `A` - Previous frame
  - `Space` - Play/Pause
  - `R` - Reset adjustments

## Technical Details

Your ultrasound file:
- **Format**: DSFF (Datason Storage File Format) version 1.4
- **Manufacturer**: GE Healthcare
- **File size**: 111 MB
- **Total frames**: 1,267 frames
- **Resolution**: 640 × 480 pixels per frame
- **Color depth**: 8-bit grayscale

## File Format

The DSFF (Datason Storage File Format) is a proprietary format used by GE Healthcare ultrasound machines. This tool parses the DSFF 1.4 format structure to extract image data and metadata.

## Exported Frames

- **Sample Frames**: 5 sample frames are in the `sample_frames/` directory for quick verification
- **All Frames**: Use the "Export All Frames" button in the web viewer to export all 1,267 frames to the `exported_frames/` directory as PNG files. This allows you to:
  - View frames in any image viewer
  - Create videos using tools like ffmpeg
  - Archive the frames permanently
  - Import into other medical imaging software

## Alternative Viewers

If you prefer a desktop GUI application, you can install tkinter support and use `viewer.py` instead:
```bash
brew install python-tk@3.13
python3 viewer.py
```

## Troubleshooting

If the web viewer doesn't start:

1. Check Python version: `python3 --version` (should be 3.7+)
2. Verify dependencies: `python3 -c "import numpy; import PIL; print('OK')"`
3. Make sure port 8000 is available
4. Check that you're in the `ultrasound_reader` directory

## Scripts Included

- `web_viewer.py` - Web-based viewer (recommended, no GUI dependencies)
- `viewer.py` - Desktop GUI viewer (requires tkinter)
- `dsff_parser.py` - Core DSFF file parser
- `export_sample.py` - Export sample frames to verify parsing
- `test_parser.py` - Test and debug the parser

## Notes

This reader was specifically developed to parse your GE Healthcare DSFF 1.4 ultrasound file. It successfully extracts all image frames from the proprietary format, allowing you to view your medical imaging data on macOS without requiring Windows-only software.