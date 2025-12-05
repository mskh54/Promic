import customtkinter as ctk
from tkinter import filedialog, messagebox
import subprocess
import os
from PIL import Image
import serial.tools.list_ports
import sys
import webbrowser


if os.name == 'nt':  # فقط برای ویندوز
    CREATE_NO_WINDOW = 0x08000000
else:
    CREATE_NO_WINDOW = 0

# ---------------- Helper function ----------------
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS  # وقتی exe ساخته شده
    except Exception:
        base_path = os.path.abspath(".")  # وقتی مستقیم فایل .py اجرا میشه
    return os.path.join(base_path, relative_path)

class STM32ProgrammerFrame(ctk.CTkFrame):
    def __init__(self, master, cli_path, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.cli_path = cli_path
        self.selected_file = ctk.StringVar()

        # ===== Header Image =====
        self.header_image = ctk.CTkImage(Image.open(resource_path("test_images/STM32.png")), size=(400, 120))
        header_label = ctk.CTkLabel(self, image=self.header_image, text="")
        header_label.pack(pady=(10,5))

        # ===== File selection =====
        file_frame = ctk.CTkFrame(self)
        file_frame.pack(fill="x", pady=30, padx=20)
        self.file_entry = ctk.CTkEntry(file_frame, textvariable=self.selected_file)
        self.file_entry.pack(side="left", fill="x", expand=True, padx=5)
        browse_btn = ctk.CTkButton(file_frame, text="Select File", command=self.choose_file)
        browse_btn.pack(side="right", padx=5)

        # ===== Program & Erase Buttons =====
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", pady=(0,10), padx=10)

        program_btn = ctk.CTkButton(button_frame, text="Program", command=self.program_device)
        program_btn.pack(side="left", fill="x", expand=True, padx=5)

        erase_btn = ctk.CTkButton(button_frame, text="Erase Flash", command=self.erase_flash, fg_color="red")
        erase_btn.pack(side="right", fill="x", expand=True, padx=5)

        # ===== Log Textbox =====
        self.log_textbox = ctk.CTkTextbox(self)
        self.log_textbox.pack(fill="both", expand=True, pady=10, padx=20)
        self.log_textbox.focus_set()
        self.log_textbox.bind("<Control-c>", self.copy_selected_text)
        self.log_textbox.bind("<Control-C>", self.copy_selected_text)

        self.log_textbox.tag_config("COMPLET", foreground="green")
        self.log_textbox.tag_config("stderr", foreground="red")
        self.log_textbox.tag_config("info", foreground="cyan")

        # ===== Clear Log Button =====
        clear_btn = ctk.CTkButton(self, text="Clear Log", command=self.clear_log)
        clear_btn.pack(fill="x", pady=(0,20), padx=20)

    # ---------------- Helper Methods ----------------
    def choose_file(self):
        # file_path = filedialog.askopenfilename(filetypes=[("HEX files", "*.hex"), ("BIN files", "*.bin")])
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("BIN and HEX files", "*.bin *.hex"),
                ("BIN files", "*.bin"),
                ("HEX files", "*.hex"),
                ("All files", "*.*")
            ]
        )

        if file_path:
            self.selected_file.set(file_path)

    def copy_selected_text(self, event=None):
        try:
            selected = self.log_textbox.get("sel.first", "sel.last")
            self.clipboard_clear()
            self.clipboard_append(selected)
        except:
            pass

    def clear_log(self):
        self.log_textbox.delete("1.0", "end")

    def run_command(self, command, success_msg, error_msg):
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.insert("end", f"Running command:\n{' '.join(command)}\n\n", "info")
        self.log_textbox.see("end")
        self.update()

        try:
            # process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=CREATE_NO_WINDOW  # جلوگیری از باز شدن ترمینال
            )

            for line in iter(process.stdout.readline, ''):
                if line:
                    tag = "stdout"
                    if "error" in line.lower() or "fail" in line.lower():
                        tag = "stderr"
                    self.log_textbox.insert("end", line, tag)
                    self.log_textbox.see("end")
                    self.update()
            process.wait()

            if process.returncode == 0:
                self.log_textbox.insert("end", f"✅ {success_msg}\n", "COMPLET")
                messagebox.showinfo("Success", success_msg)
            else:
                self.log_textbox.insert("end", f"❌ {error_msg}\n", "stderr")
                messagebox.showerror("Error", error_msg)

        except Exception as e:
            self.log_textbox.insert("end", str(e), "stderr")
            messagebox.showerror("Error", str(e))

    def program_device(self):
        if not self.selected_file.get():
            messagebox.showwarning("Warning", "Please select HEX/BIN file!")
            return

        file_path = self.selected_file.get()

        # اگر فایل bin بود باید آدرس شروع بدیم
        if file_path.lower().endswith(".bin"):
            command = [
                resource_path(self.cli_path),
                "-c", "port=SWD", "freq=4000",
                "-w", file_path, "0x08000000",
                "-v", "-rst"
            ]
        else:  # فایل hex
            command = [
                resource_path(self.cli_path),
                "-c", "port=SWD", "freq=4000",
                "-w", file_path,
                "-v", "-rst"
            ]

        self.run_command(command, "Programming completed ✅", "Programming failed ❌")

    # ---------------- Erase Flash ----------------
    def erase_flash(self):
        command = [
            resource_path(self.cli_path),
            "-c", "port=SWD", "freq=4000",
            "-e", "all"
        ]
        self.run_command(command, "Flash erased successfully ✅", "Flash erase failed ❌")



