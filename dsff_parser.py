"""
DSFF (Datason Storage File Format) Parser
Parses GE Healthcare ultrasound files in DSFF format and extracts JPEG frames.
"""

import struct
import numpy as np
from typing import Dict, List, Tuple, Optional, BinaryIO
from PIL import Image
import io

class DSFFParser:
    """Parser for DSFF (Datason Storage File Format) files."""

    # DSFF magic number and header constants
    DSFF_MAGIC = b'DSFF'
    HEADER_SIZE = 256
    JPEG_SOI = b'\xff\xd8\xff'  # JPEG Start of Image
    JPEG_EOI = b'\xff\xd9'      # JPEG End of Image

    def __init__(self, filepath: str):
        """
        Initialize the DSFF parser.

        Args:
            filepath: Path to the DSFF file
        """
        self.filepath = filepath
        self.header = {}
        self.frames = []
        self.metadata = {}

    def parse(self) -> bool:
        """
        Parse the DSFF file and extract JPEG frames.

        Returns:
            True if parsing was successful, False otherwise
        """
        try:
            with open(self.filepath, 'rb') as f:
                # Read and parse the main header
                if not self._parse_header(f):
                    print("Failed to parse DSFF header")
                    return False

                # Extract JPEG frames
                if not self._extract_jpeg_frames(f):
                    print("Failed to extract frames")
                    return False

                return True

        except Exception as e:
            print(f"Error parsing DSFF file: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _parse_header(self, f: BinaryIO) -> bool:
        """Parse the DSFF file header."""
        try:
            # Read the first header block
            f.seek(0)
            header_data = f.read(self.HEADER_SIZE)

            if len(header_data) < self.HEADER_SIZE:
                return False

            # Check magic number
            if header_data[:4] != self.DSFF_MAGIC:
                print(f"Invalid magic number: {header_data[:4]}")
                return False

            # Parse version (e.g., "1.4")
            version_end = header_data[4:12].find(b'\x00')
            if version_end == -1:
                version_end = 8
            self.header['version'] = header_data[4:4+version_end].decode('ascii', errors='ignore')

            # Parse UID
            uid_start = 12
            uid_end = header_data[uid_start:].find(b'\x00')
            if uid_end == -1:
                uid_end = 64
            self.header['uid'] = header_data[uid_start:uid_start+uid_end].decode('ascii', errors='ignore')

            print(f"DSFF Version: {self.header['version']}")
            print(f"UID: {self.header['uid']}")

            return True

        except Exception as e:
            print(f"Error parsing header: {e}")
            return False

    def _extract_jpeg_frames(self, f: BinaryIO) -> bool:
        """Extract JPEG-compressed ultrasound frames from the file."""
        try:
            # Read the entire file
            f.seek(0)
            file_data = f.read()
            file_size = len(file_data)

            print(f"File size: {file_size} bytes")
            print("Searching for JPEG frames...")

            # Find all JPEG Start of Image markers
            jpeg_positions = []
            pos = 0
            while True:
                idx = file_data.find(self.JPEG_SOI, pos)
                if idx == -1:
                    break
                jpeg_positions.append(idx)
                pos = idx + 1

            print(f"Found {len(jpeg_positions)} JPEG markers")

            if len(jpeg_positions) == 0:
                print("No JPEG frames found in file")
                return False

            # Extract each JPEG frame
            for i, start_pos in enumerate(jpeg_positions):
                # Find the end of this JPEG (EOI marker)
                end_pos = file_data.find(self.JPEG_EOI, start_pos)

                if end_pos == -1:
                    # No EOI found, skip this frame
                    continue

                # Extract JPEG data (include the EOI marker)
                jpeg_data = file_data[start_pos:end_pos + 2]

                # Validate and decode JPEG
                try:
                    img = Image.open(io.BytesIO(jpeg_data))
                    img_array = np.array(img)

                    # Store frame information
                    self.frames.append({
                        'data': img_array,
                        'width': img_array.shape[1] if len(img_array.shape) > 1 else 0,
                        'height': img_array.shape[0],
                        'position': start_pos,
                        'jpeg_size': len(jpeg_data),
                        'jpeg_data': jpeg_data  # Store original JPEG for export
                    })

                    if (i + 1) % 100 == 0:
                        print(f"Extracted {i + 1} frames...")

                except Exception as e:
                    # Failed to decode this JPEG, skip it
                    continue

            print(f"Successfully extracted {len(self.frames)} frames")

            if len(self.frames) > 0:
                first_frame = self.frames[0]
                print(f"Frame dimensions: {first_frame['width']}x{first_frame['height']}")

            return len(self.frames) > 0

        except Exception as e:
            print(f"Error extracting JPEG frames: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_frame(self, index: int = 0) -> Optional[np.ndarray]:
        """
        Get a specific frame by index.

        Args:
            index: Frame index (default: 0)

        Returns:
            Numpy array containing the image data, or None if frame doesn't exist
        """
        if 0 <= index < len(self.frames):
            return self.frames[index]['data']
        return None

    def get_frame_jpeg(self, index: int = 0) -> Optional[bytes]:
        """
        Get the original JPEG data for a specific frame.

        Args:
            index: Frame index (default: 0)

        Returns:
            JPEG data as bytes, or None if frame doesn't exist
        """
        if 0 <= index < len(self.frames):
            return self.frames[index].get('jpeg_data')
        return None

    def get_frame_count(self) -> int:
        """Get the number of frames extracted from the file."""
        return len(self.frames)

    def get_frame_info(self, index: int = 0) -> Optional[Dict]:
        """
        Get metadata for a specific frame.

        Args:
            index: Frame index (default: 0)

        Returns:
            Dictionary containing frame metadata
        """
        if 0 <= index < len(self.frames):
            return {
                'width': self.frames[index]['width'],
                'height': self.frames[index]['height'],
                'position': self.frames[index]['position'],
                'jpeg_size': self.frames[index]['jpeg_size']
            }
        return None
