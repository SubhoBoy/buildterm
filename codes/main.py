import socket
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.config import Config
from kivy.graphics import RoundedRectangle, Color
from kivy.core.window import Window
from android.permissions import request_permissions, Permission

# Attempt to load haptics (fails gracefully if running on desktop)
try:
    from plyer import vibrator
    has_haptics = True
except ImportError:
    has_haptics = False

# Request permissions for Android deployment
request_permissions([Permission.INTERNET, Permission.ACCESS_NETWORK_STATE, Permission.VIBRATE])

Config.set('graphics', 'width', '400')
Config.set('graphics', 'height', '750')
Config.set('graphics', 'resizable', '0')

# Deep dark gray background
Window.clearcolor = (0.07, 0.07, 0.08, 1)

class ModernButton(Button):
    """Custom button class supporting primary and alternate (2nd) states."""
    def __init__(self, label, action, bg_color, pressed_color, alt_label=None, alt_action=None, **kwargs):
        super().__init__(**kwargs)
        self.primary_label = label
        self.primary_action = action
        self.alt_label = alt_label
        self.alt_action = alt_action
        
        self.action_text = action
        self.text = label
        
        self.background_normal = ''
        self.background_down = ''
        self.background_color = (0, 0, 0, 0) 
        self.bg_color = bg_color
        self.pressed_color = pressed_color
        self.color = (1, 1, 1, 1) 
        self.bold = True
        
        # Perfect centering
        self.halign = 'center'
        self.valign = 'middle'
        self.bind(size=self.setter('text_size'))
        
        self.update_font_size()
        
        with self.canvas.before:
            self.rect_color = Color(*self.bg_color)
            self.rect = RoundedRectangle(size=self.size, pos=self.pos, radius=[16]) # Slightly rounder (16px)
            
        self.bind(pos=self.update_rect, size=self.update_rect, state=self.update_color)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

    def update_color(self, *args):
        if self.state == 'down':
            self.rect_color.rgba = self.pressed_color
        else:
            self.rect_color.rgba = self.bg_color

    def apply_2nd_state(self, is_2nd):
        if self.alt_label:
            self.text = self.alt_label if is_2nd else self.primary_label
            self.action_text = self.alt_action if is_2nd else self.primary_action
            self.update_font_size()

    def update_font_size(self):
        label_length = len(self.text)
        if label_length >= 5:       
            self.font_size = '22sp'
        elif label_length >= 3:     
            self.font_size = '28sp'
        else:                       
            self.font_size = '42sp'


class CalcLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 20
        self.is_2nd_active = False
        self.toggleable_buttons = []

        # The Display area
        self.display = TextInput(
            text='',
            font_size='64sp', 
            readonly=True, 
            halign='right', 
            multiline=False,
            size_hint=(1, 0.25),
            background_normal='',
            background_active='',
            background_color=(0.07, 0.07, 0.08, 1), 
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0.302, 0.58, 1, 1),
            padding_y=[20, 0] # Push text slightly down for a cleaner look
        )
        # Bind text changes to our dynamic scaler
        self.display.bind(text=self.on_text_change)
        self.add_widget(self.display)

        buttons_layout = GridLayout(cols=4, spacing=12, size_hint=(1, 0.75))

        # Color Palettes (RGBA)
        c_num = ((0.169, 0.176, 0.216, 1), (0.239, 0.251, 0.302, 1))      # Dark Gray
        c_func = ((0.231, 0.243, 0.298, 1), (0.298, 0.314, 0.38, 1))      # Mid Gray
        c_act = ((0.898, 0.349, 0.349, 1), (0.949, 0.447, 0.447, 1))      # Red
        c_eq = ((0.302, 0.58, 1, 1), (0.451, 0.663, 1, 1))                # Blue
        c_2nd = ((0.851, 0.549, 0.102, 1), (0.949, 0.647, 0.2, 1))        # Amber

        # Button definition: (Label, Action, Color, Alt_Label, Alt_Action)
        buttons_def = [
            ('2nd', '2nd', c_2nd, None, None), 
            ('(', '(', c_func, None, None), 
            (')', ')', c_func, None, None), 
            ('C', 'C', c_act, None, None),
            
            ('sin', 'sin(', c_func, 'arcsin', 'arcsin('), 
            ('cos', 'cos(', c_func, 'arccos', 'arccos('), 
            ('tan', 'tan(', c_func, 'arctan', 'arctan('), 
            ('<-', '<-', c_act, None, None),
            
            ('ln', 'ln(', c_func, 'exp', 'exp('), 
            ('log', 'log10(', c_func, 'mod', 'mod('), 
            ('π', 'pi', c_func, 'fact', 'fact('), 
            ('÷', '/', c_func, None, None),
            
            ('7', '7', c_num, None, None), 
            ('8', '8', c_num, None, None), 
            ('9', '9', c_num, None, None), 
            ('×', '*', c_func, None, None),
            
            ('4', '4', c_num, None, None), 
            ('5', '5', c_num, None, None), 
            ('6', '6', c_num, None, None), 
            ('-', '-', c_func, None, None),
            
            ('1', '1', c_num, None, None), 
            ('2', '2', c_num, None, None), 
            ('3', '3', c_num, None, None), 
            ('+', '+', c_func, None, None),
            
            ('0', '0', c_num, None, None), 
            ('.', '.', c_num, None, None), 
            ('x^y', '^', c_func, None, None), 
            ('=', '=', c_eq, None, None),
        ]

        for label, action, color_scheme, alt_label, alt_action in buttons_def:
            btn = ModernButton(
                label=label,
                action=action,
                bg_color=color_scheme[0],
                pressed_color=color_scheme[1],
                alt_label=alt_label,
                alt_action=alt_action
            )
            btn.bind(on_press=self.on_button_press)
            buttons_layout.add_widget(btn)
            
            if alt_label:
                self.toggleable_buttons.append(btn)

        self.add_widget(buttons_layout)

    def on_text_change(self, instance, text):
        """Dynamically scale the font size down as the equation/output gets longer."""
        length = len(text)
        if length < 10:
            self.display.font_size = '64sp'
        elif length < 16:
            self.display.font_size = '48sp'
        elif length < 24:
            self.display.font_size = '34sp'
        else:
            self.display.font_size = '24sp'

    def trigger_haptic(self):
        """Fires a tiny 30ms vibration for tactical feedback."""
        if has_haptics:
            try:
                vibrator.vibrate(time=0.03)
            except Exception:
                pass

    def on_button_press(self, instance):
        self.trigger_haptic()
        action = instance.action_text
        
        if action == '2nd':
            self.is_2nd_active = not self.is_2nd_active
            for btn in self.toggleable_buttons:
                btn.apply_2nd_state(self.is_2nd_active)
            return

        if action == '=':
            self.send_to_server()
        elif action == 'C':
            self.display.text = ''
        elif action == '<-':
            self.display.text = self.display.text[:-1]
        else:
            self.display.text += action

    def send_to_server(self):
        expression = self.display.text
        if not expression:
            return

        try:
            HOST = '127.0.0.1'
            PORT = 65433
            
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(3.0) 
                s.connect((HOST, PORT))
                s.sendall(expression.encode('utf-8'))
                
                data_fragments = []
                while True:
                    try:
                        chunk = s.recv(4096)
                        if not chunk:
                            break
                        data_fragments.append(chunk)
                    except socket.timeout:
                        break
                
                full_response = b''.join(data_fragments).decode('utf-8')
                
            self.display.text = full_response
            
        except ConnectionRefusedError:
            self.display.text = "Connection Refused"
        except Exception as e:
            self.display.text = f"Error: {str(e)}"

class ScientificCalcApp(App):
    def build(self):
        return CalcLayout()

if __name__ == '__main__':
    ScientificCalcApp().run()
