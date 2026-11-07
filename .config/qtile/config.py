# Copyright (c) 2010 Aldo Cortesi
# Copyright (c) 2010, 2014 dequis
# Copyright (c) 2012 Randall Ma
# Copyright (c) 2012-2014 Tycho Andersen
# Copyright (c) 2012 Craig Barnes
# Copyright (c) 2013 horsik
# Copyright (c) 2013 Tao Sauvage
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from libqtile import bar, layout, qtile, widget
from libqtile.config import Click, Drag, Group, Key, Match, Screen
from libqtile.lazy import lazy
from libqtile.utils import guess_terminal
import psutil

import os
import subprocess
from libqtile import hook
from libqtile.widget import TextBox,  Backlight,  Battery, Volume,ThermalZone, ThermalSensor, PulseVolume

import sys
import colorsys

# ─────────────────────────────────────────────────────────────────────
# Parche: hacer que TaskList también muestre ventanas tipo "utility"
#
# Por qué: TaskList (a diferencia de WindowTabs) filtra qué ventanas
# dibuja usando su propiedad `windows` (ver libqtile/widget/tasklist.py).
# Por defecto SOLO deja pasar wm_type in ("normal", None). Firefox marca
# su ventana de Picture-in-Picture como wm_type="utility" (el mismo tipo
# que ya usás en tu Match(wm_type="utility") de floating_layout para que
# flote), así que TaskList la descarta antes de dibujarla aunque siga
# siendo una ventana normal del grupo -por eso mod+c sí la enfoca-.
# WindowTabs no filtra nada, por eso a vos sí te la mostraba.
#
# Acá extendemos los tipos permitidos para incluir "utility" también.
# ─────────────────────────────────────────────────────────────────────
from libqtile.widget.tasklist import TaskList

_TASKLIST_ALLOWED_WM_TYPES = ("normal", "utility", None)

def _tasklist_windows(self):
    windows = []
    if self.qtile.core.name == "x11":
        for w in self.bar.screen.group.windows:
            wm_states = list(w.window.get_property("_NET_WM_STATE", "ATOM", unpack=int))
            skip_taskbar = w.qtile.core.conn.atoms["_NET_WM_STATE_SKIP_TASKBAR"]
            if w.window.get_wm_type() in _TASKLIST_ALLOWED_WM_TYPES and skip_taskbar not in wm_states:
                windows.append(w)
    else:
        for w in self.bar.screen.group.windows:
            if w.get_wm_type() in _TASKLIST_ALLOWED_WM_TYPES and not w.skip_taskbar:
                windows.append(w)
    return windows

TaskList.windows = property(_tasklist_windows)





def generate_border_colors(
    base_hex: str,
    lightness_step: float = 0.08,
    sat_drop: float = 0.09,
) -> dict:
    """
    Genera las 4 variantes de color de borde para Qtile.

    La saturación cae fuerte en COLOR_BORDER_F para que se
    diferencie bien de F_S, pero la caída se aplana en N y N_S
    para que no se pongan demasiado grises.

        F_S  → color base (tú lo defines)
        F    → mismo tono, -sat_drop      de saturación
        N    → mismo tono, -sat_drop*1.35 de saturación
        N_S  → mismo tono, -sat_drop*1.6  de saturación

    Args:
        base_hex:       Color en formato '#rrggbb'
        lightness_step: Caída de lightness por paso (0-1)
        sat_drop:       Caída de saturación en F (0-1)
    """
    base_hex = base_hex.lstrip('#')
    r, g, b = (int(base_hex[i:i+2], 16) / 255 for i in (0, 2, 4))
    # colorsys usa HLS (hue, lightness, saturation)
    h, l, s = colorsys.rgb_to_hls(r, g, b)

    def make(ll, ss):
        ll = max(0.05, min(0.95, ll))
        ss = max(0.0,  min(1.0,  ss))
        r2, g2, b2 = colorsys.hls_to_rgb(h, ll, ss)
        return '#{:02x}{:02x}{:02x}'.format(
            round(r2 * 255), round(g2 * 255), round(b2 * 255))

    return {
        "B_F_S": make(l,                      s),
        "B_F":   make(l - lightness_step*0.6, s - sat_drop),
        "B_N":   make(l - lightness_step*1.5, s - sat_drop*0.9),
        "B_N_S": make(l - lightness_step*2.3, s - sat_drop*1.6),
    }


# sys.path.insert(0, '~/PythonArch/lib/python3.11/site-packages')