# ---------------- ESP Programmer Frame ----------------
class ESPProgrammerFrame(ctk.CTkFrame):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.selected_bootloader = ctk.StringVar()
        self.selected_OTA = ctk.StringVar()
        self.selected_partition = ctk.StringVar()
        self.selected_firmware = ctk.StringVar()
        self.selected_spiffs = ctk.StringVar()

        self.selected_spiffs_addr = ctk.StringVar()
        self.selected_port = ctk.StringVar()
        self.selected_chip = ctk.StringVar(value="ESP32")
        self.selected_baud = ctk.StringVar(value="921600")

        # ===== Header Image =====
        self.header_image = ctk.CTkImage(Image.open(resource_path("test_images/espressif-seeklogo.png")), size=(600, 100))
        header_label = ctk.CTkLabel(self, image=self.header_image, text="")
        header_label.pack(pady=(10,5))

        # ===== Settings (Chip, Baudrate, Port + Refresh) =====
        self.config_frame = ctk.CTkFrame(self)
        self.config_frame.pack(fill="x", pady=25, padx=20)

        ctk.CTkLabel(self.config_frame, text="Chip:").pack(side="left", padx=(5,2))
        self.chip_menu = ctk.CTkOptionMenu(self.config_frame, variable=self.selected_chip, values=["ESP8266", "ESP32"])
        self.chip_menu.pack(side="left", padx=(0,15))

        ctk.CTkLabel(self.config_frame, text="Baudrate:").pack(side="left", padx=(5,2))
        self.baud_menu = ctk.CTkOptionMenu(self.config_frame, variable=self.selected_baud, values=[ "9600","115200",  "460800", "921600"])
        self.baud_menu.pack(side="left", padx=(0,15))

        ctk.CTkLabel(self.config_frame, text="Port:").pack(side="left", padx=(5,2))
        self.port_menu = ctk.CTkOptionMenu(self.config_frame, variable=self.selected_port, values=self.get_ports())
        self.port_menu.pack(side="left", fill="x", expand=True, padx=5)

        refresh_btn = ctk.CTkButton(self.config_frame, text="🔄 Refresh", width=80, command=self.refresh_ports)
        refresh_btn.pack(side="left", padx=5)

        # ================= FILE SELECTORS =================
        self.create_file_selector("  Bootloader", self.selected_bootloader, self.choose_bootloader)
        self.create_file_selector("   Partition   ", self.selected_partition, self.choose_partition)
        self.create_file_selector("  OTA Data  ", self.selected_OTA, self.choose_OTA)
        self.create_file_selector("  Firmware  ", self.selected_firmware, self.choose_firmware)

        # ===== SPIFFS Selection + Address in same row =====
        self.spiffs_frame = ctk.CTkFrame(self)
        self.spiffs_frame.pack(fill="x", pady=5, padx=20)
        ctk.CTkLabel(self.spiffs_frame, text="SPIFFS Address:").pack(side="left", padx=(5,2))
        self.spiffs_addr_entry = ctk.CTkEntry(self.spiffs_frame, textvariable=self.selected_spiffs_addr, width=100)
        self.spiffs_addr_entry.pack(side="left", padx=(0,5))
        ctk.CTkLabel(self.spiffs_frame, text="SPIFFS File:").pack(side="left", padx=(5,2))
        self.spiffs_entry = ctk.CTkEntry(self.spiffs_frame, textvariable=self.selected_spiffs)
        self.spiffs_entry.pack(side="left", fill="x", expand=True, padx=10)
        browse_spiffs = ctk.CTkButton(self.spiffs_frame, text="Select File", command=self.choose_spiffs)
        # browse_spiffs.pack(side="right", padx=5)
        browse_spiffs.pack(side="right")

        # ===== Program Button =====
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", pady=(0,10), padx=10)

        program_btn = ctk.CTkButton(button_frame, text="Program", command=self.program_device)
        program_btn.pack(side="left", fill="x", expand=True, padx=5)

        erase_btn = ctk.CTkButton(button_frame, text="Erase Flash", command=self.erase_flash, fg_color="red")
        erase_btn.pack(side="right", fill="x", expand=True, padx=5)

        # ===== Log Textbox =====
        self.log_textbox = ctk.CTkTextbox(self)
        self.log_textbox.pack(fill="both", expand=True, pady=10, padx=20)
        self.log_textbox.focus_set()
        self.log_textbox.bind("<Control-c>", self.copy_selected_text)
        self.log_textbox.bind("<Control-C>", self.copy_selected_text)

        self.log_textbox.tag_config("COMPLET", foreground="green")
        self.log_textbox.tag_config("stderr", foreground="red")
        self.log_textbox.tag_config("info", foreground="cyan")

        # ===== Clear Log Button =====
        clear_btn = ctk.CTkButton(self, text="Clear Log", command=self.clear_log)
        clear_btn.pack(fill="x", pady=(0,10), padx=20)

        # Apply initial theme colors
        # self.update_theme_colors()

    # ---------------- Helper Methods ----------------
    def get_ports(self):
        ports = [port.device for port in serial.tools.list_ports.comports()]
        return ports if ports else ["No Ports"]

    def copy_selected_text(self, event=None):
        try:
            selected = self.log_textbox.get("sel.first", "sel.last")
            self.clipboard_clear()
            self.clipboard_append(selected)
        except:
            pass


    def refresh_ports(self):
        ports = self.get_ports()
        self.port_menu.configure(values=ports)
        if ports:
            self.log_textbox.insert("end", f"⚡ Ports refreshed: {', '.join(ports)}\n", "info")
            self.log_textbox.see("end")
            self.update()

    # =====================================================
    #   FILE PICKERS
    # =====================================================
    def create_file_selector(self, label, var, command):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(frame, text=f"{label}").pack(side="left")
        ctk.CTkEntry(frame, textvariable=var, width=350).pack(side="left",fill="x", expand=True, padx=10)
        ctk.CTkButton(frame, text="Select", command=command).pack(side="right")


    def choose_firmware(self):
        f = filedialog.askopenfilename(filetypes=[("BIN Files", "firmware*.bin")])
        if f: self.selected_firmware.set(f)

    def choose_bootloader(self):
        f = filedialog.askopenfilename(filetypes=[("BIN Files", "bootloader*.bin")])
        if f: self.selected_bootloader.set(f)

    def choose_OTA(self):
        f = filedialog.askopenfilename(filetypes=[("BIN Files", "*.bin")])
        if f: self.selected_OTA.set(f)

    def choose_partition(self):
        f = filedialog.askopenfilename(filetypes=[("BIN Files", "partition*.bin")])
        if f: self.selected_partition.set(f)

    def choose_spiffs(self):
        file_path = filedialog.askopenfilename(filetypes=[("BIN files", "spiffs*.bin")])
        if file_path:
            self.selected_spiffs.set(file_path)

    def clear_log(self):
        self.log_textbox.delete("1.0", "end")

    def erase_flash(self):
        self.clear_log()
        chip = self.selected_chip.get()
        port = self.selected_port.get()

        available_ports = self.get_ports()
        if not port or port == "No Ports":
            if available_ports == "No Ports" :
                messagebox.showwarning("Warning", "No COM ports found!")
                return
            else:
                port = available_ports[0]
                self.log_textbox.insert("end", f"⚡ No port selected, using {port} automatically.\n", "info")
                self.log_textbox.see("end")
                self.update()

        cmd = [
        "python", "-u", "-m", "esptool",
        "--chip", chip.lower(),
        "--port", port,
        "erase-flash"
        ]

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=0,
                creationflags=CREATE_NO_WINDOW
            )

            # --- حلقه خواندن زنده خروجی ---
            for line in iter(process.stdout.readline, ''):
                if line.strip():
                    tag = "stdout"
                    low = line.lower()

                    if "error" in low or "failed" in low:
                        tag = "stderr"
                    elif "done" in low or "success" in low:
                        tag = "success"

                    self.log_textbox.insert("end", line, tag)
                    self.log_textbox.see("end")
                    self.update()  # به‌روز کردن GUI برای نمایش آنی

            process.stdout.close()
            return_code = process.wait()  # ❗ خارج از حلقه قرار می‌گیرد

            # --- بررسی نتیجه ---
            if return_code != 0:
                self.log_textbox.insert("end", "❌ erase_flash failed\n", "stderr")
                self.log_textbox.see("end")
                messagebox.showerror("Error", "erase_flash failed ❌")
            else:
                self.log_textbox.insert("end", "✅ erase_flash completed successfully\n", "COMPLET")
                self.log_textbox.see("end")

        except Exception as e:
            self.log_textbox.insert("end", f"❌ Error: {e}\n", "stderr")
            messagebox.showerror("Error", str(e))
    
    def program_device(self):
        self.clear_log()
        chip = self.selected_chip.get()
        port = self.selected_port.get()
        baud = self.selected_baud.get()
        firmware = self.selected_firmware.get()
        spiffs = self.selected_spiffs.get()
        spiffs_addr = self.selected_spiffs_addr.get()

        # Auto-select port if not chosen
        available_ports = self.get_ports()
        if not port or port == "No Ports":
            if available_ports == "No Ports" :
                messagebox.showwarning("Warning", "No COM ports found!")
                return
            else:
                port = available_ports[0]
                self.log_textbox.insert("end", f"⚡ No port selected, using {port} automatically.\n", "info")
                self.log_textbox.see("end")
                self.update()
         
        # لیست نهایی شامل فلش‌های پشت‌سرهم
        flash_args = []

        # ============= ESP32 =============
        if chip == "ESP32":

            # Bootloader
            if self.selected_bootloader.get():
                flash_args += ["0x1000", self.selected_bootloader.get()]
            else:
                messagebox.showwarning("Warning"," bootloader files dont selected!")
                return
            # Partition
            if self.selected_partition.get():
                flash_args += ["0x8000", self.selected_partition.get()]
            else:
                messagebox.showwarning("Warning", " partition files dont selected!")
                return

            # OTA
            if self.selected_OTA.get():
                flash_args += ["0xE000", self.selected_OTA.get()]

            # Firmware
            if firmware:
                flash_args += ["0x10000", firmware]

            # SPIFFS
            if spiffs:
                addr = spiffs_addr if spiffs_addr else "0x290000"
                flash_args += [addr, spiffs]

        # ============= ESP8266 =============
        else:
            # # Bootloader ESP8266
            # if self.selected_bootloader.get():
            #     flash_args += ["0x00000", self.selected_bootloader.get()]

            # Firmware
            if firmware:
                flash_args += ["0x00000", firmware]

            # SPIFFS
            if spiffs:
                addr = spiffs_addr if spiffs_addr else "0x7C000"
                flash_args += [addr, spiffs]

        # اگر هیچ فایلی انتخاب نشده بود
        if not flash_args:
            messagebox.showwarning("Warning","No files selected!")
            return

        # اجرای یک‌بارِ esptool با همه فایل‌ها
        cmd = [
            "python", "-u", "-m", "esptool",
            "--chip", chip.lower(),
            "--port", port,
            "--baud", baud,
            "write-flash", "-z"
        ] + flash_args

        self.log_textbox.insert("end", f"Running command:\n{' '.join(cmd)}\n\n", "info")
        self.log_textbox.see("end")
        self.update()

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=0,
                creationflags=CREATE_NO_WINDOW
            )

            # --- حلقه خواندن زنده خروجی ---
            for line in iter(process.stdout.readline, ''):
                if line.strip():
                    tag = "stdout"
                    low = line.lower()

                    if "error" in low or "failed" in low:
                        tag = "stderr"
                    elif "done" in low or "success" in low:
                        tag = "success"

                    self.log_textbox.insert("end", line, tag)
                    self.log_textbox.see("end")
                    self.update()  # به‌روز کردن GUI برای نمایش آنی

            process.stdout.close()
            return_code = process.wait()  # ❗ خارج از حلقه قرار می‌گیرد

            # --- بررسی نتیجه ---
            if return_code != 0:
                self.log_textbox.insert("end", "❌ Programming failed\n", "stderr")
                self.log_textbox.see("end")
                messagebox.showerror("Error", "Programming failed ❌")
            else:
                self.log_textbox.insert("end", "✅ Programming completed successfully\n", "COMPLET")
                self.log_textbox.see("end")

        except Exception as e:
            self.log_textbox.insert("end", f"❌ Error: {e}\n", "stderr")
            messagebox.showerror("Error", str(e))




