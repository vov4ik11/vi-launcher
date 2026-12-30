import os
import json
import time
import shutil
import threading
import subprocess
import tempfile
import psutil
import customtkinter as ctk
from tkinter import filedialog, messagebox

CONFIG_FILE = "launcher_config.json"

DEFAULT_CONFIG = {
    "exe_path": "",
    "resolution": "1920x1080",
    "graphics_api": "DirectX 12",
    "high_priority": True,
    "clear_temp": True,
    "all_cores": True,
    "custom_args": ""
}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class GTA6Launcher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("VI LAUNCHER // OPTIMIZED")
        self.geometry("900x540")
        self.resizable(False, False)
        self.configure(fg_color="#0A0A0F")

        self.config_data = self.load_config()
        self.build_ui()
        self.update_stats()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {**DEFAULT_CONFIG, **data}
            except Exception:
                pass
        return DEFAULT_CONFIG.copy()

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, ensure_ascii=False, indent=2)

    def build_ui(self):
        # Верхняя панель
        header = ctk.CTkFrame(self, fg_color="#12121A", height=64, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        title_lbl = ctk.CTkLabel(
            header,
            text="VI LAUNCHER",
            font=("Segoe UI Black", 24),
            text_color="#FF2E93"
        )
        title_lbl.pack(side="left", padx=25)

        subtitle = ctk.CTkLabel(
            header,
            text="VODKA EDITION  •  OPTIMIZED",
            font=("Segoe UI", 12, "bold"),
            text_color="#6E6E8A"
        )
        subtitle.pack(side="left", pady=(4, 0))

        self.stats_lbl = ctk.CTkLabel(
            header,
            text="CPU: --%  |  RAM: --%",
            font=("Consolas", 12),
            text_color="#00F0FF"
        )
        self.stats_lbl.pack(side="right", padx=25)

        # Основной контейнер
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=25, pady=20)

        # Левая колонка — Выбор файла и запуск
        left = ctk.CTkFrame(main, fg_color="#13131D", corner_radius=14, border_width=1, border_color="#252538")
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        ctk.CTkLabel(
            left, text="ФАЙЛ ИГРЫ (.EXE)", font=("Segoe UI", 12, "bold"), text_color="#8E8EA8"
        ).pack(anchor="w", padx=20, pady=(20, 6))

        file_row = ctk.CTkFrame(left, fg_color="transparent")
        file_row.pack(fill="x", padx=20)

        self.path_entry = ctk.CTkEntry(
            file_row,
            placeholder_text="Выбери .exe файл игры...",
            fg_color="#0D0D14",
            border_color="#2A2A40",
            height=38
        )
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        if self.config_data["exe_path"]:
            self.path_entry.insert(0, self.config_data["exe_path"])

        browse_btn = ctk.CTkButton(
            file_row,
            text="Обзор",
            width=85,
            height=38,
            fg_color="#252538",
            hover_color="#34344E",
            command=self.browse_exe
        )
        browse_btn.pack(side="right")

        # Лог / статус
        ctk.CTkLabel(
            left, text="СТАТУС", font=("Segoe UI", 12, "bold"), text_color="#8E8EA8"
        ).pack(anchor="w", padx=20, pady=(22, 6))

        self.status_box = ctk.CTkTextbox(
            left,
            fg_color="#0D0D14",
            border_width=1,
            border_color="#222233",
            text_color="#C8C8E0",
            font=("Consolas", 12),
            height=165
        )
        self.status_box.pack(fill="x", padx=20)
        self.log("Готов к работе. Укажи путь к .exe и нажми «ИГРАТЬ».")

        # Прогресс-бар
        self.progress = ctk.CTkProgressBar(left, progress_color="#FF2E93", fg_color="#1D1D2C", height=6)
        self.progress.pack(fill="x", padx=20, pady=(18, 12))
        self.progress.set(0)

        # Кнопка ИГРАТЬ
        self.play_btn = ctk.CTkButton(
            left,
            text="ИГРАТЬ",
            font=("Segoe UI Black", 18),
            height=54,
            corner_radius=12,
            fg_color="#FF2E93",
            hover_color="#E01F7C",
            text_color="#FFFFFF",
            command=self.start_launch_thread
        )
        self.play_btn.pack(fill="x", padx=20, pady=(4, 20))

        # Правая колонка — Оптимизация и настройки
        right = ctk.CTkFrame(main, width=300, fg_color="#13131D", corner_radius=14, border_width=1, border_color="#252538")
        right.pack(side="right", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        ctk.CTkLabel(
            right, text="ОПТИМИЗАЦИЯ", font=("Segoe UI", 13, "bold"), text_color="#00F0FF"
        ).pack(anchor="w", padx=20, pady=(20, 12))

        self.high_prio_var = ctk.BooleanVar(value=self.config_data["high_priority"])
        ctk.CTkSwitch(
            right, text="Высокий приоритет CPU", variable=self.high_prio_var,
            progress_color="#FF2E93", command=self.sync_settings
        ).pack(anchor="w", padx=20, pady=7)

        self.all_cores_var = ctk.BooleanVar(value=self.config_data["all_cores"])
        ctk.CTkSwitch(
            right, text="Все ядра процессора", variable=self.all_cores_var,
            progress_color="#FF2E93", command=self.sync_settings
        ).pack(anchor="w", padx=20, pady=7)

        self.clear_temp_var = ctk.BooleanVar(value=self.config_data["clear_temp"])
        ctk.CTkSwitch(
            right, text="Очистка Temp перед стартом", variable=self.clear_temp_var,
            progress_color="#FF2E93", command=self.sync_settings
        ).pack(anchor="w", padx=20, pady=7)

        ctk.CTkLabel(
            right, text="РАЗРЕШЕНИЕ", font=("Segoe UI", 11, "bold"), text_color="#8E8EA8"
        ).pack(anchor="w", padx=20, pady=(18, 4))

        self.res_menu = ctk.CTkOptionMenu(
            right,
            values=["1280x720", "1600x900", "1920x1080", "2560x1440", "3840x2160"],
            fg_color="#1D1D2C",
            button_color="#2A2A40",
            command=lambda _: self.sync_settings()
        )
        self.res_menu.set(self.config_data["resolution"])
        self.res_menu.pack(fill="x", padx=20)

        ctk.CTkLabel(
            right, text="GRAPHICS API", font=("Segoe UI", 11, "bold"), text_color="#8E8EA8"
        ).pack(anchor="w", padx=20, pady=(14, 4))

        self.api_menu = ctk.CTkOptionMenu(
            right,
            values=["DirectX 12", "DirectX 11", "Vulkan"],
            fg_color="#1D1D2C",
            button_color="#2A2A40",
            command=lambda _: self.sync_settings()
        )
        self.api_menu.set(self.config_data["graphics_api"])
        self.api_menu.pack(fill="x", padx=20)

        ctk.CTkLabel(
            right, text="ДОП. ПАРАМЕТРЫ ЗАПУСКА", font=("Segoe UI", 11, "bold"), text_color="#8E8EA8"
        ).pack(anchor="w", padx=20, pady=(14, 4))

        self.args_entry = ctk.CTkEntry(
            right,
            placeholder_text="-novid -fullscreen",
            fg_color="#0D0D14",
            border_color="#2A2A40"
        )
        self.args_entry.pack(fill="x", padx=20)
        if self.config_data["custom_args"]:
            self.args_entry.insert(0, self.config_data["custom_args"])

    def log(self, text):
        self.status_box.configure(state="normal")
        self.status_box.insert("end", f"> {text}\n")
        self.status_box.see("end")
        self.status_box.configure(state="disabled")

    def browse_exe(self):
        path = filedialog.askopenfilename(
            title="Выбери исполняемый файл игры",
            filetypes=[("Executable files", "*.exe"), ("All files", "*.*")]
        )
        if path:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, path)
            self.config_data["exe_path"] = path
            self.save_config()
            self.log(f"Файл выбран: {os.path.basename(path)}")

    def sync_settings(self):
        self.config_data["exe_path"] = self.path_entry.get().strip()
        self.config_data["high_priority"] = self.high_prio_var.get()
        self.config_data["all_cores"] = self.all_cores_var.get()
        self.config_data["clear_temp"] = self.clear_temp_var.get()
        self.config_data["resolution"] = self.res_menu.get()
        self.config_data["graphics_api"] = self.api_menu.get()
        self.config_data["custom_args"] = self.args_entry.get().strip()
        self.save_config()

    def update_stats(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.stats_lbl.configure(text=f"CPU: {cpu:.0f}%  |  RAM: {ram:.0f}%")
        except Exception:
            pass
        self.after(1500, self.update_stats)

    def clear_temp_files(self):
        temp_dir = tempfile.gettempdir()
        removed = 0
        for item in os.listdir(temp_dir):
            full_path = os.path.join(temp_dir, item)
            try:
                if os.path.isfile(full_path) or os.path.islink(full_path):
                    os.unlink(full_path)
                    removed += 1
                elif os.path.isdir(full_path):
                    shutil.rmtree(full_path, ignore_errors=True)
                    removed += 1
            except Exception:
                pass
        return removed

    def start_launch_thread(self):
        self.sync_settings()
        exe_path = self.config_data["exe_path"]

        if not exe_path or not os.path.isfile(exe_path):
            messagebox.showerror("Ошибка", "Файл не найден. Выбери корректный .exe файл.")
            return

        self.play_btn.configure(state="disabled", text="ЗАПУСК...")
        threading.Thread(target=self.launch_game, args=(exe_path,), daemon=True).start()

    def launch_game(self, exe_path):
        try:
            self.progress.set(0.25)
            if self.config_data["clear_temp"]:
                self.log("Очистка временных файлов (Temp)...")
                count = self.clear_temp_files()
                self.log(f"Очищено объектов: {count}")

            self.progress.set(0.55)
            args = [exe_path]

            res_w, res_h = self.config_data["resolution"].split("x")
            args.extend([f"-width", res_w, f"-height", res_h])

            api = self.config_data["graphics_api"]
            if api == "DirectX 12":
                args.append("-dx12")
            elif api == "DirectX 11":
                args.append("-dx11")
            elif api == "Vulkan":
                args.append("-vulkan")

            if self.config_data["all_cores"]:
                args.append("-useallavailablecores")
            if self.config_data["high_priority"]:
                args.append("-high")
            if self.config_data["custom_args"]:
                args.extend(self.config_data["custom_args"].split())

            self.log(f"Аргументы: {' '.join(args[1:])}")
            self.progress.set(0.8)

            proc = subprocess.Popen(args, cwd=os.path.dirname(exe_path))

            if self.config_data["high_priority"]:
                time.sleep(0.5)
                try:
                    p = psutil.Process(proc.pid)
                    p.nice(psutil.HIGH_PRIORITY_CLASS)
                    self.log("Приоритет процесса повышен до HIGH.")
                except Exception:
                    self.log("Не удалось повысить приоритет (запусти от админа).")

            self.progress.set(1.0)
            self.log(f"Игра запущена (PID: {proc.pid}). Удачной игры!")
        except Exception as e:
            self.log(f"Ошибка запуска: {e}")
            self.progress.set(0)
        finally:
            self.after(0, lambda: self.play_btn.configure(state="normal", text="ИГРАТЬ"))


if __name__ == "__main__":
    app = GTA6Launcher()
    app.mainloop()