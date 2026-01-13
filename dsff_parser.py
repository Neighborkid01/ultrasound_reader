"""
DSFF (Datason Storage File Format) Parser
Parses GE Healthcare ultrasound files in DSFF format.
"""

import struct
import numpy as np
from typing import Dict, List, Tuple, Optional, BinaryIO
import io


class DSFFParser:
    """Parser for DSFF (Datason Storage File Format) files."""
    
    # DSFF magic number and header constants
    DSFF_MAGIC = b'DSFF'
    HEADER_SIZE = 256
    
    def __init__(self, filepath: str):
        """
        Initialize the DSFF parser.
        
        Args:
            filepath: Path to the DSFF file
        """
        self.filepath = filepath
        self.header = {}
        self.directory = {}
        self.frames = []
        self.metadata = {}
        self._file_handle = None
        
    def parse(self) -> bool:
        """
        Parse the DSFF file and extract metadata and image data.
        
        Returns:
            True if parsing was successful, False otherwise
        """
        try:
            with open(self.filepath, 'rb') as f:
                self._file_handle = f
                
                # Read and parse the main header
                if not self._parse_header(f):
                    print("Failed to parse DSFF header")
                    return False
                
                # Parse the directory structure
                if not self._parse_directory(f):
                    print("Failed to parse DSFF directory")
                    return False
                
                # Extract image frames
                if not self._extract_frames(f):
                    print("Failed to extract image frames")
                    return False
                
                return True
                
        except Exception as e:
            print(f"Error parsing DSFF file: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self._file_handle = None
    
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
    
    def _parse_directory(self, f: BinaryIO) -> bool:
        """Parse the DSFF directory structure."""
        try:
            # The directory typically starts after the first header block
            # Look for "Directory" string or "IIII" marker
            f.seek(0)
            data = f.read(4096)  # Read a larger chunk to find directory
            
            # Look for directory marker
            dir_pos = data.find(b'Directory')
            if dir_pos != -1:
                print(f"Found directory marker at offset: {dir_pos}")
                self.directory['offset'] = dir_pos
            
            # Look for "IIII" marker which often indicates image data
            iiii_pos = data.find(b'IIII')
            if iiii_pos != -1:
                print(f"Found IIII marker at offset: {iiii_pos}")
                self.directory['iiii_offset'] = iiii_pos
            
            return True
            
        except Exception as e:
            print(f"Error parsing directory: {e}")
            return False
    
    def _extract_frames(self, f: BinaryIO) -> bool:
        """Extract ultrasound image frames from the file."""
        try:
            # Read the entire file for analysis
            f.seek(0)
            file_size = f.seek(0, 2)  # Seek to end to get size
            f.seek(0)
            
            print(f"File size: {file_size} bytes")
            
            # DSFF files often have multiple "IIII" markers indicating image data blocks
            # Let's search for these markers
            chunk_size = 1024 * 1024  # Read 1MB at a time
            f.seek(0)
            
            image_blocks = []
            position = 0
            
            while position < file_size:
                f.seek(position)
                chunk = f.read(min(chunk_size, file_size - position))
                
                # Look for "IIII" markers
                offset = 0
                while True:
                    idx = chunk.find(b'IIII', offset)
                    if idx == -1:
                        break
                    
                    abs_pos = position + idx
                    image_blocks.append(abs_pos)
                    print(f"Found image block at offset: {abs_pos}")
                    offset = idx + 4
                
                position += chunk_size
            
            # Try to extract image data from each block
            for block_pos in image_blocks:
                frame = self._extract_frame_at_position(f, block_pos)
                if frame is not None:
                    self.frames.append(frame)
            
            print(f"Extracted {len(self.frames)} frames")
            
            # If no frames found using IIII markers, try alternative methods
            if len(self.frames) == 0:
                print("Attempting alternative extraction method...")
                self._extract_frames_alternative(f)
            
            return len(self.frames) > 0
            
        except Exception as e:
            print(f"Error extracting frames: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _extract_frame_at_position(self, f: BinaryIO, position: int) -> Optional[Dict]:
        """
        Extract a single frame at the given position.
        
        Args:
            f: File handle
            position: Position in file where frame data starts
            
        Returns:
            Dictionary containing frame data and metadata, or None if extraction failed
        """
        try:
            f.seek(position)
            
            # Read header information after IIII marker
            header = f.read(64)
            
            # Try to determine image dimensions
            # Common ultrasound resolutions
            possible_dimensions = [
                (640, 480), (800, 600), (1024, 768),
                (512, 512), (480, 640), (600, 800),
                (768, 1024), (424, 600), (636, 434)
            ]
            
            # Read potential dimension values from header
            # DSFF often stores dimensions as little-endian integers
            if len(header) >= 12:
                width1 = struct.unpack('<H', header[4:6])[0]
                height1 = struct.unpack('<H', header[6:8])[0]
                
                # Check if these seem reasonable
                if 100 < width1 < 2000 and 100 < height1 < 2000:
                    possible_dimensions.insert(0, (width1, height1))
                    print(f"Found potential dimensions in header: {width1}x{height1}")
            
            # Try each dimension
            for width, height in possible_dimensions:
                try:
                    # Calculate expected data size
                    expected_size = width * height
                    
                    # Try different offsets from the IIII marker
                    for offset in [16, 24, 32, 48, 64, 128, 256]:
                        f.seek(position + offset)
                        
                        # Read image data
                        raw_data = f.read(expected_size)
                        
                        if len(raw_data) == expected_size:
                            # Convert to numpy array
                            img_array = np.frombuffer(raw_data, dtype=np.uint8)
                            img_array = img_array.reshape((height, width))
                            
                            # Check if this looks like valid image data
                            # Valid ultrasound images typically have reasonable variance
                            variance = np.var(img_array)
                            mean = np.mean(img_array)
                            
                            if variance > 100 and 10 < mean < 245:
                                print(f"Successfully extracted frame: {width}x{height}, variance={variance:.2f}, mean={mean:.2f}")
                                return {
                                    'data': img_array,
                                    'width': width,
                                    'height': height,
                                    'position': position,
                                    'offset': offset
                                }
                
                except Exception as e:
                    continue
            
            return None
            
        except Exception as e:
            print(f"Error extracting frame at position {position}: {e}")
            return None
    
    def _extract_frames_alternative(self, f: BinaryIO) -> bool:
        """Alternative method to extract frames when standard method fails."""
        try:
            # Skip the header and try to find image data
            f.seek(512)  # Skip initial headers
            
            # Common ultrasound dimensions
            dimensions = [
                (640, 480), (800, 600), (636, 434),
                (424, 600), (512, 512), (480, 640)
            ]
            
            file_size = f.seek(0, 2)
            f.seek(512)
            
            # Try to extract data assuming it's raw image data
            for width, height in dimensions:
                expected_size = width * height
                
                # Check if file size is compatible
                if file_size - 512 >= expected_size:
                    f.seek(512)
                    raw_data = f.read(expected_size)
                    
                    if len(raw_data) == expected_size:
                        img_array = np.frombuffer(raw_data, dtype=np.uint8)
                        img_array = img_array.reshape((height, width))
                        
                        variance = np.var(img_array)
                        mean = np.mean(img_array)
                        
                        if variance > 100 and 10 < mean < 245:
                            print(f"Alternative extraction successful: {width}x{height}")
                            self.frames.append({
                                'data': img_array,
                                'width': width,
                                'height': height,
                                'position': 512,
                                'offset': 0
                            })
                            return True
            
            return False
            
        except Exception as e:
            print(f"Error in alternative extraction: {e}")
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
                'offset': self.frames[index]['offset']
            }
        return None