def has_backlight():
    return os.path.isdir("/sys/class/backlight") and len(os.listdir("/sys/class/backlight")) > 0

def has_battery():
    return os.path.isdir("/sys/class/power_supply") and any("BAT" in d for d in os.listdir("/sys/class/power_supply"))

#subprocess.Popen(["picom", "--config", "~/.config/picom/picom.conf"])

#sudo pacman -S lm_sensors
#sudo sensors-detect
#sensors
#sudo pacman -S python-psutil
# def get_temp_widget():
#     # thermal_zone disponible?
#     if os.path.exists("/sys/class/thermal/thermal_zone0/temp"):
#         return ThermalZone(format="{temp}°C")
#     else:
#         try:
#             return ThermalSensor(fmt="{temp:.0f}°C")
#         except:
#             return TextBox(text="No Temp")

def get_temp_widget():
    try:
        # Verifica si hay sensores disponibles
        temps = psutil.sensors_temperatures()
        if temps:
            # ThermalSensor solo si detecta al menos un sensor
            return widget.ThermalSensor(format="{temp:.0f}°C")
        else:
            # No hay sensores → fallback seguro
            return widget.TextBox(text="")
    except Exception:
        # Cualquier otro error → fallback seguro
        return widget.TextBox(text="")


def get_backlight_device():
    path = "/sys/class/backlight"
    if not os.path.isdir(path):
        return None
    devices = os.listdir(path)
    if not devices:
        return None
    # si hay varios, usamos el primero (normalmente es el correcto)
    return devices[0]


COLOR_PRIMARY="#1459B3"
COLORS = generate_border_colors(COLOR_PRIMARY)
COLOR_BORDER_F_S=COLORS["B_F_S"] 
COLOR_BORDER_F=COLORS["B_F"]
COLOR_BORDER_N=COLORS["B_N"] 
COLOR_BORDER_N_S=COLORS["B_N_S"] 


# COLOR_BORDER_F_S="#81a1c1", 
# COLOR_BORDER_F="#5e81ac", 
# COLOR_BORDER_N="#4c566a", 
# COLOR_BORDER_N_S="#3b4252", 

mod = "mod4"
terminal = guess_terminal()

