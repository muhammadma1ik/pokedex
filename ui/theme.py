from pathlib import Path
from tkinter import ttk

from PIL import Image, ImageTk

# Global color palette used across the app.
THEME = {
    "page_bg": "#bfe3ff",
    "panel_bg": "#f7fbff",
    "panel_alt": "#ffffff",
    "sidebar_bg": "#e6f2ff",
    "text": "#1f2a44",
    "text_muted": "#455a73",
    "heading": "#2a75bb",
    "accent": "#ffcb05",
    "button_bg": "#f2f2f2",
    "button_hover": "#ffcb05",
    "button_text": "#1f2a44",
    "border": "#c7d8ea",
    "card_text": "#1f2a44",
    "status": "#2a3f5f",
}

# Background artwork paths used by page backgrounds.
_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_BG_IMAGE_PATH = _ASSETS_DIR / "Pokemon-Environment-Background-Template-edit-online.jpg"
ALT_BG_IMAGE_PATH = _ASSETS_DIR / "Background.png"


def _load_bg_source(path):
    if not path.exists():
        return None
    return Image.open(path).convert("RGBA")


def build_background_image(width, height, source_path=None, overlay_alpha=160):
    # Resize the background image and apply a white overlay for readability.
    path = source_path or _BG_IMAGE_PATH
    src = _load_bg_source(path)
    if not src or width < 2 or height < 2:
        return None

    img = src.resize((width, height), Image.LANCZOS)
    overlay = Image.new("RGBA", img.size, (255, 255, 255, max(0, min(255, overlay_alpha))))
    img = Image.alpha_composite(img, overlay)
    return ImageTk.PhotoImage(img)


def apply_theme(root):
    # Configure ttk theme colors and widget styles.
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("TFrame", background=THEME["panel_bg"])
    style.configure("Page.TFrame", background=THEME["page_bg"])
    style.configure("PageContent.TFrame", background=THEME["panel_bg"])
    style.configure("Sidebar.TFrame", background=THEME["sidebar_bg"])
    style.configure("PageContainer.TFrame", background=THEME["page_bg"])

    style.configure("TLabel", background=THEME["panel_bg"], foreground=THEME["text"])
    style.configure("Header.TLabel", background=THEME["panel_bg"], foreground=THEME["heading"])
    style.configure("Subheader.TLabel", background=THEME["panel_bg"], foreground=THEME["text_muted"])
    style.configure("Status.TLabel", background=THEME["panel_bg"], foreground=THEME["text_muted"])
    style.configure("Sidebar.TLabel", background=THEME["sidebar_bg"], foreground=THEME["text"])
    style.configure("SidebarMuted.TLabel", background=THEME["sidebar_bg"], foreground=THEME["text_muted"])

    style.configure("TLabelframe", background=THEME["panel_bg"], foreground=THEME["text"])
    style.configure("TLabelframe.Label", background=THEME["panel_bg"], foreground=THEME["heading"])

    style.configure("TEntry", fieldbackground=THEME["panel_alt"], foreground=THEME["text"])
    style.configure("TCombobox", fieldbackground=THEME["panel_alt"], foreground=THEME["text"])

    style.configure(
        "TButton",
        background=THEME["button_bg"],
        foreground=THEME["button_text"],
        padding=(10, 6),
        relief="raised",
        borderwidth=1,
    )
    style.map(
        "TButton",
        background=[
            ("active", THEME["button_hover"]),
            ("pressed", THEME["button_hover"]),
            ("disabled", THEME["panel_alt"]),
        ],
        foreground=[("disabled", THEME["text_muted"])],
    )

    style.configure("Nav.TButton", padding=(10, 8))
    style.map(
        "Nav.TButton",
        background=[
            ("disabled", THEME["accent"]),
            ("active", THEME["button_hover"]),
        ],
        foreground=[("disabled", THEME["button_text"])],
    )

    style.configure("TRadiobutton", background=THEME["panel_bg"], foreground=THEME["text"])
    style.configure("TSeparator", background=THEME["border"])
    style.configure("TScrollbar", background=THEME["panel_bg"])
    style.configure("TProgressbar", background=THEME["accent"], troughcolor=THEME["panel_alt"])

    return style


def style_tk_button(btn):
    # Apply a custom look to tk.Button widgets.
    btn.configure(
        bg=THEME["button_bg"],
        fg=THEME["button_text"],
        activebackground=THEME["button_hover"],
        activeforeground=THEME["button_text"],
        relief="raised",
        borderwidth=1,
        highlightthickness=1,
        highlightbackground=THEME["border"],
        padx=10,
        pady=4,
    )

    def on_enter(_e):
        btn.configure(bg=THEME["button_hover"])

    def on_leave(_e):
        btn.configure(bg=THEME["button_bg"])

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
