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

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Ultrasound Viewer</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: #1a1a1a;
            color: #ffffff;
            display: flex;
            height: 100vh;
            overflow: hidden;
        }
        .sidebar {
            width: 280px;
            background: #2a2a2a;
            padding: 20px;
            overflow-y: auto;
            border-right: 1px solid #444;
        }
        .main-content {
            flex: 1;
            display: flex;
            flex-direction: column;
            background: #000000;
        }
        .header {
            background: #2a2a2a;
            padding: 15px 20px;
            border-bottom: 1px solid #444;
        }
        .image-container {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: auto;
            padding: 20px;
        }
        #ultrasound-image {
            max-width: 100%;
            max-height: 100%;
            image-rendering: -webkit-optimize-contrast;
            image-rendering: crisp-edges;
        }
        .controls {
            background: #2a2a2a;
            padding: 20px;
            border-top: 1px solid #444;
        }
        .control-group {
            margin-bottom: 20px;
        }
        .control-group:last-child {
            margin-bottom: 0;
        }
        .control-label {
            display: block;
            margin-bottom: 8px;
            font-size: 13px;
            color: #aaa;
            font-weight: 500;
        }
        input[type="range"] {
            width: 100%;
            height: 6px;
            background: #444;
            outline: none;
            border-radius: 3px;
            -webkit-appearance: none;
        }
        input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 16px;
            height: 16px;
            background: #007AFF;
            cursor: pointer;
            border-radius: 50%;
        }
        input[type="range"]::-moz-range-thumb {
            width: 16px;
            height: 16px;
            background: #007AFF;
            cursor: pointer;
            border-radius: 50%;
            border: none;
        }
        .slider-value {
            display: inline-block;
            margin-left: 10px;
            color: #fff;
            font-weight: 600;
            min-width: 40px;
        }
        button {
            background: #007AFF;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 500;
            transition: background 0.2s;
        }
        button:hover {
            background: #0051D5;
        }
        button:disabled {
            background: #444;
            cursor: not-allowed;
        }
        .nav-buttons {
            display: flex;
            gap: 10px;
            margin-top: 15px;
        }
        .nav-buttons button {
            flex: 1;
        }
        .info-text {
            font-size: 13px;
            color: #aaa;
            line-height: 1.6;
            margin-bottom: 15px;
        }
        .info-text strong {
            color: #fff;
        }
        .frame-info {
            font-size: 18px;
            font-weight: 600;
            color: #fff;
            margin-bottom: 10px;
        }
        h1 {
            font-size: 20px;
            margin-bottom: 15px;
            color: #fff;
        }
        .loading {
            text-align: center;
            padding: 40px;
            color: #aaa;
        }
        .export-btn {
            width: 100%;
            margin-top: 15px;
            background: #34C759;
        }
        .export-btn:hover {
            background: #2DA84B;
        }
        .keyboard-shortcuts {
            margin-top: 20px;
            padding-top: 20px;
            border-top: 1px solid #444;
        }
        .shortcut {
            display: flex;
            justify-content: space-between;
            margin: 5px 0;
            font-size: 12px;
            color: #888;
        }
        .shortcut kbd {
            background: #444;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: monospace;
        }
        .play-controls {
            display: flex;
            gap: 10px;
            margin-top: 10px;
        }
        .play-controls button {
            flex: 1;
        }
        .status-message {
            margin-top: 10px;
            padding: 10px;
            background: #1a4d2e;
            border-radius: 6px;
            font-size: 13px;
            color: #4ade80;
            display: none;
        }
        .status-message.show {
            display: block;
        }
        .status-message.error {
            background: #4d1a1a;
            color: #f87171;
        }
    </style>