keys = [
    # A list of available commands that can be bound to keys can be found
    # at https://docs.qtile.org/en/latest/manual/config/lazy.html
    # Switch between windows
    Key([mod], "h", lazy.layout.left(), desc="Move focus to left"),
    Key([mod], "l", lazy.layout.right(), desc="Move focus to right"),
    Key([mod], "j", lazy.layout.down(), desc="Move focus down"),
    Key([mod], "k", lazy.layout.up(), desc="Move focus up"),
    #Key([mod], "space", lazy.layout.next(), desc="Move window focus to other window"),
    # Move windows between left/right columns or move up/down in current stack.
    # Moving out of range in Columns layout will create new column.
    Key([mod, "shift"], "h", lazy.layout.shuffle_left(), desc="Move window to the left"),
    Key([mod, "shift"], "l", lazy.layout.shuffle_right(), desc="Move window to the right"),
    Key([mod, "shift"], "j", lazy.layout.shuffle_down(), desc="Move window down"),
    Key([mod, "shift"], "k", lazy.layout.shuffle_up(), desc="Move window up"),
    # Grow windows. If current window is on the edge of screen and direction
    # will be to screen edge - window would shrink.
    Key([mod, "control"], "h", lazy.layout.grow_left(), desc="Grow window to the left"),
    Key([mod, "control"], "l", lazy.layout.grow_right(), desc="Grow window to the right"),
    Key([mod, "control"], "j", lazy.layout.grow_down(), desc="Grow window down"),
    Key([mod, "control"], "k", lazy.layout.grow_up(), desc="Grow window up"),
    Key([mod], "n", lazy.layout.normalize(), desc="Reset all window sizes"),
    # Toggle between split and unsplit sides of stack.
    # Split = all windows displayed
    # Unsplit = 1 window displayed, like Max layout, but still with
    # multiple stack panes
    Key([mod, "shift"], "Return", lazy.layout.toggle_split(),desc="Toggle between split and unsplit sides of stack"),
    Key([mod], "Return", lazy.spawn(terminal), desc="Launch terminal"),
    # Toggle between different layouts as defined below
    Key([mod], "Tab", lazy.next_layout(), desc="Toggle between layouts"),
    Key([mod], "m", lazy.group.setlayout("max"), desc="Cambiar a layout Max"),
    Key([mod], "o", lazy.group.setlayout("columns"), desc="Cambiar a layout Columns"),
    Key([mod], "i", lazy.group.setlayout("monadwide"), desc="Cambiar a layout MonadWide"),
    Key([mod, "shift"], "f", lazy.layout.flip(), desc="Intercambiar ventana principal en MonadWide"),
    
    Key([mod], "w", lazy.window.kill(), desc="Kill focused window"),
    Key([mod], "f", lazy.window.toggle_fullscreen(), desc="Toggle fullscreen on the focused window"),
    Key([mod], "t", lazy.window.toggle_floating(), desc="Toggle floating on the focused window"),
    Key([mod, "control"], "r", lazy.reload_config(), desc="Reload the config"),
    Key([mod, "control"], "q", lazy.shutdown(), desc="Shutdown Qtile"),
    Key([mod], "r", lazy.spawncmd(), desc="Spawn a command using a prompt widget"),


    # Commands Proper
    # General
    Key([mod], "space", lazy.spawn("rofi -show drun -show-icons "), desc="Rofi con iconos"),
    
    # Capturador de pantalla scrot o flameshot
    #Key([],"Print", lazy.spawn("flameshot gui"), desc="Captura de pantalla"),
#    Key([], "Print", lazy.spawn("scrot -s '%Y-%m-%d_%H-%M-%S_screenshot.png' -e 'mv $f ~/Pictures/Screenshots/'"), desc="captura de pantalla"),
#	Key(["control"], "Print", lazy.spawn("scrot -s '%Y-%m-%d_%H-%M-%S_screenshot.png' -e 'mv $f ~/Pictures/Screenshots/ && xclip -sel clip -t image/png -i ~/Pictures/Screenshots/$f'"), desc="tomca captura y la copia la portapapeles"),
    

# Screenshots
    Key([], "Print",
        lazy.spawn(
            'bash -c "mkdir -p ~/Pictures/Screenshots && '
            'scrot \'%Y-%m-%d_%H-%M-%S_screenshot.png\' '
            '-e \'mv $f ~/Pictures/Screenshots/\' && '
            'notify-send \\"Screenshot\\" \\"Pantalla completa guardada en ~/Pictures/Screenshots/\\""'
        ),
        desc="Captura pantalla completa"),

    Key([mod], "Print",
        lazy.spawn(
            'bash -c "mkdir -p ~/Pictures/Screenshots && '
            'scrot -u \'%Y-%m-%d_%H-%M-%S_screenshot.png\' '
            '-e \'mv $f ~/Pictures/Screenshots/\' && '
            'notify-send \\"Screenshot\\" \\"Ventana activa guardada en ~/Pictures/Screenshots/\\""'
        ),
        desc="Captura ventana activa"),
    
    Key([mod, "shift"], "Print",
        lazy.spawn(
            'bash -c "mkdir -p ~/Pictures/Screenshots && '
            'sleep 2 && '
            'scrot -s -f \'%Y-%m-%d_%H-%M-%S_screenshot.png\' '
            '-e \'mv $f ~/Pictures/Screenshots/\' && '
            'notify-send \\"Screenshot\\" \\"Selección guardada en ~/Pictures/Screenshots/\\""'
        ),
        desc="Captura selección con mouse"),
    Key(["control"], "Print",
        lazy.spawn(
            'bash -c "mkdir -p ~/Pictures/Screenshots && '
            'scrot -s -f \'%Y-%m-%d_%H-%M-%S_screenshot.png\' '
            '-e \'mv $f ~/Pictures/Screenshots/ && '
            'xclip -sel clip -t image/png -i ~/Pictures/Screenshots/$f\' && '
            'notify-send \\"Screenshot\\" \\"Captura copiada al portapapeles\\""'
        ),
        desc="Captura selección y copia al portapapeles"),


    Key([mod],"c", lazy.group.next_window(), desc="cambiar a la ventana posterior"),
    Key([mod, "shift"], "c", lazy.group.prev_window(), desc="cambiar a la ventana anterior"),
    Key([mod],"v", lazy.window.toggle_minimize(), desc="minimizar ventana"),
    Key([mod, "shift"],"f", lazy.window.disable_floating(), desc="Quitar floatingg a la ventana"),
    Key([mod, "shift"], "v", lazy.window.toggle_maximize(), desc="maximizar ventana"),
#    Key(["mod1"], "n", lazy.spawn("dunstctl set-paused toggle"), desc="Toggle notifications"),
    Key(["mod1"], "space", lazy.next_screen(), desc="Move to other screen"),

    # Bloqueador de pantalla
    # Key([mod,"shift"], "x", lazy.spawn("light-locker-command -l"), desc="Bloqueador de pantalla"),
    Key(["mod1"], "l", lazy.spawn("i3lock -c 000000")),

    # Audio controls (requires pactl)
    Key([], "XF86AudioRaiseVolume", lazy.spawn("pactl set-sink-volume @DEFAULT_SINK@ +5%")),
    Key([], "XF86AudioLowerVolume", lazy.spawn("pactl set-sink-volume @DEFAULT_SINK@ -5%")),
    Key([], "XF86AudioMute", lazy.spawn("pactl set-sink-mute @DEFAULT_SINK@ toggle")),
    # Controles de audio (PipeWire) con wpctl
    # Key([], "XF86AudioRaiseVolume", lazy.spawn("wpctl set-volume @DEFAULT_SINK@ +0.05"), desc="Subir volumen"),
    # Key([], "XF86AudioLowerVolume", lazy.spawn("wpctl set-volume @DEFAULT_SINK@ -0.05"), desc="Bajar volumen"),
    # Key([], "XF86AudioMute", lazy.spawn("wpctl set-mute @DEFAULT_SINK@ toggle"), desc="Silenciar / reactivar"),

    # Brightness controls (requires brightnessctl)
    Key([], "XF86MonBrightnessUp", lazy.spawn("xbacklight -inc 5")),
    Key([], "XF86MonBrightnessDown", lazy.spawn("xbacklight -dec 5")),

    
    # Control de multimedia
    Key([], "XF86AudioPlay", lazy.spawn("playerctl play-pause"), desc="control multimedia play or pause"),
    Key([], "XF86AudioNext", lazy.spawn("playerctl next"), desc="control multimedia next"),
    Key([], "XF86AudioPrev", lazy.spawn("playerctl previous"), desc="control multimedia previous"),
    
    # ── Scripts de perfil y pantallas ────────────────────────────────────────
 
    # F9 → Menú rofi de perfil de rendimiento (Gaming / Performance / Balanced / Power Save)
    Key([mod], "F9",
        lazy.spawn(os.path.expanduser("~/.config/rofi/scripts/gaming-profile.sh")),
        desc="Gaming profile switcher"),
 
    # F10 → Toggle monitor de dunst (pantalla principal / todas las pantallas)
    Key([mod], "F10",
        lazy.spawn(os.path.expanduser("~/.config/rofi/scripts/dunst-monitor.sh")),
        desc="Toggle dunst monitor: principal / todas"),
 
    # F11 → Toggle modo cine: inhibe/restaura apagado de pantallas y bloqueo
    #        Útil para ver películas sin que se apague la pantalla o bloquee la sesión
    Key([mod], "F11",
        lazy.spawn(os.path.expanduser("~/.config/rofi/scripts/idle-toggle.sh")),
        desc="Idle profile: normal / descarga / película"),
 
    Key([mod], "F8",
        lazy.spawn(os.path.expanduser("~/.config/rofi/scripts/display-menu.sh")),
        desc="Display layout switcher"),
    
    Key([mod], "F7",
        lazy.spawn(os.path.expanduser("~/.config/rofi/scripts/mic-menu.sh")),
        desc="Mic control menu"),

]

