import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import pyttsx3
import threading
import queue
import winsound

class ColorPickerApp:
    def __init__(self, root, color_engine):
        self.root = root
        self.root.title("Accessibility Color Picker Pro")
        self.engine = color_engine
        self.canvas_padding = 40  # Define uniform padding (40px)
        
        # Initialize Speech Worker
        self.tts_queue = queue.Queue()
        self.tts_engine = None  # Will be initialized in the background thread
        threading.Thread(target=self._tts_worker, daemon=True).start()

        # Initialize Sonification Worker
        self.tone_queue = queue.Queue(maxsize=1)
        self.sonify_var = tk.BooleanVar(value=False)
        threading.Thread(target=self._tone_worker, daemon=True).start()
        
        # --- UI LAYOUT ---
        control_frame = tk.Frame(root, bg="#f0f0f0")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        self.btn_load = tk.Button(control_frame, text="Load Image", command=self.load_image, font=("Arial", 10, "bold"))
        self.btn_load.pack(fill=tk.X, pady=5)

        # Audio Descriptive Help Toggle
        self.help_var = tk.BooleanVar(value=False)
        tk.Checkbutton(control_frame, text="Audio Help Mode", variable=self.help_var, bg="#f0f0f0").pack(pady=2)
        tk.Checkbutton(control_frame, text="Sonify (Brightness Tone)", variable=self.sonify_var, bg="#f0f0f0").pack(pady=2)
        
        # Magnifier
        
        tk.Label(control_frame, text="Pixel Inspection (5x5 Zoom)").pack(pady=5)
        self.mag_canvas = tk.Canvas(control_frame, width=100, height=100, bg="white", relief=tk.SUNKEN, bd=2)
        self.mag_canvas.pack(pady=5)
        
        # Sample Size Slider
        tk.Label(control_frame, text="Averaging Area (Px):").pack(pady=(10, 0))
        self.sample_slider = tk.Scale(control_frame, from_=1, to=15, orient=tk.HORIZONTAL, resolution=2)
        self.sample_slider.set(3)  # Start with the 3x3 average we implemented earlier
        self.sample_slider.pack(fill=tk.X, pady=5)
        
        # Vision Simulation Mode
        tk.Label(control_frame, text="Vision Simulation:").pack(pady=(10, 0))
        self.sim_var = tk.StringVar(value="Normal")
        sim_modes = ["Normal", "Protanopia", "Deuteranopia", "Tritanopia", 
                     "Protanomaly", "Deuteranomaly", "Tritanomaly"]
        self.sim_menu = tk.OptionMenu(control_frame, self.sim_var, *sim_modes, command=self.apply_simulation)
        self.sim_menu.pack(fill=tk.X, pady=5)

        # Compare Toggle
        self.compare_var = tk.BooleanVar(value=False)
        self.chk_compare = tk.Checkbutton(control_frame, text="Compare Mode", variable=self.compare_var, 
                                          command=self.apply_simulation, bg="#f0f0f0")
        self.chk_compare.pack(pady=5)

        # History
        tk.Label(control_frame, text="History (Click to Hear):").pack(pady=5)
        self.history_listbox = tk.Listbox(control_frame, width=30, height=12)
        self.history_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        tk.Button(control_frame, text="Clear History", command=self.clear_history).pack(fill=tk.X)
        
        # Main Canvas Area
        self.canvas = tk.Canvas(root, bg="#ECEFF1", relief=tk.RIDGE, bd=2)
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10, expand=True)

        self.canvas_sim = tk.Canvas(root, bg="#ECEFF1", relief=tk.RIDGE, bd=2)
        # Hidden by default, managed in apply_simulation
        
        self.tooltip = tk.Label(root, justify=tk.LEFT, bg="#1C2833", fg="white", 
                               padx=5, pady=5, font=("Courier New", 10, "bold"), relief=tk.SOLID, bd=1)
        
        # Bindings
        self.canvas.bind("<Motion>", self.get_color_data)
        self.canvas.bind("<Button-1>", self.save_to_history)
        self.canvas.bind("<Leave>", lambda e: self.tooltip.place_forget())

        self.canvas_sim.bind("<Motion>", self.get_color_data)
        self.canvas_sim.bind("<Button-1>", self.save_to_history)
        self.canvas_sim.bind("<Leave>", lambda e: self.tooltip.place_forget())

        # Setup Audio Descriptive Help Bindings
        self._setup_help_bindings()

    def _setup_help_bindings(self):
        """Binds audio descriptions to UI elements."""
        descriptions = {
            self.btn_load: "Load Image button. Press to open file explorer.",
            self.sample_slider: "Averaging Area slider. Adjust the pixel sample size.",
            self.sim_menu: "Vision Simulation menu. Select a color deficiency type.",
            self.chk_compare: "Compare Mode toggle. View normal and simulated images side by side.",
            self.history_listbox: "Color history list. Click an entry to hear the name again.",
            self.mag_canvas: "Pixel inspection window. Shows a high contrast zoom of the area."
        }
        for widget, text in descriptions.items():
            widget.bind("<Enter>", lambda e, t=text: self._on_help_hover(t))

    def _on_help_hover(self, text):
        """Triggers descriptive speech if Help Mode is enabled."""
        if self.help_var.get():
            # We use a slight delay or lower priority for help so it doesn't drown out color names
            self._speak_now(text)

    def _tts_worker(self):
        """Dedicated background thread to handle speech without blocking the UI."""
        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 190)
            while True:
                text = self.tts_queue.get()
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
        except Exception as e:
            print(f"TTS Error: {e}")

    def _tone_worker(self):
        """Background thread for low-latency sonification tones."""
        while True:
            freq = self.tone_queue.get()
            if freq > 0:
                # Beep for 50ms at the calculated frequency
                # Using winsound is blocking for the thread, which is why we use a dedicated one
                winsound.Beep(int(freq), 50)

    def _speak_now(self, text):
        """Interrupts current speech and queues the new color name."""
        if self.tts_engine:
            try:
                # engine.stop() breaks the runAndWait() loop in the worker thread
                self.tts_engine.stop()
            except:
                pass
        
        # Clear the queue of any pending color names so we only speak the LATEST click
        while not self.tts_queue.empty():
            try:
                self.tts_queue.get_nowait()
            except queue.Empty:
                break
                
        self.tts_queue.put(text)

    def update_magnifier(self, orig_x, orig_y):
        try:
            # Highly focused crop: 5x5 area around the target pixel
            # This makes the inspected pixel much larger for better clarification
            box = (orig_x - 2, orig_y - 2, orig_x + 3, orig_y + 3)
            cropped = self.original_img.crop(box)
            
            # Apply simulation to the magnifier as well
            mode = self.sim_var.get()
            if mode != "Normal":
                cropped = self.engine.simulate_colorblindness(cropped, mode)
                
            cropped = cropped.resize((100, 100), Image.NEAREST)
            self.mag_img = ImageTk.PhotoImage(cropped)
            self.mag_canvas.delete("all")
            self.mag_canvas.create_image(0, 0, image=self.mag_img, anchor=tk.NW)
            # Draw outline exactly around the 20x20 area representing the target pixel
            self.mag_canvas.create_rectangle(40, 40, 60, 60, outline="red", width=2)
        except: pass

    def load_image(self):
        filepath = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.webp")])
        if filepath:
            self.original_img = Image.open(filepath).convert("RGB")
            display_thumb = self.original_img.copy()
            display_thumb.thumbnail((800, 600))
            self.thumb_img = display_thumb 
            
            self.scale_x = self.original_img.width / self.thumb_img.width
            self.scale_y = self.original_img.height / self.thumb_img.height
            
            # Adjust canvas size to include padding on all sides
            canvas_w = self.thumb_img.width + (2 * self.canvas_padding)
            canvas_h = self.thumb_img.height + (2 * self.canvas_padding)
            self.canvas.config(width=canvas_w, height=canvas_h)
            self.canvas_sim.config(width=canvas_w, height=canvas_h)
            
            self.apply_simulation()

            # Automatically resize the window to fit the new image dimensions and controls
            self.root.update_idletasks()
            self.root.geometry("")

    def apply_simulation(self, _=None):
        """Updates the canvas display to match the selected color vision simulation."""
        if not hasattr(self, 'thumb_img'):
            return
            
        mode = self.sim_var.get()
        is_comparing = self.compare_var.get()

        if is_comparing:
            # Left canvas: Normal View
            self.tk_photo = ImageTk.PhotoImage(self.thumb_img)
            self.canvas.delete("all")
            self.canvas.create_image(self.canvas_padding, self.canvas_padding, image=self.tk_photo, anchor=tk.NW)
            
            # Right canvas: Simulated View
            sim_img = self.engine.simulate_colorblindness(self.thumb_img, mode)
            self.tk_photo_sim = ImageTk.PhotoImage(sim_img)
            self.canvas_sim.pack(side=tk.LEFT, padx=10, pady=10, expand=True)
            self.canvas_sim.delete("all")
            self.canvas_sim.create_image(self.canvas_padding, self.canvas_padding, image=self.tk_photo_sim, anchor=tk.NW)
        else:
            self.canvas_sim.pack_forget()
            sim_img = self.engine.simulate_colorblindness(self.thumb_img, mode)
            self.tk_photo = ImageTk.PhotoImage(sim_img)
            self.canvas.delete("all")
            self.canvas.create_image(self.canvas_padding, self.canvas_padding, image=self.tk_photo, anchor=tk.NW)

        self.root.update_idletasks()
        self.root.geometry("")
        
        # Centering logic to make the fit "complete" on the screen
        width = self.root.winfo_reqwidth()
        height = self.root.winfo_reqheight()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")

    def _get_average_rgb(self, x, y):
        """Calculates the average RGB color based on the slider's current NxN value."""
        size = self.sample_slider.get()
        radius = size // 2
        
        left = max(0, x - radius)
        top = max(0, y - radius)
        right = min(self.original_img.width, x + radius + 1)
        bottom = min(self.original_img.height, y + radius + 1)
        
        region = self.original_img.crop((left, top, right, bottom))
        return region.resize((1, 1), Image.BOX).getpixel((0, 0))

    def get_color_data(self, event):
        img_x, img_y = event.x - self.canvas_padding, event.y - self.canvas_padding
        if hasattr(self, 'original_img') and 0 <= img_x < self.thumb_img.width and 0 <= img_y < self.thumb_img.height:
            mx, my = int(img_x * self.scale_x), int(img_y * self.scale_y)
            rgb = self._get_average_rgb(mx, my)
            
            # Sonification Logic
            if self.sonify_var.get():
                # Map brightness (0-255) to a frequency range (300Hz - 1500Hz)
                brightness = sum(rgb) / 3
                freq = 300 + (brightness * 4.7)
                if self.tone_queue.empty():
                    self.tone_queue.put(freq)

            self.update_magnifier(mx, my)
            
            hex_str = '#{:02x}{:02x}{:02x}'.format(rgb[0], rgb[1], rgb[2]).upper()
            c, m, y, k = self.engine.rgb_to_cmyk(*rgb)
            color_name = self.engine.get_closest_color(rgb)
            
            output = f"NAME: {color_name}\nHEX: {hex_str}\nRGB: {rgb}\nCMYK: {c}%,{m}%,{y}%,{k}%"
            self.tooltip.config(text=output)
            self.tooltip.place(x=event.x + 20, y=event.y + 20)

    def save_to_history(self, event):
        img_x, img_y = event.x - self.canvas_padding, event.y - self.canvas_padding
        if hasattr(self, 'original_img') and 0 <= img_x < self.thumb_img.width and 0 <= img_y < self.thumb_img.height:
            mx, my = int(img_x * self.scale_x), int(img_y * self.scale_y)
            rgb = self._get_average_rgb(mx, my)
            color_name = self.engine.get_closest_color(rgb)
            hex_str = '#{:02x}{:02x}{:02x}'.format(rgb[0], rgb[1], rgb[2]).upper()
            
            # Save history
            self.history_listbox.insert(0, f"{color_name} | {hex_str}")
            
            # TRIGGER SPEECH (Interruptible)
            self._speak_now(color_name)

    def clear_history(self):
        self.history_listbox.delete(0, tk.END)