</head>
<body>
    <div class="sidebar">
        <h1>🏥 Ultrasound Viewer</h1>
        
        <div class="info-text">
            <strong>File:</strong> DSFF 1.4<br>
            <strong>Frames:</strong> <span id="total-frames">0</span><br>
            <strong>Resolution:</strong> <span id="resolution">-</span>
        </div>

        <div class="control-group">
            <div class="frame-info">
                Frame <span id="current-frame">1</span> / <span id="frame-count">0</span>
            </div>
            <div class="nav-buttons">
                <button id="prev-btn" onclick="prevFrame()">← Previous</button>
                <button id="next-btn" onclick="nextFrame()">Next →</button>
            </div>
            <div class="play-controls">
                <button id="play-btn" onclick="togglePlay()">▶ Play</button>
            </div>
        </div>

        <div class="control-group">
            <label class="control-label">
                Playback Speed <span class="slider-value" id="fps-value">10 fps</span>
            </label>
            <input type="range" id="fps" min="1" max="60" step="1" value="10" 
                   oninput="updateFPS()">
        </div>

        <div class="control-group">
            <label class="control-label">
                Brightness <span class="slider-value" id="brightness-value">1.0</span>
            </label>
            <input type="range" id="brightness" min="0.1" max="2.0" step="0.1" value="1.0" 
                   oninput="updateAdjustments()">
        </div>

        <div class="control-group">
            <label class="control-label">
                Contrast <span class="slider-value" id="contrast-value">1.0</span>
            </label>
            <input type="range" id="contrast" min="0.1" max="2.0" step="0.1" value="1.0" 
                   oninput="updateAdjustments()">
        </div>

        <div class="control-group">
            <label class="control-label">
                Zoom <span class="slider-value" id="zoom-value">1.0x</span>
            </label>
            <input type="range" id="zoom" min="0.25" max="3.0" step="0.25" value="1.0" 
                   oninput="updateAdjustments()">
        </div>

        <button onclick="resetAdjustments()" style="width: 100%;">Reset Adjustments</button>
        <button class="export-btn" onclick="exportFrame()">💾 Export Current Frame</button>
        <button class="export-btn" onclick="exportAllFrames()" style="background: #FF9500;">📁 Export All Frames</button>
        
        <div id="status-message" class="status-message"></div>

        <div class="keyboard-shortcuts">
            <div style="font-weight: 600; margin-bottom: 10px; color: #aaa;">Keyboard Shortcuts</div>
            <div class="shortcut"><span>Next frame</span><kbd>→</kbd> or <kbd>D</kbd></div>
            <div class="shortcut"><span>Previous frame</span><kbd>←</kbd> or <kbd>A</kbd></div>
            <div class="shortcut"><span>Play/Pause</span><kbd>Space</kbd></div>
            <div class="shortcut"><span>Reset</span><kbd>R</kbd></div>
        </div>
    </div>

    <div class="main-content">
        <div class="header">
            <h2 style="font-size: 16px; color: #aaa;">Viewing: <span id="filename" style="color: #fff;">Loading...</span></h2>
        </div>
        <div class="image-container">
            <img id="ultrasound-image" src="" alt="Ultrasound Image">
        </div>
    </div>

    <script>
        let currentFrame = 0;
        let totalFrames = 0;
        let isLoading = false;
        let isPlaying = false;
        let playInterval = null;
        let fps = 10;

        // Load initial data
        async function init() {
            const info = await fetch('/api/info').then(r => r.json());
            totalFrames = info.frame_count;
            document.getElementById('total-frames').textContent = totalFrames;
            document.getElementById('frame-count').textContent = totalFrames;
            document.getElementById('resolution').textContent = info.width + 'x' + info.height;
            document.getElementById('filename').textContent = info.filename;
            loadFrame(0);
        }

        async function loadFrame(index) {
            if (isLoading) return;
            isLoading = true;

            const brightness = document.getElementById('brightness').value;
            const contrast = document.getElementById('contrast').value;
            const zoom = document.getElementById('zoom').value;

            const url = `/api/frame?index=${index}&brightness=${brightness}&contrast=${contrast}&zoom=${zoom}`;
            
            try {
                const response = await fetch(url);
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('ultrasound-image').src = 'data:image/png;base64,' + data.image;
                    currentFrame = index;
                    document.getElementById('current-frame').textContent = currentFrame + 1;
                    updateButtons();
                }
            } catch (error) {
                console.error('Error loading frame:', error);
            } finally {
                isLoading = false;
            }
        }

        function updateButtons() {
            document.getElementById('prev-btn').disabled = currentFrame <= 0;
            document.getElementById('next-btn').disabled = currentFrame >= totalFrames - 1;
        }

        function nextFrame() {
            if (currentFrame < totalFrames - 1) {
                loadFrame(currentFrame + 1);
            }
        }

        function prevFrame() {
            if (currentFrame > 0) {
                loadFrame(currentFrame - 1);
            }
        }

        function updateAdjustments() {
            const brightness = document.getElementById('brightness').value;
            const contrast = document.getElementById('contrast').value;
            const zoom = document.getElementById('zoom').value;
            
            document.getElementById('brightness-value').textContent = brightness;
            document.getElementById('contrast-value').textContent = contrast;
            document.getElementById('zoom-value').textContent = zoom + 'x';
            
            loadFrame(currentFrame);
        }

        function resetAdjustments() {
            document.getElementById('brightness').value = 1.0;
            document.getElementById('contrast').value = 1.0;
            document.getElementById('zoom').value = 1.0;
            updateAdjustments();
        }

        function updateFPS() {
            fps = parseInt(document.getElementById('fps').value);
            document.getElementById('fps-value').textContent = fps + ' fps';
            
            // If playing, restart with new FPS
            if (isPlaying) {
                stopPlay();
                startPlay();
            }
        }

        function togglePlay() {
            if (isPlaying) {
                stopPlay();
            } else {
                startPlay();
            }
        }

        function startPlay() {
            isPlaying = true;
            document.getElementById('play-btn').textContent = '⏸ Pause';
            const interval = 1000 / fps;
            playInterval = setInterval(() => {
                if (currentFrame < totalFrames - 1) {
                    loadFrame(currentFrame + 1);
                } else {
                    // Loop back to start
                    loadFrame(0);
                }
            }, interval);
        }

        function stopPlay() {
            isPlaying = false;
            document.getElementById('play-btn').textContent = '▶ Play';
            if (playInterval) {
                clearInterval(playInterval);
                playInterval = null;
            }
        }

        function showStatus(message, isError = false) {
            const statusEl = document.getElementById('status-message');
            statusEl.textContent = message;
            statusEl.className = 'status-message show' + (isError ? ' error' : '');
            setTimeout(() => {
                statusEl.className = 'status-message';
            }, 5000);
        }

        function exportFrame() {
            const brightness = document.getElementById('brightness').value;
            const contrast = document.getElementById('contrast').value;
            const url = `/api/export?index=${currentFrame}&brightness=${brightness}&contrast=${contrast}`;
            window.open(url, '_blank');
        }

        async function exportAllFrames() {
            if (!confirm(`Export all ${totalFrames} frames to disk? This will create ${totalFrames} PNG files.`)) {
                return;
            }
            
            showStatus('Exporting all frames... This may take a few minutes.');
            
            try {
                const response = await fetch('/api/export_all');
                const data = await response.json();
                
                if (data.success) {
                    showStatus(`✓ Successfully exported ${data.frame_count} frames to: ${data.output_dir}`);
                } else {
                    showStatus(`Error: ${data.error}`, true);
                }
            } catch (error) {
                showStatus('Error exporting frames: ' + error.message, true);
            }
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') {
                e.preventDefault();
                nextFrame();
            } else if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') {
                e.preventDefault();
                prevFrame();
            } else if (e.key === ' ') {
                e.preventDefault();
                togglePlay();
            } else if (e.key === 'r' || e.key === 'R') {
                resetAdjustments();
            }
        });

        // Initialize on load
        init();
    </script>
