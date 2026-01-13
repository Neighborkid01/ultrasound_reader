#!/usr/bin/env python3
"""
Export Sample Frame Script
Exports a few sample frames from the ultrasound file to verify parsing works correctly.
"""

import os
import sys
from dsff_parser import DSFFParser
from PIL import Image


def main():
    """Export sample frames from the ultrasound file."""
    
    # Find the DSFF file
    imagery_dir = os.path.join(os.path.dirname(__file__), "imagery")
    
    if not os.path.exists(imagery_dir):
        print(f"Error: imagery directory not found at {imagery_dir}")
        return 1
    
    # Find the main file (without .dts extension)
    dsff_file = None
    for f in os.listdir(imagery_dir):
        if not f.endswith('.dts') and not f.startswith('.'):
            dsff_file = os.path.join(imagery_dir, f)
            break
    
    if not dsff_file:
        print("Error: No DSFF file found in imagery directory")
        return 1
    
    print(f"Loading file: {dsff_file}")
    print("=" * 60)
    
    # Create parser and parse the file
    parser = DSFFParser(dsff_file)
    
    print("Parsing file...")
    if not parser.parse():
        print("Error: Failed to parse file")
        return 1
    
    frame_count = parser.get_frame_count()
    print(f"Successfully parsed {frame_count} frames\n")
    
    # Create output directory for samples
    output_dir = os.path.join(os.path.dirname(__file__), "sample_frames")
    os.makedirs(output_dir, exist_ok=True)
    
    # Export a few sample frames
    # First frame, middle frame, last frame, and a few in between
    sample_indices = [
        0,  # First frame
        frame_count // 4,  # 25% through
        frame_count // 2,  # Middle frame
        3 * frame_count // 4,  # 75% through
        frame_count - 1  # Last frame
    ]
    
    print("Exporting sample frames:")
    print("-" * 60)
    
    for idx in sample_indices:
        if idx >= frame_count:
            continue
        
        frame_data = parser.get_frame(idx)
        
        if frame_data is None:
            print(f"Warning: Could not load frame {idx}")
            continue
        
        # Convert to PIL Image
        img = Image.fromarray(frame_data)
        
        # Save as PNG
        output_path = os.path.join(output_dir, f"frame_{idx:04d}.png")
        img.save(output_path)
        
        print(f"✓ Exported frame {idx + 1}/{frame_count} → {os.path.basename(output_path)}")
    
    print("-" * 60)
    print(f"\nSample frames saved to: {output_dir}")
    print("\nYou can now:")
    print("1. Open these PNG files in any image viewer to verify the extraction")
    print("2. Run the GUI viewer: python3 viewer.py")
    print("3. Run the launch script: ./view_ultrasound.sh")
    print("\n" + "=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())