class SerialMonitorFrame(ctk.CTkFrame):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.ser = None
        self.serial_connected = False

        self.selected_port = ctk.StringVar()
        self.selected_baud = ctk.StringVar(value="115200")

        top_frame = ctk.CTkFrame(self)
        top_frame.pack(fill="x", pady=10, padx=10)

        ctk.CTkLabel(top_frame, text="Port:").pack(side="left", padx=(5,2))
        self.port_menu = ctk.CTkOptionMenu(top_frame, variable=self.selected_port, values=self.get_ports())
        self.port_menu.pack(side="left", fill="x", expand=True, padx=(0,5))

        refresh_btn = ctk.CTkButton(top_frame, text="🔄 Refresh", width=80, command=self.refresh_ports)
        refresh_btn.pack(side="left", padx=5)
        self.common_baudrates = [
            "300", "1200", "2400", "4800", "9600", "14400", "19200", "28800",
            "38400", "57600", "115200", "128000", "230400", "256000", "460800", "921600"
        ]
        ctk.CTkLabel(top_frame, text="Baudrate:").pack(side="left", padx=(5,2))
        self.baud_menu = ctk.CTkOptionMenu(top_frame, variable=self.selected_baud, values=self.common_baudrates)
        self.baud_menu.pack(side="left", padx=(0,5))

        self.connect_btn = ctk.CTkButton(top_frame, text="Connect", command=self.toggle_connection)
        self.connect_btn.pack(side="left", padx=5)

        self.log_textbox = ctk.CTkTextbox(self)
        self.log_textbox.pack(fill="both", expand=True, pady=10, padx=10)
        self.log_textbox.focus_set()
        self.log_textbox.bind("<Control-c>", self.copy_selected_text)
        self.log_textbox.bind("<Control-C>", self.copy_selected_text)

        self.log_textbox.tag_config("info", foreground="Green")
        self.log_textbox.tag_config("errore", foreground="Red")
        self.log_textbox.tag_config("sent", foreground="Blue")

        send_frame = ctk.CTkFrame(self)
        send_frame.pack(fill="x", pady=5, padx=10)
        self.send_entry = ctk.CTkEntry(send_frame)
        self.send_entry.pack(side="left", fill="x", expand=True, padx=(0,5))
        send_btn = ctk.CTkButton(send_frame, text="Send", command=self.send_data)
        send_btn.pack(side="left", padx=5)
        clear_btn = ctk.CTkButton(send_frame, text="Clear Log", command=self.clear_log)
        clear_btn.pack(side="left", padx=5)

        self.after(100, self.read_serial)

    def get_ports(self):
        ports = [port.device for port in serial.tools.list_ports.comports()]
        return ports if ports else ["No Ports"]

    def copy_selected_text(self, event=None):
        try:
            selected = self.log_textbox.get("sel.first", "sel.last")
            self.clipboard_clear()
            self.clipboard_append(selected)
        except:
            pass

    def refresh_ports(self):
        ports = self.get_ports()
        self.port_menu.configure(values=ports)
        if ports:
            self.log_textbox.insert("end", f"⚡ Ports refreshed: {', '.join(ports)}\n", "info")
            self.log_textbox.see("end")
            self.update()

    def toggle_connection(self):
        if not self.serial_connected:
            port = self.selected_port.get()
            baud = self.selected_baud.get()
            if port == "No Ports":
                messagebox.showwarning("Warning", "No COM port selected!")
                return
            try:
                self.ser = serial.Serial(port, baudrate=int(baud), timeout=0.1)
                self.serial_connected = True
                self.connect_btn.configure(text="Disconnect", fg_color="red")
                self.log_textbox.insert("end", f"⚡ Connected to {port} at {baud} baud\n", "info")
                self.log_textbox.see("end")
            except Exception as e:
                messagebox.showerror("Error", str(e))
        else:
            if self.ser and self.ser.is_open:
                self.ser.close()
            self.serial_connected = False
            self.connect_btn.configure(text="Connect", fg_color="Green")

            self.log_textbox.insert("end", "⚡ Disconnected\n", "info")
            self.log_textbox.see("end")

    def send_data(self):
        if self.serial_connected and self.ser and self.ser.is_open:
            data = self.send_entry.get()
            if data:
                self.ser.write(data.encode())
                self.log_textbox.insert("end", f"Sent: {data}\n", "sent")
                self.send_entry.delete(0, "end")
                self.log_textbox.see("end")
        else:
            messagebox.showwarning("Warning", "Serial not connected!")

    def read_serial(self):
        if self.serial_connected and self.ser and self.ser.in_waiting:
            try:
                data = self.ser.read(self.ser.in_waiting).decode(errors="ignore")
                if data:
                    self.log_textbox.insert("end", data, "transparent")
                    self.log_textbox.see("end")
            except Exception as e:
                self.log_textbox.insert("end", f"Error reading serial: {str(e)}\n", "errore")
                self.log_textbox.see("end")
        self.after(100, self.read_serial)

    def clear_log(self):
        self.log_textbox.delete("1.0", "end")