# Add key bindings to switch VTs in Wayland.
# We can't check qtile.core.name in default config as it is loaded before qtile is started
# We therefore defer the check until the key binding is run by using .when(func=...)
for vt in range(1, 8):
    keys.append(
        Key(
            ["control", "mod1"],
            f"f{vt}",
            lazy.core.change_vt(vt).when(func=lambda: qtile.core.name == "wayland"),
            desc=f"Switch to VT{vt}",
        )
    )


groups = [Group(i) for i in "123456789"]

for i in groups:
    keys.extend(
        [
            # mod + group number = switch to group
            Key(
                [mod],
                i.name,
                lazy.group[i.name].toscreen(),
                desc=f"Switch to group {i.name}",
            ),
            # mod + shift + group number = switch to & move focused window to group
            Key(
                [mod, "shift"],
                i.name,
                lazy.window.togroup(i.name, switch_group=False),
                desc=f"Switch to & move focused window to group {i.name}",
            ),
            # Or, use below if you prefer not to switch to that group.
            # # mod + shift + group number = move focused window to group
            # Key([mod, "shift"], i.name, lazy.window.togroup(i.name),
            #     desc="move focused window to group {}".format(i.name)),
        ]
    )

layouts = [
    # layout.Columns(border_focus_stack=["#d75f5f", "#8f3d3d"], border_width=4),
    layout.Columns(border_focus_stack=COLOR_BORDER_F_S, 
                   border_focus=COLOR_BORDER_F, 
                   border_normal=COLOR_BORDER_N, 
                   border_normal_stack=COLOR_BORDER_N_S, 
                   margin=4,
                   border_width=3,
                #    margin_on_single=10,
                #    border_on_single=True,
                   ),
    
                   
    layout.Max(),
    # Try more layouts by unleashing below layouts.
    # layout.Stack(num_stacks=2),
    # layout.Bsp(),
    # layout.Matrix(),
    # layout.MonadTall(),
    layout.MonadWide(
        ratio=0.5,
        align=1,
        border_focus=COLOR_BORDER_F,
        border_normal=COLOR_BORDER_N,
        border_width=3,
        margin=4,
    ),
    # layout.RatioTile(),
    # layout.Tile(),
    # layout.TreeTab(),
    # layout.VerticalTile(),
    # layout.Zoomy(),
]

