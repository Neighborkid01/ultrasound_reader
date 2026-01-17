#!/usr/bin/env python3
"""
Web-based Ultrasound Viewer
Serves ultrasound images through a web browser interface
"""

import os
import io
import base64
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
from dsff_parser import DSFFParser
from PIL import Image, ImageEnhance

# Global parser instance
parser = None
current_file = None

def load_html_template():
    """Load HTML template from index.html file."""
    html_path = os.path.join(os.path.dirname(__file__), 'index.html')
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    return None

class UltrasoundHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the ultrasound viewer."""

    def log_message(self, format, *args):
        """Suppress default logging."""
        pass

    def do_GET(self):
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == '/':
            html_content = load_html_template()
            if html_content:
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(html_content.encode('utf-8'))
            else:
                self.send_error(404, 'index.html not found')

        elif path == '/api/info':
            self.send_json({
                'frame_count': parser.get_frame_count() if parser else 0,
                'width': parser.frames[0]['width'] if parser and parser.frames else 0,
                'height': parser.frames[0]['height'] if parser and parser.frames else 0,
                'filename': os.path.basename(current_file) if current_file else 'Unknown'
            })

        elif path == '/api/frame':
            index = int(query.get('index', [0])[0])
            frame_data = parser.get_frame(index)

            if frame_data is not None:
                img = Image.fromarray(frame_data)

                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=95)
                img_base64 = base64.b64encode(buffer.getvalue()).decode()

                self.send_json({
                    'success': True,
                    'image': img_base64,
                    'format': 'jpeg'
                })
            else:
                self.send_json({
                    'success': False,
                    'error': 'Frame not found'
                })

        elif path == '/api/export':
            index = int(query.get('index', [0])[0])

            jpeg_data = parser.get_frame_jpeg(index)
            if jpeg_data is not None:
                self.send_response(200)
                self.send_header('Content-type', 'image/jpeg')
                self.send_header('Content-Disposition', f'attachment; filename="ultrasound_frame_{index:04d}.jpg"')
                self.end_headers()
                self.wfile.write(jpeg_data)
                return

            self.send_error(404, 'Frame not found')

        elif path == '/api/export_all':
            try:
                output_dir = os.path.join(os.path.dirname(current_file), "exported_frames")
                os.makedirs(output_dir, exist_ok=True)

                frame_count = parser.get_frame_count()

                for idx in range(frame_count):
                    jpeg_data = parser.get_frame_jpeg(idx)
                    if jpeg_data is not None:
                        output_path = os.path.join(output_dir, f"frame_{idx:04d}.jpg")
                        with open(output_path, 'wb') as f:
                            f.write(jpeg_data)

                self.send_json({
                    'success': True,
                    'frame_count': frame_count,
                    'output_dir': output_dir
                })
            except Exception as e:
                self.send_json({
                    'success': False,
                    'error': str(e)
                })

        else:
            self.send_error(404, 'Not found')

    def send_json(self, data):
        """Send JSON response."""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


def main():
    """Main entry point."""
    global parser, current_file

    import sys

    # Find the DSFF file
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        # Look for file in imagery directory
        imagery_dir = os.path.join(os.path.dirname(__file__), "imagery")
        if os.path.exists(imagery_dir):
            files = [f for f in os.listdir(imagery_dir)
                    if not f.endswith('.dts') and not f.startswith('.')
                    and os.path.isfile(os.path.join(imagery_dir, f))]
            if files:
                filepath = os.path.join(imagery_dir, files[0])
            else:
                print("Error: No DSFF file found in imagery directory")
                return 1
        else:
            print("Error: No file specified and imagery directory not found")
            print("Usage: python3 web_viewer.py [filepath]")
            return 1

    if not os.path.exists(filepath):
        print(f"Error: File not found: {filepath}")
        return 1

    current_file = filepath
    print(f"Loading ultrasound file: {filepath}")
    print("=" * 60)

    # Parse the file
    parser = DSFFParser(filepath)
    print("Parsing file... (this may take a moment)")

    if not parser.parse():
        print("Error: Failed to parse DSFF file")
        return 1

    frame_count = parser.get_frame_count()
    print(f"✓ Successfully loaded {frame_count} frames")
    print("=" * 60)

    # Start web server
    port = 8000
    server = HTTPServer(('localhost', port), UltrasoundHandler)

    print(f"\n🌐 Ultrasound Viewer is running!")
    print(f"\n   Open your browser and visit:")
    print(f"   → http://localhost:{port}")
    print(f"\nPress Ctrl+C to stop the server\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        server.shutdown()
        return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
