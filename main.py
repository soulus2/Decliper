import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext, simpledialog
import cv2
import numpy as np
import os
from pathlib import Path
import threading
from datetime import timedelta
import subprocess
from tkinterdnd2 import DND_FILES, TkinterDnD
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
from queue import Queue

class VideoSceneSplitter:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Scene Splitter")
        self.root.geometry("800x700")
        
        self.video_path = None
        self.output_folder = None
        self.is_processing = False
        self.log_queue = Queue()
        
        # Get CPU count for parallelization
        self.cpu_count = multiprocessing.cpu_count()
        
        # Color scheme - Modern dark theme
        self.colors = {
            'bg': '#1e1e2e',
            'secondary_bg': '#2a2a3e',
            'accent': '#7c3aed',
            'accent_hover': '#9333ea',
            'text': '#e0e0e0',
            'text_dim': '#a0a0a0',
            'success': '#10b981',
            'error': '#ef4444',
            'warning': '#f59e0b',
            'border': '#3a3a4e',
            'input_bg': '#262637',
        }
        
        self.setup_theme()
        self.setup_ui()
        self.setup_drag_drop()
        self.check_log_queue()
        
    def setup_theme(self):
        """Configure modern dark theme"""
        self.root.configure(bg=self.colors['bg'])
        
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure frame styles
        style.configure('TFrame', background=self.colors['bg'], borderwidth=0)
        style.configure('Card.TFrame', background=self.colors['secondary_bg'], 
                       relief='flat', borderwidth=0)
        
        # Configure label styles
        style.configure('TLabel', background=self.colors['bg'], 
                       foreground=self.colors['text'], borderwidth=0)
        style.configure('Card.TLabel', background=self.colors['secondary_bg'],
                       foreground=self.colors['text'], borderwidth=0)
        style.configure('Dim.TLabel', background=self.colors['bg'],
                       foreground=self.colors['text_dim'], borderwidth=0)
        style.configure('Drop.TLabel', background=self.colors['input_bg'],
                       foreground=self.colors['text_dim'], borderwidth=0)
        
        # Configure button styles
        style.configure('TButton', background=self.colors['accent'],
                       foreground=self.colors['text'], borderwidth=0,
                       focuscolor='none', padding=10)
        style.map('TButton',
                 background=[('active', self.colors['accent_hover']),
                           ('disabled', self.colors['secondary_bg'])],
                 foreground=[('disabled', self.colors['text_dim'])])
        
        # Configure entry and spinbox
        style.configure('TSpinbox', fieldbackground=self.colors['input_bg'],
                       background=self.colors['input_bg'],
                       foreground=self.colors['text'], borderwidth=0,
                       arrowcolor=self.colors['text'])
        
        # Configure scale/slider
        style.configure('TScale', background=self.colors['bg'],
                       troughcolor=self.colors['input_bg'],
                       borderwidth=0, sliderthickness=15)
        
        # Configure checkbutton
        style.configure('TCheckbutton', background=self.colors['secondary_bg'],
                       foreground=self.colors['text'], borderwidth=0,
                       focuscolor='')
        style.map('TCheckbutton',
                 background=[('active', self.colors['secondary_bg'])],
                 indicatorcolor=[('selected', self.colors['accent']),
                               ('!selected', self.colors['input_bg'])])
        
        # Configure progressbar
        style.configure('TProgressbar', background=self.colors['accent'],
                       troughcolor=self.colors['input_bg'],
                       borderwidth=0, thickness=20)
        
        # Configure labelframe
        style.configure('TLabelframe', background=self.colors['bg'],
                       foreground=self.colors['text'], borderwidth=0)
        style.configure('TLabelframe.Label', background=self.colors['bg'],
                       foreground=self.colors['accent'], borderwidth=0)
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="Video Scene Splitter",
                               font=('Segoe UI', 20, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Video selection with drag-drop zone
        ttk.Label(main_frame, text="Select Video", 
                 font=('Segoe UI', 10, 'bold')).grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        # Create a styled frame for drag-drop
        self.drop_frame = tk.Frame(main_frame, bg=self.colors['input_bg'], 
                                  relief='flat', bd=0, highlightthickness=2,
                                  highlightbackground=self.colors['border'])
        self.drop_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.video_label = tk.Label(self.drop_frame, text="Drop video here or click Browse",
                                    bg=self.colors['input_bg'], fg=self.colors['text_dim'],
                                    font=('Segoe UI', 9), pady=15)
        self.video_label.pack(fill=tk.BOTH, expand=True)
        
        ttk.Button(main_frame, text="Browse Video", 
                  command=self.select_video).grid(row=2, column=2, padx=(10, 0), sticky='ew')
        
        # Output folder selection
        ttk.Label(main_frame, text="Output Folder",
                 font=('Segoe UI', 10, 'bold')).grid(row=3, column=0, sticky=tk.W, pady=(15, 5))
        
        output_display_frame = tk.Frame(main_frame, bg=self.colors['input_bg'],
                                       relief='flat', bd=0, highlightthickness=2,
                                       highlightbackground=self.colors['border'])
        output_display_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.output_label = tk.Label(output_display_frame, text="Same as video location",
                                     bg=self.colors['input_bg'], fg=self.colors['text_dim'],
                                     font=('Segoe UI', 9), pady=10, anchor='w', padx=10)
        self.output_label.pack(fill=tk.BOTH, expand=True)
        
        # Frame for output buttons
        output_btn_frame = ttk.Frame(main_frame)
        output_btn_frame.grid(row=4, column=2, padx=(10, 0), sticky='ew')
        ttk.Button(output_btn_frame, text="Browse", 
                  command=self.select_output).pack(fill=tk.X, pady=(0, 5))
        ttk.Button(output_btn_frame, text="New Folder", 
                  command=self.create_new_folder).pack(fill=tk.X)
        
        # Settings frame - card style
        settings_frame = tk.Frame(main_frame, bg=self.colors['secondary_bg'], 
                                 relief='flat', bd=0)
        settings_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(20, 0))
        settings_frame.columnconfigure(1, weight=1)
        
        # Settings title
        settings_title = tk.Label(settings_frame, text="Detection Settings",
                                 bg=self.colors['secondary_bg'], fg=self.colors['accent'],
                                 font=('Segoe UI', 11, 'bold'))
        settings_title.grid(row=0, column=0, columnspan=3, sticky=tk.W, padx=15, pady=(15, 10))
        
        # Threshold slider
        threshold_label = tk.Label(settings_frame, text="Scene Change Threshold",
                                  bg=self.colors['secondary_bg'], fg=self.colors['text'],
                                  font=('Segoe UI', 9))
        threshold_label.grid(row=1, column=0, sticky=tk.W, padx=15, pady=5)
        
        self.threshold_var = tk.DoubleVar(value=30.0)
        self.threshold_slider = ttk.Scale(settings_frame, from_=10, to=100, 
                                         variable=self.threshold_var, orient=tk.HORIZONTAL)
        self.threshold_slider.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=10, pady=5)
        
        self.threshold_label = tk.Label(settings_frame, text="30.0",
                                        bg=self.colors['secondary_bg'], fg=self.colors['accent'],
                                        font=('Segoe UI', 9, 'bold'), width=5)
        self.threshold_label.grid(row=1, column=2, padx=15)
        self.threshold_var.trace('w', self.update_threshold_label)
        
        # Minimum scene length
        min_length_label = tk.Label(settings_frame, text="Min Scene Length (seconds)",
                                   bg=self.colors['secondary_bg'], fg=self.colors['text'],
                                   font=('Segoe UI', 9))
        min_length_label.grid(row=2, column=0, sticky=tk.W, padx=15, pady=5)
        
        self.min_length_var = tk.DoubleVar(value=1.0)
        min_spinbox = ttk.Spinbox(settings_frame, from_=0.5, to=10, increment=0.5, 
                                 textvariable=self.min_length_var, width=10)
        min_spinbox.grid(row=2, column=1, sticky=tk.W, padx=10, pady=5)
        
        # Audio inclusion option
        self.include_audio_var = tk.BooleanVar(value=False)
        audio_check = ttk.Checkbutton(settings_frame, text="Include Audio in Output Clips", 
                                     variable=self.include_audio_var, style='TCheckbutton')
        audio_check.grid(row=3, column=0, columnspan=2, sticky=tk.W, padx=15, pady=8)
        
        # Parallel processing settings
        parallel_label = tk.Label(settings_frame, text="Parallel Extract Jobs",
                                 bg=self.colors['secondary_bg'], fg=self.colors['text'],
                                 font=('Segoe UI', 9))
        parallel_label.grid(row=4, column=0, sticky=tk.W, padx=15, pady=5)
        
        self.parallel_jobs_var = tk.IntVar(value=min(4, self.cpu_count))
        parallel_spinbox = ttk.Spinbox(settings_frame, from_=1, to=self.cpu_count, increment=1,
                                      textvariable=self.parallel_jobs_var, width=10)
        parallel_spinbox.grid(row=4, column=1, sticky=tk.W, padx=10, pady=5)
        
        cpu_info_label = tk.Label(settings_frame, text=f"CPU cores: {self.cpu_count}",
                                 bg=self.colors['secondary_bg'], fg=self.colors['text_dim'],
                                 font=('Segoe UI', 8))
        cpu_info_label.grid(row=4, column=2, sticky=tk.W, padx=15)
        
        # Bottom padding for card
        tk.Label(settings_frame, text="", bg=self.colors['secondary_bg']).grid(row=5, column=0, pady=(0, 10))
        
        # Process button
        self.process_button = ttk.Button(main_frame, text="Split Video into Scenes", 
                                        command=self.start_processing, state=tk.DISABLED)
        self.process_button.grid(row=6, column=0, columnspan=3, pady=(20, 10), sticky='ew')
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, 
                                           maximum=100, mode='determinate')
        self.progress_bar.grid(row=7, column=0, columnspan=3, pady=(0, 10), sticky='ew')
        
        # Status label
        self.status_label = tk.Label(main_frame, text="Ready", 
                                     bg=self.colors['bg'], fg=self.colors['accent'],
                                     font=('Segoe UI', 10, 'bold'))
        self.status_label.grid(row=8, column=0, columnspan=3, pady=(0, 15))
        
        # Log area
        log_title = tk.Label(main_frame, text="Processing Log",
                            bg=self.colors['bg'], fg=self.colors['text'],
                            font=('Segoe UI', 10, 'bold'))
        log_title.grid(row=9, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        # Custom styled text widget for logs
        log_frame = tk.Frame(main_frame, bg=self.colors['input_bg'],
                            relief='flat', bd=0, highlightthickness=2,
                            highlightbackground=self.colors['border'])
        log_frame.grid(row=10, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.log_text = tk.Text(log_frame, height=12, width=85,
                               bg=self.colors['input_bg'], fg=self.colors['text'],
                               font=('Consolas', 9), relief='flat', bd=0,
                               insertbackground=self.colors['accent'],
                               selectbackground=self.colors['accent'],
                               selectforeground=self.colors['text'])
        
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview,
                                bg=self.colors['input_bg'], troughcolor=self.colors['input_bg'],
                                bd=0, highlightthickness=0)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Configure grid weights for responsive layout
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(10, weight=1)
        
    def setup_drag_drop(self):
        """Setup drag and drop functionality for video files"""
        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind('<<Drop>>', self.on_drop)
        
        # Also bind to the label inside the frame
        self.video_label.drop_target_register(DND_FILES)
        self.video_label.dnd_bind('<<Drop>>', self.on_drop)
        
    def on_drop(self, event):
        """Handle dropped files"""
        # Get the file path (remove curly braces if present)
        file_path = event.data
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]
        
        # Check if it's a video file
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.webm']
        if Path(file_path).suffix.lower() in video_extensions:
            self.video_path = file_path
            self.video_label.config(text=Path(file_path).name, fg=self.colors['text'])
            self.process_button.config(state=tk.NORMAL)
            self.log(f"Dropped video: {file_path}")
        else:
            self.log(f"Invalid file type: {Path(file_path).suffix}")
            self.video_label.config(text="Please drop a valid video file", fg=self.colors['error'])
        
    def update_threshold_label(self, *args):
        self.threshold_label.config(text=f"{self.threshold_var.get():.1f}")
        
    def select_video(self):
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"), ("All files", "*.*")]
        )
        if file_path:
            self.video_path = file_path
            self.video_label.config(text=Path(file_path).name, fg=self.colors['text'])
            self.process_button.config(state=tk.NORMAL)
            self.log(f"Selected video: {file_path}")
            
    def select_output(self):
        folder_path = filedialog.askdirectory(title="Select Output Folder")
        if folder_path:
            self.output_folder = folder_path
            self.output_label.config(text=Path(folder_path).name, fg=self.colors['text'])
            self.log(f"Output folder: {folder_path}")
            
    def create_new_folder(self):
        """Create a new folder in a selected directory"""
        parent_dir = filedialog.askdirectory(title="Select Parent Directory for New Folder")
        if parent_dir:
            folder_name = simpledialog.askstring("New Folder", "Enter folder name:")
            if folder_name:
                new_folder_path = Path(parent_dir) / folder_name
                try:
                    new_folder_path.mkdir(parents=True, exist_ok=True)
                    self.output_folder = str(new_folder_path)
                    self.output_label.config(text=folder_name, fg=self.colors['text'])
                    self.log(f"Created and selected folder: {new_folder_path}")
                except Exception as e:
                    self.log(f"Error creating folder: {e}")
            
    def log(self, message):
        """Thread-safe logging"""
        self.log_queue.put(message)
        
    def check_log_queue(self):
        """Check log queue and update UI"""
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, message + "\n")
                self.log_text.see(tk.END)
        except:
            pass
        finally:
            self.root.after(100, self.check_log_queue)
        
    def format_timestamp(self, seconds):
        td = timedelta(seconds=seconds)
        hours = int(td.total_seconds() // 3600)
        minutes = int((td.total_seconds() % 3600) // 60)
        secs = int(td.total_seconds() % 60)
        millis = int((td.total_seconds() % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}:{millis:03d}"
        
    def detect_scenes_optimized(self, video_path, threshold, min_scene_length):
        """Optimized scene detection with frame skipping and batched processing"""
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise Exception("Could not open video file")
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        min_frames = int(min_scene_length * fps)
        
        self.log(f"Video info: {total_frames} frames, {fps:.2f} FPS")
        self.log(f"Using optimized detection (processing every 3rd frame)")
        
        scenes = []
        scene_start = 0
        prev_frame = None
        frame_count = 0
        
        # Process every 3rd frame for faster detection
        frame_skip = 3
        resize_dim = (160, 120)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Only process every Nth frame
            if frame_count % frame_skip == 0:
                # Convert to grayscale and resize
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.resize(gray, resize_dim, interpolation=cv2.INTER_AREA)
                
                if prev_frame is not None:
                    # Calculate frame difference
                    diff = cv2.absdiff(prev_frame, gray)
                    mean_diff = np.mean(diff)
                    
                    # Detect scene change
                    if mean_diff > threshold:
                        scene_duration = (frame_count - scene_start) / fps
                        
                        # Only add scene if it meets minimum length
                        if frame_count - scene_start >= min_frames:
                            scenes.append({
                                'start_frame': scene_start,
                                'end_frame': frame_count,
                                'start_time': scene_start / fps,
                                'end_time': frame_count / fps,
                                'duration': scene_duration
                            })
                            self.log(f"Scene detected: {len(scenes)} - Duration: {scene_duration:.2f}s")
                        
                        scene_start = frame_count
                
                prev_frame = gray
            
            frame_count += 1
            
            # Update progress less frequently
            if frame_count % 50 == 0:
                progress = (frame_count / total_frames) * 50
                self.progress_var.set(progress)
        
        # Add final scene
        if frame_count - scene_start >= min_frames:
            scenes.append({
                'start_frame': scene_start,
                'end_frame': frame_count,
                'start_time': scene_start / fps,
                'end_time': frame_count / fps,
                'duration': (frame_count - scene_start) / fps
            })
        
        cap.release()
        return scenes

    def extract_single_clip(self, args):
        """Extract a single clip - designed for parallel execution"""
        video_path, scene, output_path, include_audio, scene_num, total_scenes = args
        
        start_time = scene['start_time']
        duration = scene['duration']
        
        # Build ffmpeg command based on audio setting
        if include_audio:
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-ss', str(start_time),
                '-i', video_path,
                '-t', str(duration),
                '-c:v', 'libx264', '-preset', 'ultrafast',
                '-crf', '23',
                '-c:a', 'aac', '-b:a', '128k',
                str(output_path)
            ]
        else:
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-ss', str(start_time),
                '-i', video_path,
                '-t', str(duration),
                '-c:v', 'libx264', '-preset', 'ultrafast',
                '-crf', '23',
                '-an',
                str(output_path)
            ]
        
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            return True, f"Extracted scene {scene_num}/{total_scenes}: {output_path.name}"
        except subprocess.CalledProcessError as e:
            return False, f"Error extracting scene {scene_num}: {e}"
        except FileNotFoundError:
            return False, "Error: ffmpeg not found. Please install ffmpeg and add it to PATH."
        
    def extract_clips_parallel(self, video_path, scenes, output_folder, include_audio, max_workers):
        """Extract video clips in parallel for massive speedup"""
        video_name = Path(video_path).stem
        
        if not output_folder:
            output_folder = Path(video_path).parent / f"{video_name}_scenes"
        else:
            output_folder = Path(output_folder)
            
        output_folder.mkdir(exist_ok=True)
        
        total_scenes = len(scenes)
        self.log(f"\nExtracting {total_scenes} clips using {max_workers} parallel workers...")
        
        # Prepare all extraction tasks
        tasks = []
        for i, scene in enumerate(scenes):
            start_ts = self.format_timestamp(scene['start_time'])
            end_ts = self.format_timestamp(scene['end_time'])
            output_filename = f"{video_name}_{start_ts}_to_{end_ts}.mp4"
            output_path = output_folder / output_filename
            
            tasks.append((
                video_path, scene, output_path, include_audio, i+1, total_scenes
            ))
        
        # Execute extractions in parallel
        completed = 0
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.extract_single_clip, task): task for task in tasks}
            
            for future in as_completed(futures):
                success, message = future.result()
                self.log(message)
                
                completed += 1
                progress = 50 + (completed / total_scenes) * 50
                self.progress_var.set(progress)
                
                if not success and "ffmpeg not found" in message:
                    for f in futures:
                        f.cancel()
                    return None
        
        return output_folder
        
    def process_video(self):
        try:
            self.is_processing = True
            self.process_button.config(state=tk.DISABLED)
            self.status_label.config(text="Processing...", fg=self.colors['warning'])
            
            threshold = self.threshold_var.get()
            min_length = self.min_length_var.get()
            include_audio = self.include_audio_var.get()
            max_workers = self.parallel_jobs_var.get()
            
            self.log("="*60)
            self.log("Starting video processing with optimizations...")
            self.log(f"Threshold: {threshold}, Min scene length: {min_length}s")
            self.log(f"Include audio: {'Yes' if include_audio else 'No'}")
            self.log(f"Parallel workers: {max_workers}")
            
            # Detect scenes
            self.log("\nDetecting scenes...")
            scenes = self.detect_scenes_optimized(self.video_path, threshold, min_length)
            
            self.log(f"\nFound {len(scenes)} scenes")
            
            if len(scenes) == 0:
                self.log("No scenes detected. Try lowering the threshold.")
                self.status_label.config(text="No scenes detected", fg=self.colors['error'])
                return
            
            # Extract clips in parallel
            output_folder = self.extract_clips_parallel(
                self.video_path, scenes, self.output_folder, include_audio, max_workers
            )
            
            if output_folder:
                self.log(f"\nProcessing complete! Clips saved to: {output_folder}")
                self.log(f"Total scenes extracted: {len(scenes)}")
                self.status_label.config(text="Complete!", fg=self.colors['success'])
            else:
                self.status_label.config(text="Error during extraction", fg=self.colors['error'])
                
        except Exception as e:
            self.log(f"\nError: {str(e)}")
            self.status_label.config(text="Error occurred", fg=self.colors['error'])
        finally:
            self.is_processing = False
            self.process_button.config(state=tk.NORMAL)
            self.progress_var.set(0)
            
    def start_processing(self):
        if not self.is_processing:
            thread = threading.Thread(target=self.process_video, daemon=True)
            thread.start()

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = VideoSceneSplitter(root)
    root.mainloop()
