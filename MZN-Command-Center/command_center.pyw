import tkinter as tk
from tkinter import messagebox, filedialog
import tkinter.font as tkfont
from datetime import datetime
from zoneinfo import ZoneInfo
import webbrowser
import urllib.parse
import os
import sys
import json
import subprocess
import time
import math
import ctypes
import shutil
import threading
import re
import psutil
from PIL import Image, ImageDraw, ImageFont

# --- MANDATORY README.md INTEGRITY CHECK ---
def verify_readme():
    """Prevents the application from launching if README.md is missing or altered."""
    folder = os.path.dirname(os.path.abspath(__file__))
    readme_path = os.path.join(folder, "README.md")

    if not os.path.exists(readme_path):
        warn_root = tk.Tk()
        warn_root.withdraw()
        messagebox.showerror(
            "Missing File Error",
            "Application failed to start!\n\n"
            "'README.md' was not found in the root directory.\n"
            "Please restore the original README.md file to run this software."
        )
        warn_root.destroy()
        sys.exit(1)

    try:
        with open(readme_path, "r", encoding="utf-8") as f:
            content = f.read()
        if len(content.strip()) < 100 or "MZN Development Command Center" not in content:
            warn_root = tk.Tk()
            warn_root.withdraw()
            messagebox.showerror(
                "Integrity Error",
                "README.md is corrupted or missing required signature!\n"
                "The original README.md file is required to launch MZN Development Command Center."
            )
            warn_root.destroy()
            sys.exit(1)
    except Exception:
        sys.exit(1)

# Windows Taskbar App ID
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mzndevelopment.command.center.v1")
except Exception:
    pass

# Windows Virtual Key Codes for Media & Volume
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_PLAY_PAUSE = 0xB3

def send_key(vk_code):
    ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)