class HomeFrame(ctk.CTkFrame):
    def __init__(self, master, large_image_path, github_icon_path, version="v1.0"):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        
        # Grid configuration
        self.grid_rowconfigure(0, weight=0)   # عکس
        self.grid_rowconfigure(1, weight=0)   # توضیحات
        self.grid_rowconfigure(2, weight=1)   # فضای خالی برای هل دادن فوتر به پایین
        self.grid_columnconfigure(0, weight=1)

        # ===== تصویر خوش‌آمد =====
        if os.path.exists(large_image_path):
            self.large_image = ctk.CTkImage(Image.open(large_image_path), size=(500, 150))
        else:
            self.large_image = None
        home_label = ctk.CTkLabel(self, text="", image=self.large_image)
        home_label.grid(row=0, column=0, padx=20, pady=(20,10))

        # ===== متن توضیحی =====
        home_text = ctk.CTkLabel(
            self,
            text=(
                f"Welcome to Promic Version:{version} \n\n"
                "STM32 Programmer:\n"
                "- Select a HEX or BIN file and flash it to your STM32 device via SWD.\n"
                "- Verify and reset the device automatically.\n"
                "- Erase the flash memory if needed.\n"
                "- View detailed logs of programming operations.\n\n"
                "ESP Programmer:\n"
                "- Supports both ESP32 and ESP8266.\n"
                "- Select firmware and optional SPIFFS files.\n"
                "- Choose the correct COM port and baudrate.\n"
                "- Program the device and monitor progress in real-time.\n\n"
                "Serial Monitor:\n"
                "- Connect to any serial device via COM port.\n"
                "- Set baudrate and send/receive custom commands.\n"
                "- View live data logs and clear them when necessary.\n"
                "- Monitor connection status and reconnect as needed."
            ),
            font=ctk.CTkFont(size=14),
            justify="left"
        )
        home_text.grid(row=1, column=0, padx=20, pady=(0,10), sticky="w")

        # ===== فوتر =====
        footer_frame = ctk.CTkFrame(self, fg_color="transparent")
        footer_frame.grid(row=2, column=0, sticky="s")

        # # ورژن نرم‌افزار
        # version_label = ctk.CTkLabel(
        #     footer_frame,
        #     text=f"Version: {version} \t",
        #     font=ctk.CTkFont(size=14, slant="italic")
        # )
        # version_label.pack(side="left", padx=(0,10))

        # لینک گیت‌هاب با آیکون
        github_url = "https://github.com/mskh54/Promic"  # لینک خودتان را اینجا بگذارید
        if os.path.exists(github_icon_path):
            github_icon = ctk.CTkImage(Image.open(github_icon_path), size=(20,20))
        else:
            github_icon = None

        github_label = ctk.CTkLabel(
            footer_frame,
            text="GitHub Repository",
            image=github_icon,
            compound="left",
            text_color="cyan",
            cursor="hand2",
            font=ctk.CTkFont(size=14)
        )
        github_label.pack(side="left")
        github_label.bind("<Button-1>", lambda e: webbrowser.open_new(github_url))

                # فوتر
        self.home_footer = ctk.CTkLabel(
            self,
            text="Design by Mohammad Sadegh Khodadadi ",
            font=ctk.CTkFont(size=13, slant="italic")
        )
        self.home_footer.grid(row=3, column=0, padx=20, pady=(10,20), sticky="s")

