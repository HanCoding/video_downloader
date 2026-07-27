import customtkinter

from app_gui import VideoDownloaderApp


def main():
    customtkinter.set_appearance_mode("System")
    customtkinter.set_default_color_theme("blue")
    app = VideoDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
