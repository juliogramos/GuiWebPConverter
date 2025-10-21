import customtkinter as ctk
from PIL import Image
from os import listdir, path
from threading import Thread, Lock


class Converter:
    def __init__(self):
        # Paths and Files
        self.input_dir = ""
        self.output_dir = ""
        self.filepath_list: list[str] = []
        self.file_sizes: list[int] = []
        self.new_img_names: list[str] = []

        # Conversion
        self.lock = Lock()
        self.current_progress = 0
        self.max_progress = 0
        self.total_size = 0

        # CTk Components
        self.file_texts: list[ctk.CTkTextbox] = []
        self.status_label: ctk.CTkLabel | None = None
        self.total_size_text: ctk.CTkTextbox | None = None

        self.setup()

    @staticmethod
    def format_size_text(size: int) -> str:
        if size < 1024:
            return f"{size}B"
        elif size < pow(1024, 2):
            return f"{round(size / 1024, 2)}KB"
        elif size < pow(1024, 3):
            return f"{round(size / (pow(1024, 2)), 2)}MB"
        elif size < pow(1024, 4):
            return f"{round(size / (pow(1024, 3)), 2)}GB"

    def input_select_command(self, frame: ctk.CTkScrollableFrame, label: ctk.CTkLabel):
        # Cleanup
        self.file_sizes = []
        self.new_img_names = []
        self.filepath_list = []
        for text in self.file_texts:
            text.pack_forget()
        self.file_texts = []
        self.total_size_text.configure(state="normal")
        self.total_size_text.delete("0.0", "end")
        self.total_size_text.insert("end", "Total Size: ")
        self.total_size_text.configure(state="disabled")

        directory = ctk.filedialog.askdirectory()
        if not directory:
            return
        file_list = listdir(directory)

        for file in file_list:
            if file.endswith((".jpg", ".png", ".jpeg")):
                filepath = path.abspath((path.join(directory, file)))
                self.filepath_list.append(filepath)
                size = path.getsize(filepath)
                new_text = ctk.CTkTextbox(master=frame, width=340, height=20)
                new_text.tag_config("left", justify="left")
                new_text.tag_config("red", foreground="red")
                new_text.tag_config("green", foreground="green")
                new_text.insert("end", file + " (" + self.format_size_text(size) + ")", "left")
                new_text.pack()
                new_text.configure(state="disabled")
                self.file_texts.append(new_text)
                self.file_sizes.append(size)

        if not self.filepath_list:
            label.configure(text_color="#ff0000")
            label.configure(text="This directory has no JPG or PNG images!")
            return

        self.input_dir = directory
        label.configure(text_color="#fff")
        label.configure(text="Convert your files!")
        self.total_size_text.configure(state="normal")
        self.total_size = sum(self.file_sizes)
        self.total_size_text.insert("end", self.format_size_text(self.total_size))
        self.total_size_text.configure(state="disabled")

    def convert_command(self, label: ctk.CTkLabel, bar: ctk.CTkProgressBar):
        if not self.input_dir:
            label.configure(text_color="#ff0000")
            label.configure(text="Directory not selected!")
            return

        self.output_dir = ctk.filedialog.askdirectory()
        if not self.output_dir:
            return

        self.max_progress = len(self.filepath_list)
        self.current_progress = 0
        step = 1 / self.max_progress
        bar.set(0)
        bar.configure(determinate_speed=step)

        try:
            for input_img_path in self.filepath_list:
                img_name = input_img_path.split("\\")[-1].split(".")[0] + ".webp"
                self.new_img_names.append(img_name)
                thread = Thread(target=self.convert_step,
                                args=(input_img_path,
                                      img_name,
                                      self.output_dir,
                                      self.success_update,
                                      self.lock,
                                      bar,
                                      step))
                thread.start()
        except Exception as e:
            bar.set(0)
            self.status_label.configure(text_color="#ff0000")
            self.status_label.configure(text=e)

    @staticmethod
    def convert_step(input_path, img_name, output_path, callback, lock: Lock, bar: ctk.CTkProgressBar, step: float):
        new_img = Image.open(input_path)
        new_img.save(path.abspath(path.join(output_path, img_name)), "webp")
        lock.acquire()
        callback(bar, step)
        lock.release()

    def success_update(self, bar: ctk.CTkProgressBar, step: float):
        self.current_progress += 1
        bar.set(bar.get() + step)
        if self.current_progress >= self.max_progress:
            bar.set(1)
            self.status_label.configure(text_color="#00ff00")
            self.status_label.configure(text="Conversion successful!")
            self.show_new_sizes()

    def show_new_sizes(self):
        new_total_size = 0
        for i, file in enumerate(self.new_img_names):
            filepath = path.abspath(path.join(self.output_dir, file))
            new_size = path.getsize(filepath)
            old_size = self.file_sizes[i]
            change = round((new_size - old_size) / old_size * 100)
            textbox = self.file_texts[i]
            textbox.configure(state="normal")
            textbox.insert("end", " → ")
            tag = "red" if change > 0 else "green"
            textbox.insert("end", f"{self.format_size_text(new_size)} ({change}%)", tag)
            textbox.configure(state="disabled")
            new_total_size += new_size

        total_change = round((new_total_size - self.total_size) / self.total_size * 100)
        tag = "red" if total_change > 0 else "green"
        self.total_size_text.configure(state="normal")
        self.total_size_text.insert("end", " → ")
        self.total_size_text.insert("end", f"{self.format_size_text(new_total_size)} ({total_change}%)", tag)
        self.total_size_text.configure(state="disabled")

    def setup(self):
        ctk.set_appearance_mode("dark")

        app = ctk.CTk()
        app.title("WebP Converter")
        app.geometry("800x600")
        app.resizable(width=False, height=False)

        label_title = ctk.CTkLabel(app, text="WebP Converter", font=("", 30))
        label_title.pack(pady=(10, 5))

        master_frame = ctk.CTkFrame(app, width=790, height=500)
        master_frame.pack(pady=(5, 10))

        left_frame = ctk.CTkFrame(master_frame, width=350, height=500)
        left_frame.pack(side="left", padx=10, pady=10)
        left_img = ctk.CTkImage(light_image=Image.open("image.webp"),
                                dark_image=Image.open("image.webp"),
                                size=(305, 332))
        left_label = ctk.CTkLabel(master=left_frame, text="", image=left_img)
        left_label.pack(side="top")
        file_select_button = ctk.CTkButton(master=left_frame,
                                           width=200,
                                           height=35,
                                           corner_radius=5,
                                           text="Directory Select",
                                           font=("", 20))
        file_select_button.pack(side="top", pady=10)
        convert_button = ctk.CTkButton(master=left_frame,
                                       width=200,
                                       height=35,
                                       corner_radius=5,
                                       text="Convert Files",
                                       font=("", 20))
        convert_button.pack(side="top", pady=10)
        status_label = ctk.CTkLabel(master=left_frame, text="Select an input directory!", font=("", 18))
        status_label.pack()
        self.status_label = status_label

        progress_bar = ctk.CTkProgressBar(master=left_frame,
                                          height=20,
                                          width=300,
                                          orientation="horizontal", )
        progress_bar.pack(pady=10)
        progress_bar.set(0)

        right_frame = ctk.CTkFrame(master_frame, width=350, height=500)
        right_frame.pack(side="left", padx=10, pady=10)
        file_frame = ctk.CTkScrollableFrame(right_frame, width=350, height=430, fg_color="#333333")
        file_frame.pack(side="top", pady=10)
        size_text = ctk.CTkTextbox(master=right_frame, width=350, height=30, font=("", 18), fg_color="#333333")
        size_text.insert("end", "Total Size: ")
        size_text.pack(side="top")
        size_text.configure(state="disabled")
        self.total_size_text = size_text
        size_text.tag_config("red", foreground="red")
        size_text.tag_config("green", foreground="green")

        file_select_button.configure(command=lambda: self.input_select_command(file_frame, status_label))
        convert_button.configure(command=lambda: self.convert_command(status_label, progress_bar))

        app.mainloop()