# ---------------- Main App ----------------
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Promic")
        self.geometry("900x600")

        # icon_path = os.path.join(os.path.dirname(__file__), "test_images", "app_icon.ico")
        self.iconbitmap(resource_path("test_images/app_icon.ico"))
        # Grid layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        ctk.set_appearance_mode("Dark")  # تم پیش‌فرض Dark

        # Images
        # image_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "test_images")
        # self.logo_image = ctk.CTkImage(Image.open(os.path.join(image_path, "microcontroller.png")), size=(26, 26))
        self.large_test_image = ctk.CTkImage(Image.open(resource_path("test_images/welcom.png")), size=(500, 150))
        self.image_icon_HOME = ctk.CTkImage(Image.open(resource_path("test_images/home_dark.png")), size=(20, 20))
        self.image_icon_STM = ctk.CTkImage(Image.open(resource_path("test_images/STM1.png")), size=(20, 20))
        self.image_icon_ESP = ctk.CTkImage(Image.open(resource_path("test_images/esp.png")), size=(25, 25))
        self.image_icon_serial = ctk.CTkImage(Image.open(resource_path("test_images/serial.png")), size=(25, 25))


        # Sidebar
        self.navigation_frame = ctk.CTkFrame(self, corner_radius=0)
        self.navigation_frame.grid(row=0, column=0, sticky="nsew")
        self.navigation_frame.grid_rowconfigure(5, weight=1)

        self.navigation_frame_label = ctk.CTkLabel(self.navigation_frame, text="  MENU",
                                                   compound="left", font=ctk.CTkFont(size=15, weight="bold"))
        self.navigation_frame_label.grid(row=0, column=0, padx=20, pady=20)

        self.home_button = ctk.CTkButton(self.navigation_frame, text="Home",image=self.image_icon_HOME, command=self.home_button_event ,anchor="w")
        self.home_button.grid(row=1, column=0, sticky="w", padx=5, pady=5)

        self.frame_2_button = ctk.CTkButton(self.navigation_frame, text="STM32 Programmer",image=self.image_icon_STM, command=self.frame_2_button_event,anchor="w")
        self.frame_2_button.grid(row=2, column=0, sticky="w", padx=5, pady=5)

        self.frame_3_button = ctk.CTkButton(self.navigation_frame, text="ESP Programer",image=self.image_icon_ESP, command=self.frame_3_button_event,anchor="w")
        self.frame_3_button.grid(row=3, column=0, sticky="w", padx=5, pady=5)

        self.frame_4_button = ctk.CTkButton(self.navigation_frame, text="Serial Monitor",image=self.image_icon_serial, command=self.frame_4_button_event,anchor="w")
        self.frame_4_button.grid(row=4, column=0, sticky="w", padx=5, pady=5)

        self.appearance_mode_menu = ctk.CTkOptionMenu(self.navigation_frame, values=["Dark", "Light", "System"],
                                                      command=self.change_appearance_mode_event)
        self.appearance_mode_menu.grid(row=6, column=0, padx=20, pady=20, sticky="s")

        # --- Frames ---

        # مسیرها
        large_image_path =resource_path("test_images/welcom.png") 
        github_icon_path =resource_path("test_images/github.png") 

        # جایگزین Home Frame
        self.home_frame = HomeFrame(self, large_image_path, github_icon_path, version="1.1.0")
        self.home_frame.grid(row=0, column=1, sticky="nsew")

        # STM32 Programmer Frame (frame_2)

        CLI_PATH = resource_path("bin/STM32_Programmer_CLI.exe")

        self.second_frame = STM32ProgrammerFrame(self, CLI_PATH)

        # Frame 3
        self.third_frame = ESPProgrammerFrame(self)

        self.four_frame = SerialMonitorFrame(self)

        # اتصال کلید P به start_program
        self.bind("<p>", lambda event: self.third_frame.program_device())
        self.bind("<P>", lambda event: self.third_frame.program_device())

        self.bind("<F8>", lambda event: self.second_frame.program_device())

        # Default frame
        self.select_frame_by_name("home")

    def select_frame_by_name(self, name):
        self.home_button.configure(fg_color=("gray75", "gray25") if name == "home" else "transparent")
        self.frame_2_button.configure(fg_color=("gray75", "gray25") if name == "frame_2" else "transparent")
        self.frame_3_button.configure(fg_color=("gray75", "gray25") if name == "frame_3" else "transparent")
        self.frame_4_button.configure(fg_color=("gray75", "gray25") if name == "frame_4" else "transparent")

        self.home_frame.grid_forget()
        self.second_frame.grid_forget()
        self.third_frame.grid_forget()
        self.four_frame.grid_forget()

        if name == "home":
            self.home_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "frame_2":
            self.second_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "frame_3":
            self.third_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "frame_4":
            self.four_frame.grid(row=0, column=1, sticky="nsew")

    def home_button_event(self):
        self.select_frame_by_name("home")

    def frame_2_button_event(self):
        self.select_frame_by_name("frame_2")

    def frame_3_button_event(self):
        self.select_frame_by_name("frame_3")

    def frame_4_button_event(self):
        self.select_frame_by_name("frame_4")

    def change_appearance_mode_event(self, new_appearance_mode):
        ctk.set_appearance_mode(new_appearance_mode)
        
    


if __name__ == "__main__":
    app = App()
    app.mainloop()
