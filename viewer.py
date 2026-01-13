"""
Ultrasound Viewer - GUI application for viewing DSFF ultrasound files
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk, ImageEnhance
import numpy as np
import sys
import os
from dsff_parser import DSFFParser


class UltrasoundViewer:
    """GUI application for viewing ultrasound images from DSFF files."""
    
    def __init__(self, root, filepath=None):
        """
        Initialize the ultrasound viewer.
        
        Args:
            root: Tkinter root window
            filepath: Optional path to DSFF file to load on startup
        """
        self.root = root
        self.root.title("Ultrasound Viewer")
        self.root.geometry("1200x800")
        
        self.parser = None
        self.current_frame = 0
        self.original_image = None
        self.display_image = None
        self.photo_image = None
        
        # Image adjustment parameters
        self.brightness = 1.0
        self.contrast = 1.0
        self.zoom = 1.0
        
        self._setup_ui()
        
        # Load file if provided
        if filepath:
            self.load_file(filepath)
    
    def _setup_ui(self):
        """Set up the user interface."""
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open...", command=self.open_file)
        file_menu.add_command(label="Export Frame...", command=self.export_frame)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Main container
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - controls
        control_panel = tk.Frame(main_frame, width=250, relief=tk.RAISED, borderwidth=1)
        control_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        control_panel.pack_propagate(False)
        
        # File info section
        info_frame = tk.LabelFrame(control_panel, text="File Information", padx=10, pady=10)
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.info_label = tk.Label(info_frame, text="No file loaded", justify=tk.LEFT, anchor="w")
        self.info_label.pack(fill=tk.X)
        
        # Frame navigation section
        nav_frame = tk.LabelFrame(control_panel, text="Frame Navigation", padx=10, pady=10)
        nav_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.frame_label = tk.Label(nav_frame, text="Frame: 0 / 0")
        self.frame_label.pack()
        
        nav_buttons = tk.Frame(nav_frame)
        nav_buttons.pack(pady=5)
        
        self.prev_button = tk.Button(nav_buttons, text="← Previous", command=self.prev_frame, state=tk.DISABLED)
        self.prev_button.pack(side=tk.LEFT, padx=2)
        
        self.next_button = tk.Button(nav_buttons, text="Next →", command=self.next_frame, state=tk.DISABLED)
        self.next_button.pack(side=tk.LEFT, padx=2)
        
        # Brightness control
        brightness_frame = tk.LabelFrame(control_panel, text="Brightness", padx=10, pady=10)
        brightness_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.brightness_scale = tk.Scale(
            brightness_frame, from_=0.1, to=2.0, resolution=0.1,
            orient=tk.HORIZONTAL, command=self._on_brightness_change
        )
        self.brightness_scale.set(1.0)
        self.brightness_scale.pack(fill=tk.X)
        
        # Contrast control
        contrast_frame = tk.LabelFrame(control_panel, text="Contrast", padx=10, pady=10)
        contrast_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.contrast_scale = tk.Scale(
            contrast_frame, from_=0.1, to=2.0, resolution=0.1,
            orient=tk.HORIZONTAL, command=self._on_contrast_change
        )
        self.contrast_scale.set(1.0)
        self.contrast_scale.pack(fill=tk.X)
        
        # Zoom control
        zoom_frame = tk.LabelFrame(control_panel, text="Zoom", padx=10, pady=10)
        zoom_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.zoom_scale = tk.Scale(
            zoom_frame, from_=0.25, to=3.0, resolution=0.25,
            orient=tk.HORIZONTAL, command=self._on_zoom_change
        )
        self.zoom_scale.set(1.0)
        self.zoom_scale.pack(fill=tk.X)
        
        # Reset button
        reset_button = tk.Button(control_panel, text="Reset Adjustments", command=self.reset_adjustments)
        reset_button.pack(padx=5, pady=10)
        
        # Right panel - image display
        image_panel = tk.Frame(main_frame, bg='black')
        image_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Canvas for image display
        self.canvas = tk.Canvas(image_panel, bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbars for canvas
        h_scrollbar = tk.Scrollbar(image_panel, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scrollbar = tk.Scrollbar(image_panel, orient=tk.VERTICAL, command=self.canvas.yview)
        
        self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)
        
        # Status bar
        self.status_bar = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def open_file(self):
        """Open a file dialog to select a DSFF file."""
        filepath = filedialog.askopenfilename(
            title="Select Ultrasound File",
            initialdir=os.path.join(os.path.dirname(__file__), "imagery"),
            filetypes=[
                ("All files", "*.*"),
                ("DSFF files", "*.dts"),
                ("DICOM files", "*.dcm")
            ]
        )
        
        if filepath:
            self.load_file(filepath)
    
    def load_file(self, filepath):
        """
        Load and parse a DSFF file.
        
        Args:
            filepath: Path to the DSFF file
        """
        self.status_bar.config(text=f"Loading {os.path.basename(filepath)}...")
        self.root.update()
        
        try:
            # Create parser and parse file
            self.parser = DSFFParser(filepath)
            
            if not self.parser.parse():
                messagebox.showerror("Error", "Failed to parse DSFF file. The file may be corrupted or in an unsupported format.")
                self.status_bar.config(text="Error loading file")
                return
            
            frame_count = self.parser.get_frame_count()
            
            if frame_count == 0:
                messagebox.showerror("Error", "No image frames found in the file.")
                self.status_bar.config(text="No frames found")
                return
            
            # Update UI with file info
            info_text = f"File: {os.path.basename(filepath)}\n"
            info_text += f"Version: {self.parser.header.get('version', 'Unknown')}\n"
            info_text += f"Frames: {frame_count}"
            self.info_label.config(text=info_text)
            
            # Enable navigation if multiple frames
            if frame_count > 1:
                self.next_button.config(state=tk.NORMAL)
            
            # Reset to first frame
            self.current_frame = 0
            self.display_frame(0)
            
            self.status_bar.config(text=f"Loaded {frame_count} frame(s)")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error loading file: {str(e)}")
            self.status_bar.config(text="Error")
            import traceback
            traceback.print_exc()
    
    def display_frame(self, frame_index):
        """
        Display a specific frame.
        
        Args:
            frame_index: Index of the frame to display
        """
        if not self.parser:
            return
        
        try:
            # Get frame data
            frame_data = self.parser.get_frame(frame_index)
            
            if frame_data is None:
                messagebox.showerror("Error", f"Could not load frame {frame_index}")
                return
            
            # Convert numpy array to PIL Image
            self.original_image = Image.fromarray(frame_data)
            
            # Apply adjustments and display
            self._update_display()
            
            # Update frame label
            total_frames = self.parser.get_frame_count()
            self.frame_label.config(text=f"Frame: {frame_index + 1} / {total_frames}")
            
            # Update navigation buttons
            self.prev_button.config(state=tk.NORMAL if frame_index > 0 else tk.DISABLED)
            self.next_button.config(state=tk.NORMAL if frame_index < total_frames - 1 else tk.DISABLED)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error displaying frame: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def _update_display(self):
        """Update the displayed image with current adjustments."""
        if self.original_image is None:
            return
        
        try:
            # Start with original image
            img = self.original_image.copy()
            
            # Apply brightness
            if self.brightness != 1.0:
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(self.brightness)
            
            # Apply contrast
            if self.contrast != 1.0:
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(self.contrast)
            
            # Apply zoom
            if self.zoom != 1.0:
                new_width = int(img.width * self.zoom)
                new_height = int(img.height * self.zoom)
                img = img.resize((new_width, new_height), Image.LANCZOS)
            
            # Convert to PhotoImage for display
            self.photo_image = ImageTk.PhotoImage(img)
            
            # Update canvas
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
            self.canvas.config(scrollregion=self.canvas.bbox("all"))
            
        except Exception as e:
            print(f"Error updating display: {e}")
            import traceback
            traceback.print_exc()
    
    def _on_brightness_change(self, value):
        """Handle brightness slider change."""
        self.brightness = float(value)
        self._update_display()
    
    def _on_contrast_change(self, value):
        """Handle contrast slider change."""
        self.contrast = float(value)
        self._update_display()
    
    def _on_zoom_change(self, value):
        """Handle zoom slider change."""
        self.zoom = float(value)
        self._update_display()
    
    def reset_adjustments(self):
        """Reset all image adjustments to default values."""
        self.brightness_scale.set(1.0)
        self.contrast_scale.set(1.0)
        self.zoom_scale.set(1.0)
        self.brightness = 1.0
        self.contrast = 1.0
        self.zoom = 1.0
        self._update_display()
    
    def prev_frame(self):
        """Navigate to the previous frame."""
        if self.current_frame > 0:
            self.current_frame -= 1
            self.display_frame(self.current_frame)
    
    def next_frame(self):
        """Navigate to the next frame."""
        if self.parser and self.current_frame < self.parser.get_frame_count() - 1:
            self.current_frame += 1
            self.display_frame(self.current_frame)
    
    def export_frame(self):
        """Export the current frame to an image file."""
        if self.original_image is None:
            messagebox.showwarning("Warning", "No frame to export")
            return
        
        filepath = filedialog.asksaveasfilename(
            title="Export Frame",
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("All files", "*.*")
            ]
        )
        
        if filepath:
            try:
                # Get the current displayed image (with adjustments)
                img = self.original_image.copy()
                
                # Apply brightness
                if self.brightness != 1.0:
                    enhancer = ImageEnhance.Brightness(img)
                    img = enhancer.enhance(self.brightness)
                
                # Apply contrast
                if self.contrast != 1.0:
                    enhancer = ImageEnhance.Contrast(img)
                    img = enhancer.enhance(self.contrast)
                
                # Save the image
                img.save(filepath)
                messagebox.showinfo("Success", f"Frame exported to {os.path.basename(filepath)}")
                self.status_bar.config(text=f"Exported to {os.path.basename(filepath)}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export frame: {str(e)}")


def main():
    """Main entry point for the application."""
    root = tk.Tk()
    
    # Check for command-line argument
    filepath = None
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        if not os.path.exists(filepath):
            print(f"Error: File not found: {filepath}")
            filepath = None
    
    app = UltrasoundViewer(root, filepath)
    root.mainloop()


if __name__ == "__main__":
    main()