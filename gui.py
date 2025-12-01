import serial
import time
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import QWidget, QApplication, QLabel
from PySide6.QtGui import QColor, QPainter, QBrush, QPen

# --- CONFIGURATION ---
SERIAL_PORT = 'COM100'
BAUD_RATE = 9600  # Verify this matches your Arduino code
NUM_BUTTONS = 20

# -----------------
# I. SERIAL WORKER (The Listener)
# -----------------
class SerialWorker(QThread):
    # Define a signal to send the parsed data (the 20-bit string)
    data_received = Signal(str)

    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"SerialWorker connected to {SERIAL_PORT}")

            while self.running:
                if ser.in_waiting > 0:
                    try:
                        line = ser.readline().decode('utf-8').strip()
                        
                        # Validation: Check for 24-bit length and the "0001" suffix
                        if len(line) == 24 and line.endswith("0001"):
                            # Emit only the first 20 bits (the button states)
                            button_data = line[:NUM_BUTTONS]
                            self.data_received.emit(button_data)
                        
                    except UnicodeDecodeError:
                        pass
        except serial.SerialException as e:
            print(f"FATAL: Error opening port {SERIAL_PORT}: {e}")
        finally:
            self.running = False
            
    def stop(self):
        self.running = False
        self.wait()

# Button Label/Position Mapping (Customize this for your physical controller)
# Format: {Button Index (0-19): (X-coordinate, Y-coordinate, Label, Border-Colour)}
BUTTON_LAYOUT = {
    0: (400, 180, "S"),
    1: (605, 80, "Y"),
    2: (610, 150, "X"),
    3: (540, 180, "B"),
    4: (490, 320, "A"),
    5: (60, 170, "L"),
    6: (535, 110, "R"),
    7: (680, 160, "Z"),
    8: (750, 180, "^"),
    9: (200, 130, "v"),
    10: (260, 180, ">"),
    11: (130, 140, "<"),
    12: (270, 270, "mX"),
    13: (320, 320, "mY"),
    14: (430, 290, "<"),
    15: (550, 280, ">"),
    16: (490, 250, "^"),
    17: (440, 370, "v"),
    18: (675, 90, "ls"),
    19: (745, 110, "ms"),
}

# The radius of the drawn circle
BUTTON_RADIUS = 30 
# The width of the border when the button is not pressed
BORDER_WIDTH = 5

class ControllerOverlay(QWidget):
    def __init__(self):
        super().__init__()
        
        # 1. Set True Transparency and Borderless Window
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setStyleSheet("background-color: transparent;")
        
        # Calculate window size based on button layout (A simple bounding box)
        max_x = max(pos[0] for pos in BUTTON_LAYOUT.values())
        max_y = max(pos[1] for pos in BUTTON_LAYOUT.values())
        self.setGeometry(100, 100, max_x + BUTTON_RADIUS*2, max_y + BUTTON_RADIUS*2)
        
        self.button_states = ['0'] * NUM_BUTTONS # Initialize all buttons to OFF
        
    def paintEvent(self, event):
        # QPainter is responsible for all drawing in this widget
        painter = QPainter(self)
        # Enable high-quality anti-aliasing for smooth circles
        painter.setRenderHint(QPainter.Antialiasing)
        
        for index, (x, y, label) in BUTTON_LAYOUT.items():
            is_pressed = self.button_states[index] == '1'
            
            # --- Drawing the Button Circle ---
            
            # Thicker Border (when off) or Solid Fill (when on)
            if is_pressed:
                # Green/Pressed: Solid fill, thin border
                painter.setPen(QPen(QColor(0, 200, 0), 1))
                painter.setBrush(QBrush(QColor(255, 255, 255)))
            else:
                # Grey/Off: Thick border, transparent center
                painter.setPen(QPen(QColor(150, 150, 150), BORDER_WIDTH))
                painter.setBrush(Qt.NoBrush) # No interior fill
                
            # Draw the circle (x, y are the top-left corner of the bounding rectangle)
            rect_x = x - BUTTON_RADIUS
            rect_y = y - BUTTON_RADIUS
            rect_size = BUTTON_RADIUS * 2
            painter.drawEllipse(rect_x, rect_y, rect_size, rect_size)
            
            # --- Drawing the Label Text ---
            
            # Set text properties
            painter.setPen(QPen(QColor(0, 0, 0))) # Black text
            font = painter.font()
            font.setPointSize(12)
            font.setBold(True)
            painter.setFont(font)
            
            # Define the rectangle for the text to be centered in
            text_rect = painter.fontMetrics().boundingRect(label)
            # Center the text: (x - text_width/2, y + text_height/2)
            text_x = x - text_rect.width() // 2
            text_y = y + text_rect.height() // 2 - 3 # Small adjustment
            
            painter.drawText(text_x, y, label)

    def update_states(self, new_states_str):
        if len(new_states_str) == NUM_BUTTONS:
            self.button_states = list(new_states_str)
            # Force the widget to redraw itself with the new data
            self.update()

# -----------------
# III. MAIN APPLICATION LOGIC
# -----------------
if __name__ == '__main__':
    app = QApplication([])
    
    # 1. Initialize and show the UI
    overlay = ControllerOverlay()
    overlay.show()
    
    # 2. Initialize and start the Serial Worker thread
    serial_thread = SerialWorker()
    
    # 3. Connect the thread's signal to the UI's update slot
    serial_thread.data_received.connect(overlay.update_states)
    
    serial_thread.start()
    
    # Ensure the thread is stopped when the application closes
    app.aboutToQuit.connect(serial_thread.stop)
    
    app.exec()