</body>
</html>
"""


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
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode())
            
        elif path == '/api/info':
            self.send_json({
                'frame_count': parser.get_frame_count() if parser else 0,
                'width': parser.frames[0]['width'] if parser and parser.frames else 0,
                'height': parser.frames[0]['height'] if parser and parser.frames else 0,
                'filename': os.path.basename(current_file) if current_file else 'Unknown'
            })
            
        elif path == '/api/frame':
            index = int(query.get('index', [0])[0])
            brightness = float(query.get('brightness', [1.0])[0])
            contrast = float(query.get('contrast', [1.0])[0])
            zoom = float(query.get('zoom', [1.0])[0])
            
            frame_data = parser.get_frame(index)
            if frame_data is not None:
                # Convert to PIL Image
                img = Image.fromarray(frame_data)
                
                # Apply brightness
                if brightness != 1.0:
                    enhancer = ImageEnhance.Brightness(img)
                    img = enhancer.enhance(brightness)
                
                # Apply contrast
                if contrast != 1.0:
                    enhancer = ImageEnhance.Contrast(img)
                    img = enhancer.enhance(contrast)
                
                # Apply zoom
                if zoom != 1.0:
                    new_width = int(img.width * zoom)
                    new_height = int(img.height * zoom)
                    img = img.resize((new_width, new_height), Image.LANCZOS)
                
                # Convert to base64
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                img_base64 = base64.b64encode(buffer.getvalue()).decode()
                
                self.send_json({
                    'success': True,
                    'image': img_base64
                })
            else:
                self.send_json({
                    'success': False,
                    'error': 'Frame not found'
                })
        
        elif path == '/api/export':
            index = int(query.get('index', [0])[0])
            brightness = float(query.get('brightness', [1.0])[0])
            contrast = float(query.get('contrast', [1.0])[0])
            
            frame_data = parser.get_frame(index)
            if frame_data is not None:
                img = Image.fromarray(frame_data)
                
                # Apply adjustments
                if brightness != 1.0:
                    enhancer = ImageEnhance.Brightness(img)
                    img = enhancer.enhance(brightness)
                
                if contrast != 1.0:
                    enhancer = ImageEnhance.Contrast(img)
                    img = enhancer.enhance(contrast)
                
                # Send as downloadable PNG
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                buffer.seek(0)
                
                self.send_response(200)
                self.send_header('Content-type', 'image/png')
                self.send_header('Content-Disposition', f'attachment; filename="ultrasound_frame_{index:04d}.png"')
                self.end_headers()
                self.wfile.write(buffer.getvalue())
            else:
                self.send_error(404, 'Frame not found')
        
        elif path == '/api/export_all':
            # Export all frames to disk
            try:
                output_dir = os.path.join(os.path.dirname(current_file), "exported_frames")
                os.makedirs(output_dir, exist_ok=True)
                
                frame_count = parser.get_frame_count()
                
                for idx in range(frame_count):
                    frame_data = parser.get_frame(idx)
                    if frame_data is not None:
                        img = Image.fromarray(frame_data)
                        output_path = os.path.join(output_dir, f"frame_{idx:04d}.png")
                        img.save(output_path)
                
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
                    if not f.endswith('.dts') and not f.startswith('.')]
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