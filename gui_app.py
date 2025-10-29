#!/usr/bin/env python3
"""
GUI Frontend for Persona Generator (Gemini-enabled)
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import threading
import os
import json
from persona_generator import generate_persona, save_persona, ensure_output_dir

class PersonaGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PhysiGen - Persona Generator (Tkinter GUI)")
        self.geometry("900x600")
        self.resizable(False, False)
        self.create_widgets()
        ensure_output_dir()

    def create_widgets(self):
        # Frame left: controls
        control_frame = ttk.Frame(self)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(control_frame, text="Generate New Persona", font=("Arial", 14, "bold")).pack(pady=(0,10))

        self.with_image_var = tk.BooleanVar(value=True)
        self.country_var = tk.StringVar()
        self.city_var = tk.StringVar()
        self.seed_var = tk.StringVar()

        ttk.Label(control_frame, text="Country:").pack(anchor="w")
        ttk.Entry(control_frame, textvariable=self.country_var, width=25).pack(pady=2)

        ttk.Label(control_frame, text="City:").pack(anchor="w")
        ttk.Entry(control_frame, textvariable=self.city_var, width=25).pack(pady=2)

        ttk.Checkbutton(control_frame, text="Generate with image", variable=self.with_image_var).pack(anchor="w", pady=5)

        ttk.Label(control_frame, text="Random seed (optional):").pack(anchor="w")
        ttk.Entry(control_frame, textvariable=self.seed_var, width=15).pack(pady=2)

        ttk.Button(control_frame, text="Generate Persona", command=self.generate_persona_threaded).pack(pady=(15,5))
        ttk.Button(control_frame, text="Open JSON Folder", command=self.open_output_folder).pack()

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Output Directory:", font=("Arial", 9, "italic")).pack()
        ttk.Label(control_frame, text=os.path.abspath("generated_personas"), wraplength=200, foreground="gray").pack()

        # Frame right: persona display
        display_frame = ttk.Frame(self)
        display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.photo_label = ttk.Label(display_frame)
        self.photo_label.pack(pady=5)

        self.text_box = tk.Text(display_frame, wrap="word", width=70, height=30, font=("Consolas", 10))
        self.text_box.pack(fill=tk.BOTH, expand=True)

    def open_output_folder(self):
        path = os.path.abspath("generated_personas")
        if os.name == "nt":
            os.startfile(path)
        elif os.name == "posix":
            os.system(f'xdg-open "{path}"')
        else:
            messagebox.showinfo("Folder", f"Saved personas are in:\n{path}")

    def generate_persona_threaded(self):
        threading.Thread(target=self._generate_persona, daemon=True).start()

    def _generate_persona(self):
        try:
            self.text_box.delete(1.0, tk.END)
            self.photo_label.config(image="")
            self.text_box.insert(tk.END, "Generating persona, please wait...\n")
            self.update()

            # Generate
            persona = generate_persona(
                seed=int(self.seed_var.get()) if self.seed_var.get() else None,
                target_country=self.country_var.get() or None,
                target_city=self.city_var.get() or None,
                with_image=self.with_image_var.get()
            )
            json_path, map_path = save_persona(persona)

            # Display result
            display = f"""
Name: {persona['name']}
Age: {persona['age']}
Gender: {persona['gender']}
Job: {persona['job']}
Email: {persona['email']}
Location: {persona['city']}, {persona['country']}
Coordinates: {persona['coordinates']['lat']:.4f}, {persona['coordinates']['lon']:.4f}

Backstory:
{persona['backstory']}

Hobbies: {", ".join(persona['hobbies'])}
Interests: {", ".join(persona['interests'])}

Saved JSON: {json_path}
Map: {map_path}
"""
            self.text_box.delete(1.0, tk.END)
            self.text_box.insert(tk.END, display.strip())

            # Image
            if persona.get("image_file") and os.path.exists(persona["image_file"]):
                img = Image.open(persona["image_file"])
                img.thumbnail((300, 300))
                tk_img = ImageTk.PhotoImage(img)
                self.photo_label.image = tk_img
                self.photo_label.config(image=tk_img)
            else:
                self.photo_label.config(text="[No Image]")

            self.update()
        except Exception as e:
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    app = PersonaGUI()
    app.mainloop()