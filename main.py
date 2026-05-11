import tkinter as tk
from color_engine import ColorEngine
from ui import ColorPickerApp

def run():
    # 1. Initialize the engine (Logic layer)
    # No file paths required!
    color_engine = ColorEngine()
   # 2. Create the GUI environment
    root = tk.Tk()    
    # 3. Inject engine into UI
    app = ColorPickerApp(root, color_engine)    
    # 4. Start the event loop
    root.mainloop()

if __name__ == "__main__":
    run()