def generate_brand_icon(icon_path):
    """Generates a modern .ico file for MZN Development."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        [(10, 10), (size - 10, size - 10)],
        radius=54,
        fill="#0F1117",
        outline="#3B82F6",
        width=12
    )
    draw.line([(55, 185), (201, 185)], fill="#8B5CF6", width=10)

    try:
        font = ImageFont.truetype("segoeuib.ttf", 76)
    except Exception:
        font = ImageFont.load_default()

    text = "MZN"
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (size - (bbox[2] - bbox[0])) / 2
    y = (size - (bbox[3] - bbox[1])) / 2 - 22
    draw.text((x, y), text, font=font, fill="#60A5FA")

    img.save(
        icon_path,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )

class CommandCenter:
    def __init__(self, root):
        self.root = root
        self.root.title("MZN Development • Command Center")
        self.WIDTH = 1040
        self.HEIGHT = 670
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.root.configure(bg="#090B10")
        self.root.resizable(False, False)

        self.folder = os.path.dirname(os.path.abspath(__file__))
        self.settings_file = os.path.join(self.folder, "mzn_dev_settings.json")
        self.notes_file = os.path.join(self.folder, "mzn_dev_notes.txt")
        self.settings = self.load_settings()

        icon_path = os.path.join(self.folder, "mzn_dev_logo.ico")
        if not os.path.exists(icon_path):
            generate_brand_icon(icon_path)
        try:
            self.root.iconbitmap(icon_path)
        except Exception:
            pass

        self.center_window(self.WIDTH, self.HEIGHT)

        # Color Palette
        self.bg_main = "#090B10"
        self.bg_card = "#121621"
        self.bg_card_hover = "#1A2132"
        self.border_card = "#202737"
        self.fg_text = "#F8FAFC"
        self.fg_secondary = "#94A3B8"
        self.win_blue = "#4CC2FF"

        # Typography
        available_fonts = set(tkfont.families())
        self.font_main = "Segoe UI"
        self.font_title = "Segoe UI Semibold" if "Segoe UI Semibold" in available_fonts else "Segoe UI"
        self.font_mono = "Cascadia Code" if "Cascadia Code" in available_fonts else "Consolas"

        # State Variables
        self.gpu_percent = 0
        self.gpu_detail_text = "Scanning NVIDIA GPU..."
        self.active_page = 0
        self.last_scroll_time = 0
        self.last_volume_val = 100

        # Pomodoro Variables
        self.pomodoro_seconds = 25 * 60
        self.pomodoro_running = False

        self.start_intro_animation()

    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"rammap_path": ""}

    def save_settings(self):
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def center_window(self, width, height):
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = int((screen_w / 2) - (width / 2))
        y = int((screen_h / 2) - (height / 2))
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    # --- INTRO ANIMATION ---
    def start_intro_animation(self):
        self.anim_frame = tk.Frame(self.root, bg=self.bg_main)
        self.anim_frame.place(relwidth=1, relheight=1)

        self.canvas = tk.Canvas(
            self.anim_frame, width=self.WIDTH, height=self.HEIGHT, 
            bg=self.bg_main, highlightthickness=0
        )
        self.canvas.pack()

        cx = self.WIDTH // 2
        self.target_y = (self.HEIGHT // 2) - 50

        self.canvas.create_line(40, 40, 100, 40, fill="#1E293B", width=2)
        self.canvas.create_line(40, 40, 40, 100, fill="#1E293B", width=2)
        self.canvas.create_line(self.WIDTH - 40, self.HEIGHT - 40, self.WIDTH - 100, self.HEIGHT - 40, fill="#1E293B", width=2)
        self.canvas.create_line(self.WIDTH - 40, self.HEIGHT - 40, self.WIDTH - 40, self.HEIGHT - 100, fill="#1E293B", width=2)

        self.char1 = self.canvas.create_text(
            cx - 105, -60, text="M", font=(self.font_main, 82, "bold"), fill="#3B82F6"
        )
        self.char2 = self.canvas.create_text(
            cx, self.HEIGHT + 60, text="Z", font=(self.font_main, 82, "bold"), fill="#8B5CF6"
        )
        self.char3 = self.canvas.create_text(
            cx + 105, -60, text="N", font=(self.font_main, 82, "bold"), fill="#06B6D4"
        )

        self.step_slide_chars(0)

    def step_slide_chars(self, frame):
        cx = self.WIDTH // 2
        total_frames = 24
        if frame <= total_frames:
            ratio = frame / total_frames
            ease = 1 - (1 - ratio) ** 3

            y1 = -60 + (self.target_y - (-60)) * ease
            y2 = (self.HEIGHT + 60) + (self.target_y - (self.HEIGHT + 60)) * ease
            y3 = -60 + (self.target_y - (-60)) * ease

            self.canvas.coords(self.char1, cx - 105, y1)
            self.canvas.coords(self.char2, cx, y2)
            self.canvas.coords(self.char3, cx + 105, y3)

            self.root.after(18, lambda: self.step_slide_chars(frame + 1))
        else:
            self.step_expand_line(0)

    def step_expand_line(self, width):
        cx = self.WIDTH // 2
        if width <= 210:
            self.canvas.delete("neon_line")
            self.canvas.create_line(
                cx - width, self.target_y + 62, cx + width, self.target_y + 62,
                fill="#3B82F6", width=3, tags="neon_line"
            )
            self.canvas.create_text(
                cx, self.target_y + 84, text="D E V E L O P M E N T",
                font=(self.font_title, 11, "bold"), fill="#94A3B8", tags="neon_line"
            )
            self.root.after(15, lambda: self.step_expand_line(width + 14))
        else:
            self.step_progress_bar(0)

    def step_progress_bar(self, percent):
        cx = self.WIDTH // 2
        self.canvas.delete("loading")
        
        if percent < 45:
            status = "README.md verified • Initializing sensors..."
        elif percent < 85:
            status = "Loading Control Center & Phone Link modules..."
        else:
            status = "MZN Development Command Center Ready"

        self.canvas.create_text(
            cx, self.target_y + 124, text=status, font=(self.font_title, 10),
            fill="#94A3B8", tags="loading"
        )

        bar_left, bar_right = cx - 150, cx + 150
        self.canvas.create_rectangle(
            bar_left, self.target_y + 146, bar_right, self.target_y + 153,
            fill="#121621", outline="#202737", tags="loading"
        )

        fill_right = bar_left + (bar_right - bar_left) * (percent / 100)
        self.canvas.create_rectangle(
            bar_left, self.target_y + 146, fill_right, self.target_y + 153,
            fill="#3B82F6", outline="", tags="loading"
        )

        self.canvas.create_text(
            cx, self.target_y + 172, text=f"{percent}%", font=(self.font_mono, 10, "bold"),
            fill="#60A5FA", tags="loading"
        )

        if percent < 100:
            self.root.after(18, lambda: self.step_progress_bar(percent + 2))
        else:
            self.step_final_glow(0)

    def step_final_glow(self, step):
        if step == 0:
            self.canvas.itemconfig(self.char1, fill="#FFFFFF", font=(self.font_main, 88, "bold"))
            self.canvas.itemconfig(self.char2, fill="#FFFFFF", font=(self.font_main, 88, "bold"))
            self.canvas.itemconfig(self.char3, fill="#FFFFFF", font=(self.font_main, 88, "bold"))
            self.root.after(180, lambda: self.step_final_glow(1))
        elif step == 1:
            self.canvas.itemconfig(self.char1, fill="#60A5FA", font=(self.font_main, 84, "bold"))
            self.canvas.itemconfig(self.char2, fill="#A78BFA", font=(self.font_main, 84, "bold"))
            self.canvas.itemconfig(self.char3, fill="#22D3EE", font=(self.font_main, 84, "bold"))
            self.root.after(300, self.load_main_dashboard)

    # --- 4-PAGE MAIN DASHBOARD ---
    def load_main_dashboard(self):
        self.anim_frame.destroy()

        main_container = tk.Frame(self.root, bg=self.bg_main)
        main_container.pack(fill="both", expand=True, padx=30, pady=20)

        # 1. TOP BAR
        top_frame = tk.Frame(main_container, bg=self.bg_main)
        top_frame.pack(fill="x", pady=(0, 16))

        brand_frame = tk.Frame(top_frame, bg=self.bg_main)
        brand_frame.pack(side="left")
        tk.Label(
            brand_frame, text="MZN", font=(self.font_main, 17, "bold"),
            bg=self.bg_main, fg="#3B82F6"
        ).pack(side="left")
        tk.Label(
            brand_frame, text=" Development", font=(self.font_title, 12),
            bg=self.bg_main, fg=self.fg_secondary
        ).pack(side="left", pady=(3, 0))

        # 4 Page Navigation Tabs
        nav_frame = tk.Frame(top_frame, bg=self.bg_card, highlightbackground=self.border_card, highlightthickness=1)
        nav_frame.pack(side="left", padx=(18, 0))

        self.tab_buttons = []
        tab_names = [
            " 1 • Clocks & NVIDIA ",
            " 2 • Apps & Tools ",
            " 3 • Control Center & Phone ",
            " 4 • Search, Media & Notes "
        ]
        for idx, name in enumerate(tab_names):
            lbl = tk.Label(
                nav_frame, text=name, font=(self.font_title, 9),
                bg=self.bg_card, fg=self.fg_secondary, pady=5, padx=7, cursor="hand2"
            )
            lbl.pack(side="left")
            lbl.bind("<Button-1>", lambda e, p=idx: self.switch_page(p))
            self.tab_buttons.append(lbl)

        # Right Info: Status Toast + Date
        right_info = tk.Frame(top_frame, bg=self.bg_main)
        right_info.pack(side="right")

        self.lbl_status_toast = tk.Label(
            right_info, text="", font=(self.font_title, 9),
            bg=self.bg_main, fg="#34D399"
        )
        self.lbl_status_toast.pack(side="left", padx=(0, 10))

        self.lbl_date = tk.Label(
            right_info, text="", font=(self.font_title, 10),
            bg=self.bg_main, fg=self.fg_secondary
        )
        self.lbl_date.pack(side="right")

        # CONTENT AREA
        self.content_area = tk.Frame(main_container, bg=self.bg_main)
        self.content_area.pack(fill="both", expand=True)

        # ==========================================================
        # PAGE 1: 4 WORLD CLOCKS + CPU / RAM / NVIDIA GPU
        # ==========================================================
        self.page1_frame = tk.Frame(self.content_area, bg=self.bg_main)

        tk.Label(
            self.page1_frame, text="World Clocks (Live Analog & Digital)", 
            font=(self.font_title, 11), bg=self.bg_main, fg=self.fg_secondary
        ).pack(anchor="w", pady=(0, 10))

        clocks_grid = tk.Frame(self.page1_frame, bg=self.bg_main)
        clocks_grid.pack(fill="x", pady=(0, 22))

        self.clock_tr = self.create_analog_card(clocks_grid, "Local Time (TR)", "UTC+3", "#3B82F6", 0)
        self.clock_utc = self.create_analog_card(clocks_grid, "UTC (Universal)", "UTC+0", "#8B5CF6", 1)
        self.clock_bst = self.create_analog_card(clocks_grid, "BST (British Summer)", "UTC+1", "#06B6D4", 2)
        self.clock_sf = self.create_analog_card(clocks_grid, "San Francisco (US)", "Pacific Time", "#F59E0B", 3)

        for i in range(4):
            clocks_grid.grid_columnconfigure(i, weight=1)

        tk.Label(
            self.page1_frame, text="System & NVIDIA Graphics Telemetry", 
            font=(self.font_title, 11), bg=self.bg_main, fg=self.fg_secondary
        ).pack(anchor="w", pady=(0, 10))

        hw_grid = tk.Frame(self.page1_frame, bg=self.bg_main)
        hw_grid.pack(fill="x")

        self.bar_cpu = self.create_hardware_card(hw_grid, "CPU Processor", "#3B82F6", 0)
        self.bar_ram = self.create_hardware_card(hw_grid, "RAM Memory", "#10B981", 1)
        self.bar_gpu = self.create_hardware_card(hw_grid, "NVIDIA GPU", "#76B900", 2)

        for i in range(3):
            hw_grid.grid_columnconfigure(i, weight=1)

        # ==========================================================
        # PAGE 2: APPS & GAMING MODE (DISCORD + ROBLOX + YT MUSIC)
        # ==========================================================
        self.page2_frame = tk.Frame(self.content_area, bg=self.bg_main)

        top_header2 = tk.Frame(self.page2_frame, bg=self.bg_main)
        top_header2.pack(fill="x", pady=(0, 10))

        tk.Label(
            top_header2, text="Quick Modes & Application Launcher", 
            font=(self.font_title, 11), bg=self.bg_main, fg=self.fg_secondary
        ).pack(side="left")

        preset_bar = tk.Frame(top_header2, bg=self.bg_main)
        preset_bar.pack(side="right")

        presets = [
            ("🎮 Gaming Mode (DC + Roblox + YT Music)", "#10B981", self.launch_gaming_mode),
            ("💼 Work Mode", "#3B82F6", self.launch_work_mode),
            ("⚡ Clean RAMMap", "#8B5CF6", self.clean_rammap),
        ]
        for idx, (label_txt, color, cmd) in enumerate(presets):
            b = tk.Button(
                preset_bar, text=label_txt, font=(self.font_title, 9),
                bg=self.bg_card, fg=self.fg_text, activebackground=color,
                activeforeground="#FFFFFF", bd=0, padx=11, pady=5, cursor="hand2",
                highlightbackground=color, highlightthickness=1, command=cmd
            )
            b.bind("<Enter>", lambda e, btn=b, r=color: btn.configure(bg=r))
            b.bind("<Leave>", lambda e, btn=b: btn.configure(bg=self.bg_card))
            b.pack(side="left", padx=(8 if idx > 0 else 0, 0))

        apps_frame = tk.Frame(self.page2_frame, bg=self.bg_main)
        apps_frame.pack(fill="x", pady=(0, 18))

        apps_list = [
            ("🎮", "Roblox", "Launch Roblox Player client", "GAME", "#00A2FF", self.open_roblox),
            ("👤", "Discord", "Friends & Profile dashboard", "SOCIAL", "#5865F2", self.open_discord),
            ("🎵", "YouTube Music", "Music streaming & playlists", "MUSIC", "#FF0033", self.open_yt_music),
            ("🌙", "Lunar Client", "Minecraft PvP launcher", "GAME", "#8B5CF6", self.open_lunar),
            ("🧱", "Modrinth App", "Minecraft modpack manager", "GAME", "#1BD96A", self.open_modrinth),
            ("✨", "Gemini AI", "Open AI assistant workspace", "AI", "#38BDF8", self.open_gemini),
            ("🌐", "Google Chrome", "Start web browser", "WEB", "#4285F4", self.open_chrome),
            ("📧", "Gmail", "Open email inbox", "WEB", "#EA4335", self.open_gmail),
            ("🎬", "YouTube", "Video streaming platform", "MEDIA", "#FF4444", self.open_youtube),
        ]

        for index, (icon, title, subtitle, badge, color, cmd) in enumerate(apps_list):
            row = index // 3
            col = index % 3
            self.create_3col_app_card(
                apps_frame, icon, title, subtitle, badge, color, cmd, row, col
            )

        for c in range(3):
            apps_frame.grid_columnconfigure(c, weight=1)

        tk.Label(
            self.page2_frame, text="System, Network & Quick Maintenance Utilities", 
            font=(self.font_title, 11), bg=self.bg_main, fg=self.fg_secondary
        ).pack(anchor="w", pady=(0, 10))

        tools_frame = tk.Frame(self.page2_frame, bg=self.bg_main)
        tools_frame.pack(fill="x")

        tools = [
            ("🌐  Ping Test", "#10B981", self.measure_ping),
            ("📸  Snipping Tool", "#3B82F6", self.open_snipping_tool),
            ("📂  File Explorer", "#F59E0B", self.open_explorer),
            ("📋  Copy Clocks", "#06B6D4", self.copy_clocks),
            ("🧹  Clean Temp", "#8B5CF6", self.clean_system_temp),
            ("🔒  Lock Screen", "#EF4444", self.lock_screen),
        ]

        for idx, (txt, color, cmd) in enumerate(tools):
            btn = tk.Button(
                tools_frame,
                text=txt,
                font=(self.font_title, 10),
                bg=self.bg_card,
                fg=self.fg_text,
                activebackground=color,
                activeforeground="#FFFFFF",
                bd=0,
                padx=8,
                pady=12,
                cursor="hand2",
                highlightbackground=self.border_card,
                highlightthickness=1,
                command=cmd
            )
            btn.bind("<Enter>", lambda e, b=btn, r=color: b.configure(bg=r))
            btn.bind("<Leave>", lambda e, b=btn: b.configure(bg=self.bg_card))
            btn.grid(row=0, column=idx, padx=(0 if idx == 0 else 5, 0 if idx == len(tools) - 1 else 5), sticky="ew")
            tools_frame.grid_columnconfigure(idx, weight=1)

        # ==========================================================
        # PAGE 3: WINDOWS CONTROL CENTER & PHONE LINK
        # ==========================================================
        self.page3_frame = tk.Frame(self.content_area, bg=self.bg_main)

        two_cols3 = tk.Frame(self.page3_frame, bg=self.bg_main)
        two_cols3.pack(fill="both", expand=True)

        # LEFT COLUMN: WINDOWS QUICK SETTINGS CONTROL CENTER
        left_cc = tk.Frame(
            two_cols3, bg="#1C1F26", padx=20, pady=18, width=510,
            highlightbackground="#2E333F", highlightthickness=1
        )
        left_cc.pack(side="left", fill="both", expand=True, padx=(0, 14))
        left_cc.pack_propagate(False)

        tk.Label(
            left_cc, text="Windows Control Center", font=(self.font_title, 11),
            bg="#1C1F26", fg=self.fg_text
        ).pack(anchor="w", pady=(0, 12))

        cc_grid = tk.Frame(left_cc, bg="#1C1F26")
        cc_grid.pack(fill="x", pady=(0, 16))

        connected_wifi = self.get_wifi_ssid()

        self.cc_wifi_card = self.create_control_tile(
            cc_grid, "📶", connected_wifi, True, 0, 0,
            lambda: self.open_win_settings("ms-settings:network-wifi")
        )
        self.cc_bt_card = self.create_control_tile(
            cc_grid, "ᛒ", "Bluetooth", True, 0, 1,
            lambda: self.open_win_settings("ms-settings:bluetooth")
        )
        self.cc_plane_card = self.create_control_tile(
            cc_grid, "✈️", "Airplane mode", False, 0, 2,
            lambda: self.open_win_settings("ms-settings:network-airplanemode")
        )
        self.cc_access_card = self.create_control_tile(
            cc_grid, "♿", "Accessibility", False, 1, 0,
            lambda: self.open_win_settings("ms-settings:easeofaccess")
        )
        self.cc_power_card = self.create_control_tile(
            cc_grid, "🔋", "Power & battery", False, 1, 1,
            lambda: self.open_win_settings("ms-settings:powersleep")
        )
        self.cc_caption_card = self.create_control_tile(
            cc_grid, "💬", "Live captions", False, 1, 2,
            self.open_live_captions
        )

        for c in range(3):
            cc_grid.grid_columnconfigure(c, weight=1)

        # Brightness & Volume Sliders
        slider_box = tk.Frame(left_cc, bg="#252932", padx=16, pady=14)
        slider_box.pack(fill="x", pady=(0, 14))

        # Brightness Row
        bright_row = tk.Frame(slider_box, bg="#252932")
        bright_row.pack(fill="x", pady=(0, 12))

        tk.Label(bright_row, text="☀️", font=(self.font_main, 13), bg="#252932", fg="#F8FAFC", width=3).pack(side="left")
        self.slider_brightness = tk.Scale(
            bright_row, from_=10, to=100, orient="horizontal", showvalue=False,
            bg="#252932", fg=self.win_blue, troughcolor="#3A3F4B",
            activebackground=self.win_blue, highlightthickness=0, bd=0,
            command=self.set_brightness
        )
        self.slider_brightness.set(self.get_current_brightness())
        self.slider_brightness.pack(side="left", fill="x", expand=True, padx=8)
        self.lbl_brightness_val = tk.Label(
            bright_row, text=f"{self.slider_brightness.get()}%",
            font=(self.font_mono, 9, "bold"), bg="#252932", fg="#CBD5E1", width=5
        )
        self.lbl_brightness_val.pack(side="right")

        # Volume Row
        vol_row = tk.Frame(slider_box, bg="#252932")
        vol_row.pack(fill="x")

        btn_mute = tk.Button(
            vol_row, text="🔊", font=(self.font_main, 13), bg="#252932", fg="#F8FAFC",
            bd=0, cursor="hand2", command=lambda: send_key(VK_VOLUME_MUTE)
        )
        btn_mute.pack(side="left")

        self.slider_volume = tk.Scale(
            vol_row, from_=0, to=100, orient="horizontal", showvalue=False,
            bg="#252932", fg=self.win_blue, troughcolor="#3A3F4B",
            activebackground=self.win_blue, highlightthickness=0, bd=0,
            command=self.set_system_volume
        )
        self.slider_volume.set(100)
        self.slider_volume.pack(side="left", fill="x", expand=True, padx=8)
        self.lbl_volume_val = tk.Label(
            vol_row, text="100%", font=(self.font_mono, 9, "bold"),
            bg="#252932", fg="#CBD5E1", width=5
        )
        self.lbl_volume_val.pack(side="right")

        # Bottom Status Bar
        cc_bottom_bar = tk.Frame(left_cc, bg="#15181E", padx=14, pady=10)
        cc_bottom_bar.pack(side="bottom", fill="x")

        self.lbl_battery_status = tk.Label(
            cc_bottom_bar, text="🔋 100%", font=(self.font_title, 10),
            bg="#15181E", fg="#34D399"
        )
        self.lbl_battery_status.pack(side="left")

        tk.Button(
            cc_bottom_bar, text="⚙️ Windows Settings", font=(self.font_title, 9),
            bg="#252932", fg="#CBD5E1", bd=0, padx=10, pady=4, cursor="hand2",
            command=lambda: self.open_win_settings("ms-settings:")
        ).pack(side="right")

        # RIGHT COLUMN: WINDOWS PHONE LINK CONTROLS
        right_phone = tk.Frame(
            two_cols3, bg=self.bg_card, padx=20, pady=18,
            highlightbackground=self.border_card, highlightthickness=1
        )
        right_phone.pack(side="left", fill="both", expand=True)

        phone_top = tk.Frame(right_phone, bg=self.bg_card)
        phone_top.pack(fill="x", pady=(0, 8))

        tk.Label(
            phone_top, text="📱 Phone Link Integration", font=(self.font_title, 12),
            bg=self.bg_card, fg=self.fg_text
        ).pack(side="left")

        tk.Label(
            phone_top, text="● READY", font=(self.font_mono, 8, "bold"),
            bg="#0A0D14", fg="#38BDF8", padx=8, pady=3
        ).pack(side="right")

        tk.Label(
            right_phone, text="Manage mobile notifications, messages, calls, and photos directly from PC",
            font=(self.font_main, 9), bg=self.bg_card, fg=self.fg_secondary, anchor="w"
        ).pack(fill="x", pady=(0, 14))

        btn_open_phone = tk.Button(
            right_phone, text="📲  Launch Windows Phone Link",
            font=(self.font_title, 10), bg="#2563EB", fg="#FFFFFF",
            activebackground="#1D4ED8", activeforeground="#FFFFFF",
            bd=0, pady=11, cursor="hand2", command=self.open_phone_link
        )
        btn_open_phone.pack(fill="x", pady=(0, 14))

        phone_grid = tk.Frame(right_phone, bg=self.bg_card)
        phone_grid.pack(fill="x", pady=(0, 14))

        phone_tiles = [
            ("🔔", "Notifications", "Live mobile alerts", "#38BDF8", self.open_phone_link),
            ("💬", "SMS & Messages", "Send texts from PC", "#10B981", self.open_phone_link),
            ("📞", "Recent Calls", "Call logs & dialer", "#8B5CF6", self.open_phone_link),
            ("🖼️", "Recent Photos", "Instant camera roll", "#F59E0B", self.open_phone_link),
        ]

        for idx, (icon, title, desc, color, cmd) in enumerate(phone_tiles):
            r = idx // 2
            c = idx % 2
            k = tk.Frame(
                phone_grid, bg="#0D111A", padx=12, pady=10, cursor="hand2",
                highlightbackground="#222B3C", highlightthickness=1
            )
            k.grid(row=r, column=c, padx=(0 if c == 0 else 6, 0 if c == 1 else 6), pady=5, sticky="ew")

            l1 = tk.Label(k, text=f"{icon}  {title}", font=(self.font_title, 10), bg="#0D111A", fg=color, anchor="w")
            l1.pack(fill="x")
            l2 = tk.Label(k, text=desc, font=(self.font_main, 8), bg="#0D111A", fg=self.fg_secondary, anchor="w")
            l2.pack(fill="x", pady=(2, 0))

            for w in [k, l1, l2]:
                w.bind("<Button-1>", lambda e, command=cmd: command())

        phone_grid.grid_columnconfigure(0, weight=1)
        phone_grid.grid_columnconfigure(1, weight=1)

        phone_bottom_bar = tk.Frame(right_phone, bg=self.bg_card)
        phone_bottom_bar.pack(side="bottom", fill="x")

        tk.Button(
            phone_bottom_bar, text="🔗 Device Pairing Settings", font=(self.font_title, 9),
            bg="#1E293B", fg=self.fg_text, bd=0, pady=8, cursor="hand2",
            command=lambda: self.open_win_settings("ms-settings:mobile-devices")
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        tk.Button(
            phone_bottom_bar, text="📤 Bluetooth File Transfer", font=(self.font_title, 9),
            bg="#1E293B", fg=self.fg_text, bd=0, pady=8, cursor="hand2",
            command=self.open_bt_file_transfer
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        # ==========================================================
        # PAGE 4: WEB SEARCH, MEDIA CONTROLS, POMODORO & NOTES
        # ==========================================================
        self.page4_frame = tk.Frame(self.content_area, bg=self.bg_main)

        tk.Label(
            self.page4_frame, text="Quick Web & Video Search", 
            font=(self.font_title, 11), bg=self.bg_main, fg=self.fg_secondary
        ).pack(anchor="w", pady=(0, 8))

        search_card = tk.Frame(
            self.page4_frame, bg=self.bg_card, padx=14, pady=12,
            highlightbackground=self.border_card, highlightthickness=1
        )
        search_card.pack(fill="x", pady=(0, 18))

        self.entry_search = tk.Entry(
            search_card, font=(self.font_main, 11), bg="#0A0D14", fg=self.fg_text,
            insertbackground="#3B82F6", bd=0, highlightthickness=1,
            highlightbackground="#263042", highlightcolor="#3B82F6"
        )
        self.entry_search.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))
        self.entry_search.bind("<Return>", lambda e: self.search_web("google"))

        tk.Button(
            search_card, text="🔍  Search Google", font=(self.font_title, 10),
            bg="#3B82F6", fg="#FFFFFF", bd=0, padx=14, pady=8, cursor="hand2",
            command=lambda: self.search_web("google")
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            search_card, text="🎬  Search YouTube", font=(self.font_title, 10),
            bg="#EF4444", fg="#FFFFFF", bd=0, padx=14, pady=8, cursor="hand2",
            command=lambda: self.search_web("youtube")
        ).pack(side="left")

        bottom_grid4 = tk.Frame(self.page4_frame, bg=self.bg_main)
        bottom_grid4.pack(fill="both", expand=True)

        left_col4 = tk.Frame(bottom_grid4, bg=self.bg_main, width=340)
        left_col4.pack(side="left", fill="y", padx=(0, 16))
        left_col4.pack_propagate(False)

        media_card = tk.Frame(
            left_col4, bg=self.bg_card, padx=16, pady=14,
            highlightbackground=self.border_card, highlightthickness=1
        )
        media_card.pack(fill="x", pady=(0, 14))

        tk.Label(
            media_card, text="🎵 System Media Controls", font=(self.font_title, 10),
            bg=self.bg_card, fg=self.fg_text
        ).pack(anchor="w", pady=(0, 10))

        media_btn_bar = tk.Frame(media_card, bg=self.bg_card)
        media_btn_bar.pack(fill="x")

        media_keys = [
            ("⏮ Prev", VK_MEDIA_PREV_TRACK),
            ("⏯ Play/Pause", VK_MEDIA_PLAY_PAUSE),
            ("⏭ Next", VK_MEDIA_NEXT_TRACK),
        ]
        for idx, (label_txt, code) in enumerate(media_keys):
            tk.Button(
                media_btn_bar, text=label_txt, font=(self.font_title, 9),
                bg="#1E293B", fg=self.fg_text, bd=0, pady=8, cursor="hand2",
                command=lambda k=code: send_key(k)
            ).pack(side="left", fill="x", expand=True, padx=(0 if idx == 0 else 4, 0 if idx == 2 else 4))

        pomo_card = tk.Frame(
            left_col4, bg=self.bg_card, padx=18, pady=14,
            highlightbackground=self.border_card, highlightthickness=1
        )
        pomo_card.pack(fill="both", expand=True)

        tk.Label(
            pomo_card, text="⏱️ Focus Timer (25 Min)", font=(self.font_title, 10),
            bg=self.bg_card, fg=self.fg_text
        ).pack(anchor="w")

        self.lbl_pomodoro = tk.Label(
            pomo_card, text="25:00", font=(self.font_mono, 36, "bold"),
            bg=self.bg_card, fg="#3B82F6"
        )
        self.lbl_pomodoro.pack(pady=(12, 14))

        pomo_btn_frame = tk.Frame(pomo_card, bg=self.bg_card)
        pomo_btn_frame.pack(fill="x")

        self.btn_pomo_start = tk.Button(
            pomo_btn_frame, text="▶ Start", font=(self.font_title, 10),
            bg="#10B981", fg="#FFFFFF", bd=0, pady=8, cursor="hand2",
            command=self.toggle_pomodoro
        )
        self.btn_pomo_start.pack(side="left", fill="x", expand=True, padx=(0, 6))

        tk.Button(
            pomo_btn_frame, text="↺ Reset", font=(self.font_title, 10),
            bg="#1E293B", fg=self.fg_text, bd=0, pady=8, cursor="hand2",
            command=self.reset_pomodoro
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        notes_card = tk.Frame(
            bottom_grid4, bg=self.bg_card, padx=18, pady=14,
            highlightbackground=self.border_card, highlightthickness=1
        )
        notes_card.pack(side="left", fill="both", expand=True)

        notes_top = tk.Frame(notes_card, bg=self.bg_card)
        notes_top.pack(fill="x", pady=(0, 8))

        tk.Label(
            notes_top, text="📝 Quick Notes & To-Do (Auto-Saved)",
            font=(self.font_title, 11), bg=self.bg_card, fg=self.fg_text
        ).pack(side="left")

        tk.Button(
            notes_top, text="Clear", font=(self.font_main, 9),
            bg="#1E293B", fg=self.fg_secondary, bd=0, padx=10, pady=3, cursor="hand2",
            command=self.clear_notes
        ).pack(side="right")

        self.txt_notes = tk.Text(
            notes_card, font=(self.font_main, 10), bg="#0A0D14", fg=self.fg_text,
            insertbackground="#3B82F6", bd=0, padx=12, pady=10, wrap="word",
            highlightthickness=1, highlightbackground="#263042"
        )
        self.txt_notes.pack(fill="both", expand=True)
        self.load_notes()
        self.txt_notes.bind("<KeyRelease>", self.save_notes)

        # BOTTOM FOOTER HINT
        footer_hint = tk.Label(
            main_container,
            text="🖱️ Scroll mouse wheel anywhere or click top tabs to switch between all 4 pages",
            font=(self.font_main, 9),
            bg=self.bg_main,
            fg="#64748B"
        )
        footer_hint.pack(side="bottom", pady=(10, 0))

        self.root.bind_all("<MouseWheel>", self.on_mouse_wheel)
        self.switch_page(0)

        self.update_clocks()
        self.update_hardware()
        self.pomodoro_loop()
        threading.Thread(target=self.nvidia_gpu_worker, daemon=True).start()

    def on_mouse_wheel(self, event):
        if event.widget == self.txt_notes:
            return

        now = time.time()
        if now - self.last_scroll_time < 0.25:
            return
        self.last_scroll_time = now

        if event.delta < 0:
            next_page = (self.active_page + 1) % 4
            self.switch_page(next_page)
        elif event.delta > 0:
            next_page = (self.active_page - 1) % 4
            self.switch_page(next_page)

    def switch_page(self, page_num):
        self.active_page = page_num
        pages = [self.page1_frame, self.page2_frame, self.page3_frame, self.page4_frame]

        for idx, frame in enumerate(pages):
            if idx == page_num:
                frame.pack(fill="both", expand=True)
                self.tab_buttons[idx].config(bg="#3B82F6", fg="#FFFFFF")
            else:
                frame.pack_forget()
                self.tab_buttons[idx].config(bg=self.bg_card, fg=self.fg_secondary)

    # --- WINDOWS CONTROL CENTER HELPERS ---
    def create_control_tile(self, parent, icon, label, is_active, row, col, cmd):
        tile_wrapper = tk.Frame(parent, bg="#1C1F26")
        tile_wrapper.grid(
            row=row, column=col,
            padx=(0 if col == 0 else 6, 0 if col == 2 else 6),
            pady=(0 if row == 0 else 8, 0), sticky="ew"
        )

        bg_col = self.win_blue if is_active else "#2B303B"
        fg_col = "#090B10" if is_active else "#F8FAFC"

        btn = tk.Frame(tile_wrapper, bg=bg_col, height=54, cursor="hand2")
        btn.pack(fill="x")
        btn.pack_propagate(False)

        lbl_icon = tk.Label(btn, text=icon, font=(self.font_main, 14), bg=bg_col, fg=fg_col)
        lbl_icon.pack(side="left", padx=(14, 0))

        lbl_arrow = tk.Label(btn, text="›", font=(self.font_main, 14, "bold"), bg=bg_col, fg=fg_col)
        lbl_arrow.pack(side="right", padx=(0, 12))

        lbl_text = tk.Label(
            tile_wrapper, text=label, font=(self.font_title, 9),
            bg="#1C1F26", fg="#E2E8F0"
        )
        lbl_text.pack(pady=(5, 0))

        for w in [btn, lbl_icon, lbl_arrow, lbl_text]:
            w.bind("<Button-1>", lambda e, command=cmd: command())

        return {"btn": btn, "icon": lbl_icon, "arrow": lbl_arrow, "text": lbl_text}

    def get_wifi_ssid(self):
        try:
            output = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"],
                creationflags=0x08000000,
                stderr=subprocess.DEVNULL,
                timeout=2
            ).decode("utf-8", errors="ignore")
            for line in output.splitlines():
                if "SSID" in line and "BSSID" not in line:
                    parts = line.split(":", 1)
                    if len(parts) > 1 and parts[1].strip():
                        return parts[1].strip()
        except Exception:
            pass
        return "Wi-Fi Connected"

    def get_current_brightness(self):
        try:
            ps_cmd = "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness"
            output = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                creationflags=0x08000000, stderr=subprocess.DEVNULL, timeout=2
            ).decode().strip()
            if output.isdigit():
                return int(output)
        except Exception:
            pass
        return 85

    def set_brightness(self, val):
        level = int(float(val))
        self.lbl_brightness_val.config(text=f"{level}%")
        def apply():
            try:
                ps_cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"
                subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    creationflags=0x08000000
                )
            except Exception:
                pass
        threading.Thread(target=apply, daemon=True).start()

    def set_system_volume(self, val):
        new_level = int(float(val))
        self.lbl_volume_val.config(text=f"{new_level}%")
        diff = new_level - self.last_volume_val
        if diff > 0:
            for _ in range(max(1, abs(diff) // 2)):
                send_key(VK_VOLUME_UP)
        elif diff < 0:
            for _ in range(max(1, abs(diff) // 2)):
                send_key(VK_VOLUME_DOWN)
        self.last_volume_val = new_level

    def open_win_settings(self, uri):
        try:
            os.startfile(uri)
        except Exception:
            pass

    def open_live_captions(self):
        try:
            subprocess.Popen(["livecaptions.exe"])
            self.show_toast("Windows Live Captions launched")
        except Exception:
            self.open_win_settings("ms-settings:easeofaccess-closedcaptioning")

    def open_phone_link(self):
        try:
            os.startfile("ms-phone:")
            self.show_toast("Opening Windows Phone Link...", "#38BDF8")
        except Exception:
            self.open_win_settings("ms-settings:mobile-devices")

    def open_bt_file_transfer(self):
        try:
            subprocess.Popen(["fsquirt.exe"])
            self.show_toast("Bluetooth File Transfer opened")
        except Exception:
            self.open_win_settings("ms-settings:bluetooth")

    # --- 3x3 APP CARDS ---
    def create_3col_app_card(self, parent, icon, title, subtitle, badge, color, cmd, row, col):
        card = tk.Frame(
            parent, bg=self.bg_card, cursor="hand2",
            highlightbackground=self.border_card, highlightthickness=1
        )
        card.grid(
            row=row, column=col,
            padx=(0 if col == 0 else 6, 0 if col == 2 else 6),
            pady=5, sticky="ew"
        )

        top_bar = tk.Frame(card, bg=color, height=3)
        top_bar.pack(fill="x")

        body = tk.Frame(card, bg=self.bg_card, padx=12, pady=10)
        body.pack(fill="both", expand=True)

        top_row = tk.Frame(body, bg=self.bg_card)
        top_row.pack(fill="x")

        lbl_icon = tk.Label(
            top_row, text=icon, font=(self.font_main, 16),
            bg=self.bg_card, fg=self.fg_text
        )
        lbl_icon.pack(side="left")

        lbl_badge = tk.Label(
            top_row, text=badge, font=(self.font_mono, 7, "bold"),
            bg="#0A0D14", fg=color, padx=6, pady=2
        )
        lbl_badge.pack(side="right")

        lbl_title = tk.Label(
            body, text=title, font=(self.font_title, 11),
            bg=self.bg_card, fg=self.fg_text, anchor="w"
        )
        lbl_title.pack(fill="x", pady=(6, 1))

        lbl_sub = tk.Label(
            body, text=subtitle, font=(self.font_main, 9),
            bg=self.bg_card, fg=self.fg_secondary, anchor="w"
        )
        lbl_sub.pack(fill="x")

        widgets = [card, body, top_row, lbl_icon, lbl_badge, lbl_title, lbl_sub]

        def on_click(e):
            cmd()

        def on_enter(e):
            card.configure(bg=self.bg_card_hover, highlightbackground=color)
            for p in [body, top_row, lbl_icon, lbl_title, lbl_sub]:
                p.configure(bg=self.bg_card_hover)

        def on_leave(e):
            card.configure(bg=self.bg_card, highlightbackground=self.border_card)
            for p in [body, top_row, lbl_icon, lbl_title, lbl_sub]:
                p.configure(bg=self.bg_card)

        for w in widgets:
            w.bind("<Button-1>", on_click)
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    # --- PAGE 4 UTILITIES ---
    def search_web(self, engine):
        query = self.entry_search.get().strip()
        if not query:
            return
        encoded = urllib.parse.quote_plus(query)
        if engine == "google":
            webbrowser.open_new_tab(f"https://www.google.com/search?q={encoded}")
            self.show_toast(f"Searching Google: {query}")
        else:
            webbrowser.open_new_tab(f"https://www.youtube.com/results?search_query={encoded}")
            self.show_toast(f"Searching YouTube: {query}", "#EF4444")

    def toggle_pomodoro(self):
        self.pomodoro_running = not self.pomodoro_running
        if self.pomodoro_running:
            self.btn_pomo_start.config(text="⏸ Pause", bg="#F59E0B")
        else:
            self.btn_pomo_start.config(text="▶ Resume", bg="#10B981")

    def reset_pomodoro(self):
        self.pomodoro_running = False
        self.pomodoro_seconds = 25 * 60
        self.lbl_pomodoro.config(text="25:00", fg="#3B82F6")
        self.btn_pomo_start.config(text="▶ Start", bg="#10B981")

    def pomodoro_loop(self):
        if self.pomodoro_running and self.pomodoro_seconds > 0:
            self.pomodoro_seconds -= 1
            mins = self.pomodoro_seconds // 60
            secs = self.pomodoro_seconds % 60
            self.lbl_pomodoro.config(text=f"{mins:02d}:{secs:02d}")
            if self.pomodoro_seconds == 0:
                self.pomodoro_running = False
                self.lbl_pomodoro.config(fg="#10B981")
                self.btn_pomo_start.config(text="▶ Start", bg="#10B981")
                messagebox.showinfo("Time's Up!", "25-minute focus session completed!")
        self.root.after(1000, self.pomodoro_loop)

    def load_notes(self):
        if os.path.exists(self.notes_file):
            try:
                with open(self.notes_file, "r", encoding="utf-8") as f:
                    self.txt_notes.insert("1.0", f.read())
            except Exception:
                pass

    def save_notes(self, event=None):
        try:
            content = self.txt_notes.get("1.0", "end-1c")
            with open(self.notes_file, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception:
            pass

    def clear_notes(self):
        self.txt_notes.delete("1.0", "end")
        self.save_notes()
        self.show_toast("Notes cleared")

    # --- HARDWARE CARDS ---
    def create_hardware_card(self, parent, title, color, col):
        card = tk.Frame(
            parent, bg=self.bg_card, padx=16, pady=14,
            highlightbackground=self.border_card, highlightthickness=1
        )
        card.grid(
            row=0, column=col,
            padx=(0 if col == 0 else 7, 0 if col == 2 else 7),
            sticky="ew"
        )

        top = tk.Frame(card, bg=self.bg_card)
        top.pack(fill="x")

        tk.Label(
            top, text=title, font=(self.font_title, 10),
            bg=self.bg_card, fg=self.fg_secondary
        ).pack(side="left")

        lbl_val = tk.Label(
            top, text="0%", font=(self.font_mono, 13, "bold"),
            bg=self.bg_card, fg=color
        )
        lbl_val.pack(side="right")

        bar_canvas = tk.Canvas(card, height=8, bg="#0A0D14", highlightthickness=0)
        bar_canvas.pack(fill="x", pady=(10, 8))

        lbl_detail = tk.Label(
            card, text="Measuring...", font=(self.font_main, 9),
            bg=self.bg_card, fg=self.fg_secondary, anchor="w"
        )
        lbl_detail.pack(fill="x")

        return {"val": lbl_val, "canvas": bar_canvas, "detail": lbl_detail, "color": color}

    def nvidia_gpu_worker(self):
        nvidia_paths = [
            "nvidia-smi",
            r"C:\Windows\System32\nvidia-smi.exe",
            r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
        ]
        active_smi = None
        for p in nvidia_paths:
            if p == "nvidia-smi" or os.path.exists(p):
                active_smi = p
                break

        while True:
            if active_smi:
                try:
                    output = subprocess.check_output(
                        [
                            active_smi,
                            "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
                            "--format=csv,noheader,nounits"
                        ],
                        creationflags=0x08000000,
                        stderr=subprocess.DEVNULL,
                        timeout=2
                    ).decode().strip()

                    if output:
                        parts = [x.strip() for x in output.splitlines()[0].split(",")]
                        self.gpu_percent = int(float(parts[0]))
                        vram_used = round(float(parts[1]) / 1024, 1)
                        vram_total = round(float(parts[2]) / 1024, 1)
                        temp = parts[3]
                        self.gpu_detail_text = f"VRAM: {vram_used}/{vram_total} GB  •  {temp}°C"
                except Exception:
                    self.gpu_detail_text = "Waiting for NVIDIA Driver"
            else:
                self.gpu_detail_text = "NVIDIA GPU Not Detected"
            time.sleep(1.5)

    def update_hardware(self):
        if self.active_page == 0:
            cpu_pct = psutil.cpu_percent(interval=None)
            self.draw_progress_bar(self.bar_cpu, cpu_pct, f"{psutil.cpu_count()} Logical Cores")

            ram = psutil.virtual_memory()
            used_gb = ram.used / (1024 ** 3)
            total_gb = ram.total / (1024 ** 3)
            self.draw_progress_bar(self.bar_ram, ram.percent, f"{used_gb:.1f} / {total_gb:.1f} GB In Use")

            self.draw_progress_bar(self.bar_gpu, self.gpu_percent, self.gpu_detail_text)

        try:
            battery = psutil.sensors_battery()
            if battery:
                bolt = "⚡" if battery.power_plugged else "🔋"
                self.lbl_battery_status.config(text=f"{bolt} {int(battery.percent)}%")
        except Exception:
            pass

        self.root.after(1500, self.update_hardware)

    def draw_progress_bar(self, widget_dict, percent, detail_txt):
        widget_dict["val"].config(text=f"{int(percent)}%")
        widget_dict["detail"].config(text=detail_txt)
        c = widget_dict["canvas"]
        c.update_idletasks()
        w = c.winfo_width()
        if w > 10:
            c.delete("all")
            filled = int(w * (min(100, max(0, percent)) / 100))
            c.create_rectangle(0, 0, filled, 8, fill=widget_dict["color"], outline="")

    # --- 4 ANALOG CLOCK CARDS ---
    def create_analog_card(self, parent, title, subtitle, accent_color, col):
        card = tk.Frame(
            parent, bg=self.bg_card, padx=12, pady=14,
            highlightbackground=self.border_card, highlightthickness=1
        )
        card.grid(
            row=0, column=col,
            padx=(0 if col == 0 else 6, 0 if col == 3 else 6),
            sticky="nsew"
        )

        lbl_title = tk.Label(
            card, text=title, font=(self.font_title, 10), 
            bg=self.bg_card, fg=self.fg_text
        )
        lbl_title.pack()

        lbl_sub = tk.Label(
            card, text=subtitle, font=(self.font_main, 8), 
            bg=self.bg_card, fg=accent_color
        )
        lbl_sub.pack(pady=(1, 8))

        size = 130
        canvas = tk.Canvas(
            card, width=size, height=size,
            bg=self.bg_card, highlightthickness=0
        )
        canvas.pack()

        lbl_digital = tk.Label(
            card, text="00:00:00", font=(self.font_mono, 16, "bold"), 
            bg=self.bg_card, fg=self.fg_text
        )
        lbl_digital.pack(pady=(10, 0))

        return {"canvas": canvas, "digital": lbl_digital, "color": accent_color, "size": size}

    def draw_analog_clock(self, widget_dict, dt_obj):
        canvas = widget_dict["canvas"]
        color = widget_dict["color"]
        size = widget_dict["size"]
        center = size / 2
        radius = (size / 2) - 5

        canvas.delete("all")

        canvas.create_oval(
            center - radius, center - radius,
            center + radius, center + radius,
            fill="#0C0F16", outline="#263042", width=2
        )

        for i in range(12):
            angle = math.radians(i * 30 - 90)
            inner_len = radius - (9 if i % 3 == 0 else 5)
            outer_len = radius - 2
            x1 = center + inner_len * math.cos(angle)
            y1 = center + inner_len * math.sin(angle)
            x2 = center + outer_len * math.cos(angle)
            y2 = center + outer_len * math.sin(angle)
            thickness = 2.4 if i % 3 == 0 else 1.2
            tick_color = color if i % 3 == 0 else "#475569"
            canvas.create_line(x1, y1, x2, y2, fill=tick_color, width=thickness)

        hour = dt_obj.hour % 12
        minute = dt_obj.minute
        second = dt_obj.second

        hour_angle = math.radians((hour + minute / 60) * 30 - 90)
        canvas.create_line(
            center, center,
            center + (radius * 0.50) * math.cos(hour_angle),
            center + (radius * 0.50) * math.sin(hour_angle),
            fill="#F8FAFC", width=3.4, capstyle=tk.ROUND
        )

        min_angle = math.radians((minute + second / 60) * 6 - 90)
        canvas.create_line(
            center, center,
            center + (radius * 0.72) * math.cos(min_angle),
            center + (radius * 0.72) * math.sin(min_angle),
            fill="#CBD5E1", width=2.2, capstyle=tk.ROUND
        )

        sec_angle = math.radians(second * 6 - 90)
        canvas.create_line(
            center - (radius * 0.18) * math.cos(sec_angle),
            center - (radius * 0.18) * math.sin(sec_angle),
            center + (radius * 0.82) * math.cos(sec_angle),
            center + (radius * 0.82) * math.sin(sec_angle),
            fill=color, width=1.5, capstyle=tk.ROUND
        )

        canvas.create_oval(
            center - 3.5, center - 3.5, center + 3.5, center + 3.5,
            fill=color, outline="#0C0F16", width=1
        )

    def update_clocks(self):
        tr_now = datetime.now(ZoneInfo("Europe/Istanbul"))
        utc_now = datetime.now(ZoneInfo("UTC"))
        bst_now = datetime.now(ZoneInfo("Etc/GMT-1"))
        sf_now = datetime.now(ZoneInfo("America/Los_Angeles"))

        if self.active_page == 0:
            self.draw_analog_clock(self.clock_tr, tr_now)
            self.draw_analog_clock(self.clock_utc, utc_now)
            self.draw_analog_clock(self.clock_bst, bst_now)
            self.draw_analog_clock(self.clock_sf, sf_now)

            self.clock_tr["digital"].config(text=tr_now.strftime("%H:%M:%S"))
            self.clock_utc["digital"].config(text=utc_now.strftime("%H:%M:%S"))
            self.clock_bst["digital"].config(text=bst_now.strftime("%H:%M:%S"))
            self.clock_sf["digital"].config(text=sf_now.strftime("%H:%M:%S"))

        date_str = tr_now.strftime("%d %B %Y  •  %A")
        self.lbl_date.config(text=date_str)

        self.root.after(1000, self.update_clocks)

    def show_toast(self, message, color="#34D399"):
        self.lbl_status_toast.config(text=f"●  {message}", fg=color)
        self.root.after(4500, lambda: self.lbl_status_toast.config(text=""))

    # --- APP LAUNCHERS & PRESETS ---
    def open_gmail(self):
        webbrowser.open_new_tab("https://mail.google.com")
        self.show_toast("Opening Gmail...")

    def open_chrome(self):
        paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")
        ]
        if not self.run_executable(paths):
            webbrowser.open_new_tab("https://www.google.com")
        self.show_toast("Chrome launched")

    def open_roblox(self):
        try:
            os.startfile("roblox-player:")
        except Exception:
            webbrowser.open_new_tab("https://www.roblox.com/home")
        self.show_toast("Launching Roblox...")

    def open_yt_music(self):
        webbrowser.open_new_tab("https://music.youtube.com")
        self.show_toast("Opening YouTube Music...", "#FF0033")

    def open_lunar(self):
        paths = [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Lunar Client\Lunar Client.exe"),
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\lunarclient\Lunar Client.exe"),
            r"C:\Program Files\Lunar Client\Lunar Client.exe"
        ]
        if self.run_executable(paths):
            self.show_toast("Launching Lunar Client...")
        else:
            messagebox.showwarning("Not Found", "Lunar Client was not found in the default directory.")

    def open_modrinth(self):
        paths = [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Modrinth App\Modrinth App.exe"),
            r"C:\Program Files\Modrinth App\Modrinth App.exe"
        ]
        if self.run_executable(paths):
            self.show_toast("Launching Modrinth App...", "#1BD96A")
        else:
            webbrowser.open_new_tab("https://modrinth.com")
            self.show_toast("Opening Modrinth Web...", "#1BD96A")

    def open_discord(self):
        discord_update = os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe")
        if os.path.exists(discord_update):
            subprocess.Popen([discord_update, "--processStart", "Discord.exe"])
        try:
            os.startfile("discord://discord.com/channels/@me")
        except Exception:
            webbrowser.open_new_tab("https://discord.com/channels/@me")
        self.show_toast("Opening Discord...", "#5865F2")

    def open_youtube(self):
        webbrowser.open_new_tab("https://www.youtube.com")
        self.show_toast("Opening YouTube...")

    def open_gemini(self):
        webbrowser.open_new_tab("https://gemini.google.com/app")
        self.show_toast("Opening Gemini AI...", "#38BDF8")

    def launch_gaming_mode(self):
        self.open_discord()
        self.open_roblox()
        self.open_yt_music()
        self.show_toast("Gaming Mode: Discord + Roblox + YT Music launched!", "#10B981")

    def launch_work_mode(self):
        self.open_gmail()
        self.open_gemini()
        self.show_toast("Work Mode: Gmail + Gemini AI launched!", "#3B82F6")

    # --- SYSTEM TOOLS ---
    def measure_ping(self):
        self.show_toast("Testing ping...", "#F59E0B")
        def run_ping():
            try:
                output = subprocess.check_output(
                    ["ping", "-n", "1", "8.8.8.8"],
                    creationflags=0x08000000, timeout=3
                ).decode("utf-8", errors="ignore")
                match = re.search(r"(?:time|süre)[=<](\d+)\s*ms", output, re.IGNORECASE)
                if match:
                    ms = match.group(1)
                    self.root.after(0, lambda: self.show_toast(f"Live Ping (8.8.8.8): {ms} ms", "#10B981"))
                else:
                    self.root.after(0, lambda: self.show_toast("Ping response received", "#10B981"))
            except Exception:
                self.root.after(0, lambda: self.show_toast("Network unreachable", "#EF4444"))
        threading.Thread(target=run_ping, daemon=True).start()

    def open_snipping_tool(self):
        try:
            os.startfile("ms-screenclip:")
            self.show_toast("Snipping Tool started")
        except Exception:
            pass

    def open_explorer(self):
        subprocess.Popen(["explorer.exe"])
        self.show_toast("File Explorer opened")

    def find_rammap(self):
        saved_path = self.settings.get("rammap_path", "")
        if saved_path and os.path.exists(saved_path):
            return saved_path

        user_dir = os.path.expanduser("~")
        search_dirs = [
            self.folder,
            os.path.join(user_dir, "Desktop"),
            os.path.join(user_dir, "Downloads"),
            os.path.join(user_dir, "Documents"),
            r"C:\RAMMap", r"C:\Tools", r"C:\Sysinternals",
            r"C:\Program Files\RAMMap", r"C:\Program Files (x86)\RAMMap",
            r"D:\RAMMap", r"D:\Tools", r"C:\Windows\System32"
        ]
        for d in search_dirs:
            for exe in ["RAMMap64.exe", "RAMMap.exe"]:
                full_path = os.path.join(d, exe)
                if os.path.exists(full_path):
                    self.settings["rammap_path"] = full_path
                    self.save_settings()
                    return full_path
        return None

    def clean_rammap(self):
        found_path = self.find_rammap()
        if not found_path:
            ans = messagebox.askyesno(
                "Locate RAMMap",
                "RAMMap.exe was not found automatically.\nWould you like to select RAMMap.exe manually?"
            )
            if ans:
                selected = filedialog.askopenfilename(
                    title="Select RAMMap.exe", filetypes=[("Executable Files", "*.exe")]
                )
                if selected and os.path.exists(selected):
                    found_path = selected
                    self.settings["rammap_path"] = found_path
                    self.save_settings()
                else:
                    return
            else:
                return

        try:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", found_path, "-Ew", None, 0)
            ctypes.windll.shell32.ShellExecuteW(None, "runas", found_path, "-Et", None, 0)
            self.show_toast("RAMMap cleared memory standby list!", "#10B981")
        except Exception:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", found_path, None, None, 1)

    def copy_clocks(self):
        tr = datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%H:%M")
        utc = datetime.now(ZoneInfo("UTC")).strftime("%H:%M")
        bst = datetime.now(ZoneInfo("Etc/GMT-1")).strftime("%H:%M")
        sf = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%H:%M")
        text = f"TR: {tr} | UTC: {utc} | BST: {bst} | SF: {sf}"
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.show_toast(f"Copied to clipboard: {text}", "#60A5FA")

    def clean_system_temp(self):
        try:
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 1 | 2 | 4)
        except Exception:
            pass
        temp_dir = os.environ.get("TEMP")
        deleted = 0
        if temp_dir and os.path.exists(temp_dir):
            for item in os.listdir(temp_dir):
                path = os.path.join(temp_dir, item)
                try:
                    if os.path.isfile(path) or os.path.islink(path):
                        os.unlink(path)
                        deleted += 1
                    elif os.path.isdir(path):
                        shutil.rmtree(path)
                        deleted += 1
                except Exception:
                    pass
        self.show_toast(f"Cleanup complete ({deleted} temporary items removed)", "#A78BFA")

    def lock_screen(self):
        ctypes.windll.user32.LockWorkStation()

    def run_executable(self, path_list):
        for p in path_list:
            if os.path.exists(p):
                subprocess.Popen([p])
                return True
        return False

if __name__ == "__main__":
    # Verify README.md presence and integrity before booting
    verify_readme()

    root = tk.Tk()
    app = CommandCenter(root)
    root.mainloop()