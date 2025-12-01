import serial
import tkinter as tk
import threading

# --- CONFIGURATION ---
SERIAL_PORT = 'COM100'
BAUD_RATE = 9600  # Ensure this matches your Arduino's Serial.begin(xxxx)
NUM_BUTTONS = 20

class SerialVisualizer:
    def __init__(self, master):
        self.master = master
        master.title("Controller State Observer")
        
        # Create a grid of indicators
        self.indicators = []
        self.labels = []
        
        for i in range(NUM_BUTTONS):
            frame = tk.Frame(master, borderwidth=1, relief="sunken")
            frame.grid(row=i//5, column=i%5, padx=5, pady=5)
            
            # The visual indicator (canvas circle)
            canvas = tk.Canvas(frame, width=40, height=40, highlightthickness=0)
            canvas.pack()
            circle = canvas.create_oval(5, 5, 35, 35, fill="gray")
            self.indicators.append((canvas, circle))
            
            # Label
            lbl = tk.Label(frame, text=f"B{i+1}")
            lbl.pack()

        self.running = True
        self.thread = threading.Thread(target=self.read_serial)
        self.thread.daemon = True
        self.thread.start()

    def update_ui(self, bit_string):
        # We expect a string like "1001...0001"
        for i in range(NUM_BUTTONS):
            canvas, circle = self.indicators[i]
            # Check safety: ensure string is long enough
            if i < len(bit_string):
                state = bit_string[i]
                # Assuming '1' is pressed. Swap colors if logic is inverted.
                color = "#00ff00" if state == '1' else "gray"
                canvas.itemconfig(circle, fill=color)

    def read_serial(self):
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"Connected to {SERIAL_PORT}")
            
            while self.running:
                if ser.in_waiting > 0:
                    try:
                        # Read line, decode ASCII, strip whitespace
                        line = ser.readline().decode('utf-8').strip()
                        
                        # VALIDATION: Check for the 24-bit length and suffix
                        if len(line) == 24 and line.endswith("0001"):
                            # Update UI in the main thread
                            self.master.after(0, self.update_ui, line)
                        else:
                            # Optional: Print malformed data for debugging
                            # print(f"Ignored malformed data: {line}")
                            pass
                            
                    except UnicodeDecodeError:
                        pass # Serial noise
        except serial.SerialException as e:
            print(f"Error opening port: {e}")

root = tk.Tk()
app = SerialVisualizer(root)
root.mainloop()