widget_defaults = dict(
    font="sans",
    fontsize=12,
    padding=3,
)
extension_defaults = widget_defaults.copy()


def get_monitors():
    """Devuelve lista de monitores y cuál es principal."""
    result = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True)
    lines = result.stdout.splitlines()[1:]  # saltar "Monitors: N"
    monitors = []
    principal = None
    for line in lines:
        parts = line.split()
        name = parts[-1]  # nombre de salida
        if line.startswith("0: +*") or "+*" in line:
            principal = name
        monitors.append(name)
    return monitors, principal

monitors, main = get_monitors()

screens = []

for mon in monitors:
    if mon == main:
        screens.append(
            Screen(
                top=bar.Bar(
                    [
                        #widget.CurrentLayout(),
                        widget.GroupBox(
                            highlight_method="block",
                            hide_unused=True,
                            disable_drag=True,
                            this_current_screen_border=COLOR_PRIMARY,
                            this_screen_border=COLOR_PRIMARY,
                            ),
                        widget.Prompt(),
                        #widget.WindowName(),
                        #widget.WindowTabs(),
                        widget.TaskList(
                            highlight_method="block",
                            border=COLOR_PRIMARY,        # color ventana activa (igual que tu tema Nord)
                            borderwidth=2,
                            #icon_size=0,             # sin iconos, solo texto
                            max_title_width=280,     # en píxeles, NO caracteres (max_title_len no existe)
                            txt_floating="🗗 ",
                            txt_minimized="_ ",
                            padding=4,
                        ),
                        widget.Chord(
                            chords_colors={
                                "launch": ("#ff0000", "#ffffff"),
                            },
                            name_transform=lambda name: name.upper(),
                        ),
                        #widget.TextBox("default config", name="default"),
                        #widget.TextBox("Press &lt;M-r&gt; to spawn", foreground="#d75f5f"),
                        # NB Systray is incompatible with Wayland, consider using StatusNotifier instead
                        # widget.StatusNotifier(),
                        #PulseVolume(),
                        Volume(step=5),
                        Backlight(backlight_name=get_backlight_device()) if has_backlight() else TextBox(text=""),
		                Battery(format="{char}{percent:2.0%}", update_interval=30) if has_battery() else TextBox(text=""),
		                #widget.ThermalZone(format_crit='{temp}°C'),
                        get_temp_widget(),
                        widget.Systray(),
                        #widget.Volume(),
                        widget.Clock(format="%Y-%m-%d %a %I:%M %p",
                                        mouse_callbacks={
                                        # botón izquierdo abre gsimplecal; cámbialo si usas otra app
                                        "Button1": lazy.spawn("gsimplecal")
                                        },
                                     ),
                        widget.QuickExit(),
                    ],
                    24,
                    background='#000000', 
                    #opacity=0.8,

                    # border_width=[2, 0, 2, 0],  # Draw top and bottom borders
                    # border_color=["ff00ff", "000000", "ff00ff", "000000"]  # Borders are magenta
                ),
                # You can uncomment this variable if you see that on X11 floating resize/moving is laggy
                # By default we handle these events delayed to already improve performance, however your system might still be struggling
                # This variable is set to None (no cap) by default, but you can set it to 60 to indicate that you limit it to 60 events per second
                # x11_drag_polling_rate = 60,
            ),
        )
    else:
        # Pantallas secundarias: solo WindowTabs y reloj
        screens.append(
            Screen(
                top=bar.Bar(
                    [

                        widget.GroupBox(
                            highlight_method="block",
                            hide_unused=True,
                            disable_drag=True,
                            this_current_screen_border=COLOR_PRIMARY,
                            this_screen_border=COLOR_PRIMARY,
                            ),
                        #widget.WindowTabs(),
                        widget.TaskList(
                            highlight_method="block",
                            border=COLOR_PRIMARY,        # color ventana activa (igual que tu tema Nord)
                            #border="#5e81ac",        # color ventana activa (igual que tu tema Nord)
                            borderwidth=2,
                            #icon_size=5,             # sin iconos, solo texto
                            max_title_width=280,     # en píxeles, NO caracteres (max_title_len no existe)
                            txt_floating="🗗 ",
                            txt_minimized="_ ",
                            padding=4,
                        ),
                        widget.Clock(format="%Y-%m-%d %a %I:%M %p",
                                        mouse_callbacks={
                                        # botón izquierdo abre gsimplecal; cámbialo si usas otra app
                                        "Button1": lazy.spawn("gsimplecal")
                                        },
                                     ),
                    ],
                    24,
                )
            )
        )

