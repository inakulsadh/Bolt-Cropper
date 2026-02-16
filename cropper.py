import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import fitz  # PyMuPDF
import os
import webbrowser 

# --- Configuration ---
ctk.set_appearance_mode("Dark")
ACCENT_RED = "#D32F2F"       # Primary Button
HOVER_RED = "#B71C1C"        # Hover State
DARK_RED_CROP = "#8B0000"    # Crop Box Outline
BMC_YELLOW = "#FFDD00"       # Buy Me a Coffee Brand Color
SIDEBAR_COLOR = "#1a1a1a"    
MAIN_BG = "#242424"          

class MultiCropperRed(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("♦ Bolt Cropper")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        # --- YOUR LINK HERE ---
        self.bmc_link = "https://www.buymeacoffee.com/nakulsadh" 
        
        # Data Attributes
        self.mode = None            
        self.doc = None             
        self.image_paths = []       
        self.current_index = 0      
        self.total_items = 0
        
        self.image = None
        self.tk_image = None
        self.output_folder = None
        self.zoom = 1.3  # Bumped to 1.3 for crisper PDF text
        
        self.start_x = 0
        self.start_y = 0
        self.rect_id = None

        self.create_layout()
        self.welcome_message() # <--- Load Tutorial at startup

    def create_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ================= SIDEBAR =================
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color=SIDEBAR_COLOR)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # Logo
        self.logo_label = ctk.CTkLabel(self.sidebar, text="BOLT CROPPER", 
                                     font=ctk.CTkFont(size=22, weight="bold"),
                                     text_color=ACCENT_RED)
        self.logo_label.pack(padx=20, pady=(30, 20))

        # Controls
        self.btn_open = ctk.CTkButton(self.sidebar, text="📂 OPEN FILE(S)", height=45,
                                      font=ctk.CTkFont(weight="bold"),
                                      fg_color=ACCENT_RED, 
                                      hover_color=HOVER_RED,
                                      command=self.open_files)
        self.btn_open.pack(padx=20, pady=15, fill="x")

        self.btn_folder = ctk.CTkButton(self.sidebar, text="💾 OUTPUT FOLDER", height=45,
                                        font=ctk.CTkFont(weight="bold"),
                                        fg_color="transparent", 
                                        border_width=2, 
                                        border_color=ACCENT_RED,
                                        text_color=("gray10", "#E0E0E0"),
                                        hover_color=HOVER_RED,
                                        command=self.select_folder)
        self.btn_folder.pack(padx=20, pady=(0, 20), fill="x")

        # Log Area
        ctk.CTkLabel(self.sidebar, text="SESSION LOG", anchor="w", 
                     text_color="gray", font=("Arial", 10, "bold")).pack(padx=25, pady=(10, 5), fill="x")
        
        self.log_box = ctk.CTkTextbox(self.sidebar, text_color="#FFCDD2", 
                                      fg_color="#111111",
                                      font=("Consolas", 11), activate_scrollbars=True)
        self.log_box.pack(padx=15, pady=5, fill="both", expand=True)
        self.log_box.configure(state="disabled") 

        # --- BOTTOM SECTION (Status + BMC) ---
        
        # Buy Me A Coffee Button
        self.btn_bmc = ctk.CTkButton(self.sidebar, text="🍶 Buy me something", height=40,
                                     font=ctk.CTkFont(weight="bold"),
                                     fg_color=BMC_YELLOW,
                                     text_color="black",        
                                     hover_color="#FFEA00",     
                                     command=self.open_bmc)
        self.btn_bmc.pack(side="bottom", padx=20, pady=20, fill="x")

        # Status Label
        self.lbl_status = ctk.CTkLabel(self.sidebar, text="Ready", 
                                       text_color="gray", font=("Arial", 12))
        self.lbl_status.pack(side="bottom", padx=20, pady=(0, 10))


        # ================= WORKSPACE =================
        self.main_area = ctk.CTkFrame(self, corner_radius=0, fg_color=MAIN_BG)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        
        self.canvas_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.canvas_frame.pack(fill="both", expand=True, padx=15, pady=15)

        self.canvas = tk.Canvas(self.canvas_frame, bg="#1e1e1e", 
                                highlightthickness=0, cursor="tcross")
        
        self.v_scroll = ctk.CTkScrollbar(self.canvas_frame, orientation="vertical", 
                                         button_color=ACCENT_RED, button_hover_color=HOVER_RED,
                                         command=self.canvas.yview)
        self.h_scroll = ctk.CTkScrollbar(self.canvas_frame, orientation="horizontal", 
                                         button_color=ACCENT_RED, button_hover_color=HOVER_RED,
                                         command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=self.v_scroll.set, xscrollcommand=self.h_scroll.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scroll.grid(row=0, column=1, sticky="ns")
        self.h_scroll.grid(row=1, column=0, sticky="ew")
        
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)

        # Bindings
        self.canvas.bind("<ButtonPress-1>", self.start_crop)
        self.canvas.bind("<B1-Motion>", self.draw_crop)
        self.canvas.bind("<ButtonRelease-1>", self.finish_crop)

    # ================= LOGIC =================

    def welcome_message(self):
        """ Prints the tutorial to the log at startup """
        intro = [
            "⚡ WELCOME TO BOLT CROPPER",
            "---------------------------",
            "1. Click 'OUTPUT FOLDER' to set where images save.",
            "2. Click 'OPEN FILES' to load a PDF or Images.",
            "3. DRAW a box on the image to crop it.",
            "   -> The app will auto-save and jump to the next item.",
            "---------------------------",
            "Ready to start."
        ]
        self.log_box.configure(state="normal")
        for line in intro:
            self.log_box.insert("end", f"{line}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def open_bmc(self):
        webbrowser.open(self.bmc_link)

    def log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"> {message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def open_files(self):
        files = filedialog.askopenfilenames(
            title="Select PDF or Images",
            filetypes=[
                ("All Supported", "*.pdf;*.jpg;*.jpeg;*.png"),
                ("PDF Documents", "*.pdf"),
                ("Images", "*.jpg;*.jpeg;*.png")
            ]
        )
        if not files: return

        # Reset & Load Logic
        self.doc = None
        self.image_paths = []
        self.current_index = 0
        
        first_file = files[0].lower()
        
        if first_file.endswith(".pdf"):
            if len(files) > 1: self.log("⚠ Notice: Only loading first PDF.")
            try:
                self.mode = "PDF"
                self.doc = fitz.open(files[0])
                self.total_items = len(self.doc)
                self.log(f"MODE: PDF ({os.path.basename(files[0])})")
            except Exception as e:
                self.log(f"Error: {e}")
                return
        else:
            self.mode = "IMAGES"
            self.image_paths = list(files)
            self.total_items = len(self.image_paths)
            self.log(f"MODE: BATCH IMAGES ({self.total_items} files)")

        self.load_current_item()

    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_folder = folder
            self.log(f"Output: {folder}")
            self.btn_folder.configure(fg_color=ACCENT_RED, text_color="white") 

    def load_current_item(self):
        if self.current_index >= self.total_items:
            self.log("✅ JOB COMPLETE.")
            self.lbl_status.configure(text="ALL DONE", text_color=ACCENT_RED)
            self.canvas.delete("all")
            self.canvas.create_text(400, 300, text="Queue Finished", fill="white", font=("Arial", 24))
            return

        self.lbl_status.configure(text=f"ITEM {self.current_index + 1} / {self.total_items}")
        
        try:
            if self.mode == "PDF":
                page = self.doc.load_page(self.current_index)
                pix = page.get_pixmap(matrix=fitz.Matrix(self.zoom, self.zoom))
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            elif self.mode == "IMAGES":
                path = self.image_paths[self.current_index]
                img = Image.open(path).convert("RGB")

            self.image = img
            self.tk_image = ImageTk.PhotoImage(img)

            self.canvas.delete("all")
            self.canvas.config(scrollregion=(0, 0, img.width, img.height))
            self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)
            
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)
        except Exception as e:
            self.log(f"Error: {e}")
            self.current_index += 1
            self.load_current_item()

    def start_crop(self, event):
        self.start_x = self.canvas.canvasx(event.x)
        self.start_y = self.canvas.canvasy(event.y)
        if self.rect_id: self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y,
            outline=DARK_RED_CROP, width=3, dash=(5, 3)
        )

    def draw_crop(self, event):
        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, cur_x, cur_y)

    def finish_crop(self, event):
        if not self.output_folder:
            self.log("⚠ ERROR: Set Output Folder!")
            self.btn_folder.configure(border_color="white") 
            self.after(200, lambda: self.btn_folder.configure(border_color=ACCENT_RED))
            self.canvas.delete(self.rect_id)
            return

        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        x1 = min(self.start_x, cur_x)
        y1 = min(self.start_y, cur_y)
        x2 = max(self.start_x, cur_x)
        y2 = max(self.start_y, cur_y)

        if (x2 - x1) < 10 or (y2 - y1) < 10:
            self.canvas.delete(self.rect_id)
            return

        try:
            cropped = self.image.crop((x1, y1, x2, y2))
            
            if self.mode == "PDF":
                filename = f"PDF_Page_{self.current_index + 1}.jpg"
            else:
                original = os.path.basename(self.image_paths[self.current_index])
                filename = f"Crop_{os.path.splitext(original)[0]}.jpg"

            save_path = os.path.join(self.output_folder, filename)
            cropped.save(save_path, "JPEG", quality=95)
            self.log(f"Saved: {filename}")
            
            self.canvas.configure(bg="#2d0000")
            self.after(100, lambda: self.canvas.configure(bg="#1e1e1e"))

            self.current_index += 1
            self.load_current_item()
        except Exception as e:
            self.log(f"Save Error: {e}")

if __name__ == "__main__":
    app = MultiCropperRed()
    app.mainloop()