# Drag floating layouts.
mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []  # type: list
follow_mouse_focus = True
bring_front_click = False
floats_kept_above = True
cursor_warp = False
floating_layout = layout.Floating(
    float_rules=[
        # Run the utility of `xprop` to see the wm class and name of an X client.
        *layout.Floating.default_float_rules,
        Match(wm_class="confirmreset"),  # gitk
        Match(wm_class="makebranch"),  # gitk
        Match(wm_class="maketag"),  # gitk
        Match(wm_class="ssh-askpass"),  # ssh-askpass
        Match(title="branchdialog"),  # gitk
        Match(title="pinentry"),  # GPG key password entry

         # ── Calculadoras ──────────────────────────────
        Match(wm_class="galculator"),
        Match(wm_class="Galculator"),

#        # ── Diálogos de sistema ───────────────────────
#        Match(wm_class="nm-connection-editor"),
#        Match(wm_class="Nm-connection-editor"),
#        Match(wm_class="pavucontrol"),
#        Match(wm_class="Pavucontrol"),
#        Match(wm_class="blueman-manager"),
#        Match(wm_class="Blueman-manager"),

        # ── Zoom y videollamadas ──────────────────────
        # Cubre la ventana principal Y los popups (chat, participantes, etc.)
        Match(wm_class="zoom"),
        Match(wm_class="Zoom"),
        Match(title="zoom"),          # algunos popups usan título en vez de class


        # ── Color / captura / portapapeles ───────────
        Match(wm_class="Gpick"),
#        Match(wm_class="copyq"),

        # ── Regla universal: diálogos de cualquier app ──
        # Esta sola cubre la mayoría de ventanas extra de Zoom, etc.
        Match(wm_type="dialog"),
        Match(wm_type="utility"),
        Match(wm_type="toolbar"),
        Match(wm_type="splash"),
        Match(wm_type="notification"),
    ]
)
auto_fullscreen = True
focus_on_window_activation = "smart"
reconfigure_screens = True

# If things like steam games want to auto-minimize themselves when losing
# focus, should we respect this or not?
auto_minimize = True

# When using the Wayland backend, this can be used to configure input devices.
wl_input_rules = None

# xcursor theme (string or None) and size (integer) for Wayland backend
wl_xcursor_theme = None
wl_xcursor_size = 24

# XXX: Gasp! We're lying here. In fact, nobody really uses or cares about this
# string besides java UI toolkits; you can see several discussions on the
# mailing lists, GitHub issues, and other WM documentation that suggest setting
# this string if your java app doesn't work correctly. We may as well just lie
# and say that we're a working one by default.
#
# We choose LG3D to maximize irony: it is a 3D non-reparenting WM written in
# java that happens to be on java's whitelist.
wmname = "LG3D"


@hook.subscribe.startup_once
def autostart():
    home = os.path.expanduser('~/.config/qtile/autostart.sh')
    subprocess.run([home])
