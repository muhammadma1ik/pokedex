import random
from pathlib import Path
import tkinter as tk
from tkinter import StringVar, Listbox, messagebox
from tkinter import ttk

from utils.audio_player import CryPlayer, AudioPlayerError
from utils.image_loader import can_use_pillow, load_photoimage_from_url, ImageLoadError
from ui.theme import THEME, ALT_BG_IMAGE_PATH, build_background_image, style_tk_button

# Tkinter page widgets used by the main application tabs.
try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None

STAT_ORDER = ["hp", "attack", "defense", "special-attack", "special-defense", "speed"]
STAT_LABELS = {
    "hp": "HP",
    "attack": "Attack",
    "defense": "Defense",
    "special-attack": "Sp. Atk",
    "special-defense": "Sp. Def",
    "speed": "Speed",
}
STAT_MAX = 255
POPULAR_PAGE_COUNT = 2
POPULAR_PAGE_SIZE = 10
POPULAR_COLS = 5
CARD_COLORS = ["#cfe9ff", "#ffe1b3", "#d6f5d6", "#fbd3e9", "#d7e3ff"]
# Preselected popular Pokemon names for the discovery grid.
POPULAR_POKEMON = [
    "pikachu", "charizard", "bulbasaur", "squirtle", "charmander", "eevee",
    "mewtwo", "mew", "snorlax", "gengar", "dragonite", "gyarados",
    "lapras", "vaporeon", "jolteon", "flareon", "lucario", "greninja",
    "garchomp", "rayquaza", "lugia", "ho-oh", "suicune", "entei",
    "raikou", "tyranitar", "metagross", "blaziken", "sceptile",
    "swampert", "gardevoir", "milotic", "salamence", "flygon",
    "alakazam", "machamp", "scizor", "heracross", "umbreon",
    "espeon", "sylveon", "arcanine", "ninetales",
    "ampharos", "crobat", "aggron", "absol", "zoroark",
    "infernape", "empoleon", "torterra", "luxray", "staraptor",
]


class BasePage(ttk.Frame):
    # Base class that handles page layout and background rendering.
    PAGE_NAME = "base"
    BACKGROUND_PATH = None
    BACKGROUND_OVERLAY_ALPHA = 160

    def __init__(self, parent, controller):
        super().__init__(parent, style="Page.TFrame")
        self.controller = controller
        self._status = StringVar(value="")
        self._bg_path = self.BACKGROUND_PATH
        self._bg_overlay_alpha = self.BACKGROUND_OVERLAY_ALPHA
        self._bg_label = tk.Label(self, bg=THEME["page_bg"])
        self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self._bg_photo = None
        self._bg_job = None
        self._bg_size = (0, 0)
        self.bind("<Configure>", self._schedule_bg_update)

        self.content = ttk.Frame(self, style="PageContent.TFrame", padding=(12, 12))
        self.content.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)
        # Ensure the background stays behind all content.
        self._bg_label.lower()

        self._content_bg_label = None
        self._content_bg_photo = None
        self._content_bg_job = None
        self._content_bg_size = (0, 0)
        if self._bg_path:
            self._content_bg_label = tk.Label(self.content, bg=THEME["page_bg"])
            self._content_bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            self._content_bg_label.lower()
            self.content.bind("<Configure>", self._schedule_content_bg_update)
        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(2, weight=1)

    def header(self, title, subtitle):
        top = tk.Frame(self.content, bg=THEME["panel_bg"], padx=6, pady=6)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        self._header_frame = top

        tk.Label(
            top,
            text=title,
            font=("TkDefaultFont", 18, "bold"),
            bg=THEME["panel_bg"],
            fg=THEME["heading"],
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            top,
            text=subtitle,
            bg=THEME["panel_bg"],
            fg=THEME["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ttk.Separator(self.content).grid(row=1, column=0, sticky="ew", pady=(6, 10))

        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(2, weight=1)

    def set_status(self, text):
        self._status.set(text)

    def _schedule_bg_update(self, event):
        if self._bg_job:
            self.after_cancel(self._bg_job)
        self._bg_job = self.after(120, lambda: self._update_background(event.width, event.height))

    def _update_background(self, width, height):
        self._bg_job = None
        if (width, height) == self._bg_size:
            return
        self._bg_size = (width, height)
        photo = build_background_image(width, height, self._bg_path, self._bg_overlay_alpha)
        if photo:
            self._bg_photo = photo
            self._bg_label.configure(image=photo)
        else:
            self._bg_label.configure(image="", bg=THEME["page_bg"])

    def _schedule_content_bg_update(self, event):
        if self._content_bg_job:
            self.after_cancel(self._content_bg_job)
        self._content_bg_job = self.after(
            120, lambda: self._update_content_background(event.width, event.height)
        )

    def _update_content_background(self, width, height):
        self._content_bg_job = None
        if not self._content_bg_label:
            return
        if (width, height) == self._content_bg_size:
            return
        self._content_bg_size = (width, height)
        overlay_alpha = max(0, self._bg_overlay_alpha - 20)
        photo = build_background_image(width, height, self._bg_path, overlay_alpha)
        if photo:
            self._content_bg_photo = photo
            self._content_bg_label.configure(image=photo)
        else:
            self._content_bg_label.configure(image="", bg=THEME["page_bg"])


class HomePage(BasePage):
    # Home screen with tips, actions, and interactive Pikachu art.
    PAGE_NAME = "home"
    BACKGROUND_PATH = ALT_BG_IMAGE_PATH
    BACKGROUND_OVERLAY_ALPHA = 60

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Home", "Pokédex Utility Suite (PokéAPI)")

        # Split layout: text and actions on the left, art on the right.
        body = ttk.Frame(self.content, padding=(6, 6))
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=3, minsize=420)
        body.columnconfigure(1, weight=2, minsize=240)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.columnconfigure(0, weight=1)

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        instructions = (
            "Features:\n"
            "• Search Pokémon by Name or ID\n"
            "• Browse Pokémon by Type or Ability\n"
            "• View details (sprite, types, abilities, stats, size)\n"
            "• Save favourites (persistent)\n"
            "• Compare two Pokémon by base stats\n\n"
            "Tips:\n"
            "• Use Ctrl+F to jump to Search\n"
            "• Use Esc to return Home\n"
            "• Double-click a list item to open details\n"
        )
        self.instructions_label = ttk.Label(left, text=instructions, justify="left")
        self.instructions_label.grid(row=0, column=0, sticky="w")

        actions = ttk.Frame(left)
        actions.grid(row=1, column=0, sticky="w", pady=(14, 0))

        ttk.Button(actions, text="Search", command=lambda: controller.show_page(SearchPage.PAGE_NAME)).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(actions, text="Browse", command=lambda: controller.show_page(BrowsePage.PAGE_NAME)).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(actions, text="Favourites", command=lambda: controller.show_page(FavouritesPage.PAGE_NAME)).grid(row=0, column=2)

        self._status.set("Ready.")
        ttk.Label(self.content, textvariable=self._status, style="Status.TLabel", anchor="w", padding=(8, 6)).grid(
            row=3, column=0, sticky="ew"
        )

        self._cry_player = CryPlayer()
        self._pika_src = None
        self._pika_photo = None
        # Canvas on the right shows Pikachu art and a speech bubble.
        self._pika_canvas = tk.Canvas(right, bg=THEME["panel_bg"], highlightthickness=0)
        self._pika_canvas.grid(row=0, column=0, sticky="nsew")
        self._pika_canvas.bind("<Configure>", self._render_pikachu_art)
        self._bind_pika_sound(body)
        if hasattr(self, "_header_frame"):
            self._bind_pika_sound(self._header_frame)
        self._bind_pika_sound(left)
        self._bind_pika_sound(right)
        self._bind_pika_sound(self._pika_canvas)
        self._bind_pika_sound(actions)

        left.bind("<Configure>", self._update_instructions_wrap)
        self._load_pikachu_asset()

    def _update_instructions_wrap(self, event):
        # Adjust text wrapping based on the left column width.
        self.instructions_label.configure(wraplength=max(260, event.width - 10))

    def _load_pikachu_asset(self):
        # Load the local Pikachu image once for resizing.
        asset_path = Path(__file__).resolve().parent.parent / "assets" / "pikachu.png"
        if Image is None or ImageTk is None or not asset_path.exists():
            self._pika_src = None
            return
        self._pika_src = Image.open(asset_path).convert("RGBA")

    def _bind_pika_sound(self, widget):
        widget.bind("<Button-1>", lambda _e: self.play_pikachu_cry())

    def play_pikachu_cry(self):
        # Play the Pikachu cry in a background thread.
        def work():
            self._cry_player.play_cry(25)
            return True

        def ok(_):
            self.set_status("Pika-Pi!")

        def err(e):
            if isinstance(e, AudioPlayerError):
                messagebox.showerror("Audio error", str(e))
            else:
                messagebox.showerror("Audio error", f"Failed to play cry: {e}")

        self.controller.run_in_thread(work, ok, err)

    def _render_pikachu_art(self, event):
        # Draw the speech bubble and scale Pikachu to fit the canvas.
        canvas = self._pika_canvas
        canvas.delete("all")

        w = max(1, event.width)
        h = max(1, event.height)

        bubble_fill = THEME["panel_alt"]
        bubble_outline = THEME["border"]

        bubble_w = int(w * 0.6)
        bubble_h = int(h * 0.2)
        bubble_x0 = int(w * 0.06)
        bubble_y0 = int(h * 0.05)
        bubble_x1 = min(w - 10, bubble_x0 + bubble_w)
        bubble_y1 = min(h - 10, bubble_y0 + bubble_h)

        canvas.create_oval(
            bubble_x0,
            bubble_y0,
            bubble_x1,
            bubble_y1,
            fill=bubble_fill,
            outline=bubble_outline,
            width=2,
        )
        canvas.create_text(
            (bubble_x0 + bubble_x1) / 2,
            (bubble_y0 + bubble_y1) / 2,
            text="Pika-Pi!",
            fill=THEME["text"],
            font=("TkDefaultFont", 12, "bold"),
        )

        if self._pika_src is None:
            canvas.create_text(
                w * 0.65,
                h * 0.6,
                text="Pikachu image not found",
                fill=THEME["text_muted"],
            )
            return

        src_w, src_h = self._pika_src.size
        max_img_w = int(w * 0.75)
        max_img_h = int(h * 0.7)
        scale = min(max_img_w / src_w, max_img_h / src_h, 1.0)
        new_w = max(1, int(src_w * scale))
        new_h = max(1, int(src_h * scale))

        img = self._pika_src.resize((new_w, new_h), Image.LANCZOS)
        self._pika_photo = ImageTk.PhotoImage(img)

        img_x = w - new_w / 2 - 4
        img_y = h - new_h / 2 - 4

        canvas.create_image(img_x, img_y, image=self._pika_photo)

        tail_tip_x = img_x - new_w * 0.18
        tail_tip_y = img_y - new_h * 0.25
        tail_base_left = (bubble_x0 + (bubble_x1 - bubble_x0) * 0.6, bubble_y1 - 6)
        tail_base_right = (bubble_x0 + (bubble_x1 - bubble_x0) * 0.75, bubble_y1 - 6)
        canvas.create_polygon(
            tail_base_left[0],
            tail_base_left[1],
            tail_base_right[0],
            tail_base_right[1],
            tail_tip_x,
            tail_tip_y,
            fill=bubble_fill,
            outline=bubble_outline,
            width=2,
        )

class SearchPage(BasePage):
    # Simple search page that routes successful results to Details.
    PAGE_NAME = "search"
    BACKGROUND_PATH = ALT_BG_IMAGE_PATH
    BACKGROUND_OVERLAY_ALPHA = 60

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Search", "Find a Pokémon by Name or ID")

        # Search input area.
        body = ttk.Frame(self.content, padding=(6, 6))
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(2, weight=1)

        bar = ttk.Frame(body)
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(1, weight=1)

        ttk.Label(bar, text="Name / ID:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.query = StringVar()
        self.entry = ttk.Entry(bar, textvariable=self.query)
        self.entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self.search())

        ttk.Button(bar, text="Search", command=self.search).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(bar, text="Random", command=self.random_pick).grid(row=0, column=3)

        self.result_label = ttk.Label(body, text="Result: (will open Details after a successful search)", style="Subheader.TLabel")
        self.result_label.grid(row=1, column=0, sticky="w", pady=(8, 0))

        self._status.set("Enter a Pokémon name (e.g., pikachu) or ID (e.g., 25).")
        ttk.Label(self.content, textvariable=self._status, style="Status.TLabel", anchor="w", padding=(8, 6)).grid(
            row=3, column=0, sticky="ew"
        )

    def on_show(self):
        self.entry.focus_set()

    def search(self):
        # Fetch a Pokemon and open its detail view on success.
        q = self.query.get().strip()
        if not q:
            messagebox.showwarning("Missing input", "Please enter a Pokémon name or ID.")
            return

        def work():
            raw = self.controller.api.get_pokemon(q)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.result_label.configure(text=f"Result: {p.name.title()} (ID: {p.id}) — opening Details")
            self.controller.select_pokemon(p)
            self.set_status(f"Opened {p.name.title()} successfully.")

        def err(e):
            messagebox.showerror("Search failed", str(e))
            self.set_status("Search failed.")

        self.set_status("Loading…")
        self.controller.run_in_thread(work, ok, err)

    def random_pick(self):
        def work():
            rid = self.controller.random_pokemon_id()
            raw = self.controller.api.get_pokemon(rid)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.result_label.configure(text=f"Result: {p.name.title()} (ID: {p.id}) — opening Details")
            self.controller.select_pokemon(p)
            self.set_status(f"Random pick: {p.name.title()}")

        def err(e):
            messagebox.showerror("Random failed", str(e))
            self.set_status("Random failed.")

        self.set_status("Loading random…")
        self.controller.run_in_thread(work, ok, err)


class BrowsePage(BasePage):
    # Discovery grid plus type/ability browsing list.
    PAGE_NAME = "browse"

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Browse & Discover", "Popular picks plus type/ability browsing")

        body = tk.Frame(self.content, bg=THEME["page_bg"], padx=6, pady=6)
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        # ---- Discover section (popular picks) ----
        self.discover_frame = tk.Frame(body, bg=THEME["page_bg"])
        self.discover_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.discover_frame.columnconfigure(0, weight=1)

        tk.Label(
            self.discover_frame,
            text="Currently Discovered Pokémon",
            bg=THEME["page_bg"],
            fg=THEME["heading"],
            font=("TkDefaultFont", 14, "bold"),
        ).grid(row=0, column=0, sticky="w")

        controls = tk.Frame(self.discover_frame, bg=THEME["page_bg"])
        controls.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        controls.columnconfigure(1, weight=1)

        tk.Label(
            controls,
            text="Search by name/id:",
            bg=THEME["page_bg"],
            fg=THEME["heading"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.quick_query = StringVar()
        self.quick_entry = ttk.Entry(controls, textvariable=self.quick_query)
        self.quick_entry.grid(row=0, column=1, sticky="ew")
        self.quick_entry.bind("<Return>", lambda _e: self.quick_search())

        self.quick_search_btn = tk.Button(
            controls,
            text="Search",
            command=self.quick_search,
            padx=10,
        )
        self.quick_search_btn.grid(row=0, column=2, padx=(8, 6))
        style_tk_button(self.quick_search_btn)

        self.shuffle_btn = tk.Button(
            controls,
            text="Shuffle",
            command=self.refresh_popular,
            padx=10,
        )
        self.shuffle_btn.grid(row=0, column=3)
        style_tk_button(self.shuffle_btn)

        pager = tk.Frame(self.discover_frame, bg=THEME["page_bg"])
        pager.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        pager.columnconfigure(1, weight=1)

        self.prev_button = tk.Button(
            pager,
            text="Previous",
            command=self.prev_popular_page,
            padx=10,
        )
        self.prev_button.grid(row=0, column=0, sticky="w")
        style_tk_button(self.prev_button)

        self.page_var = StringVar(value="Page 1/1")
        tk.Label(
            pager,
            textvariable=self.page_var,
            bg=THEME["page_bg"],
            fg=THEME["heading"],
            font=("TkDefaultFont", 10, "bold"),
        ).grid(row=0, column=1)

        self.next_button = tk.Button(
            pager,
            text="Next",
            command=self.next_popular_page,
            padx=10,
        )
        self.next_button.grid(row=0, column=2, sticky="e")
        style_tk_button(self.next_button)

        self.popular_grid = tk.Frame(self.discover_frame, bg=THEME["page_bg"])
        self.popular_grid.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        for c in range(POPULAR_COLS):
            self.popular_grid.columnconfigure(c, weight=1)

        self.popular_page_size = POPULAR_PAGE_SIZE
        self.popular_cols = POPULAR_COLS
        self.popular_pages = []
        self.popular_page_index = 0
        self.popular_cards = []
        self._popular_loaded = False
        self._popular_request_id = 0

        for idx in range(self.popular_page_size):
            r = idx // self.popular_cols
            c = idx % self.popular_cols
            card_color = CARD_COLORS[idx % len(CARD_COLORS)]
            card = tk.Frame(
                self.popular_grid,
                bg=card_color,
                highlightbackground=THEME["border"],
                highlightthickness=1,
            )
            card.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            card.grid_propagate(False)
            card.configure(width=150, height=150)

            name_label = tk.Label(
                card,
                text="---",
                bg=card_color,
                fg=THEME["card_text"],
                font=("TkDefaultFont", 9, "bold"),
                wraplength=120,
            )
            name_label.pack(pady=(6, 0))

            img_label = tk.Label(
                card,
                text="[sprite]",
                bg=card_color,
                fg=THEME["card_text"],
            )
            img_label.pack(expand=True, fill="both", pady=(6, 10))

            self.popular_cards.append(
                {
                    "frame": card,
                    "name_label": name_label,
                    "img_label": img_label,
                    "img_ref": None,
                    "name": "",
                    "color": card_color,
                }
            )

        self.discover_status_var = StringVar(value="")
        tk.Label(
            self.discover_frame,
            textvariable=self.discover_status_var,
            bg=THEME["page_bg"],
            fg=THEME["status"],
        ).grid(row=4, column=0, sticky="w", pady=(6, 0))

        # ---- Filter section (type/ability) ----
        filters = ttk.LabelFrame(body, text="Browse by Type or Ability", padding=(8, 8))
        filters.grid(row=1, column=0, sticky="nsew")
        filters.columnconfigure(0, weight=1)
        filters.rowconfigure(1, weight=1)

        top = ttk.Frame(filters)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(3, weight=1)

        ttk.Label(top, text="Mode:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.mode = StringVar(value="type")
        ttk.Radiobutton(top, text="Type", value="type", variable=self.mode).grid(row=0, column=1, padx=(0, 10))
        ttk.Radiobutton(top, text="Ability", value="ability", variable=self.mode).grid(row=0, column=2, padx=(0, 10))

        ttk.Label(top, text="Value:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.value = StringVar()  # used for ability input
        self.value_entry = ttk.Entry(top, textvariable=self.value)
        self.value_entry.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(8, 0), padx=(0, 8))
        self.value_entry.bind("<Return>", lambda _e: self.browse())

        # For Type mode we provide a dropdown (pre-filled from the API)
        self.type_var = StringVar()
        self.type_combo = ttk.Combobox(top, textvariable=self.type_var, state="readonly")
        self.type_combo.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(8, 0), padx=(0, 8))
        self.type_combo.bind("<<ComboboxSelected>>", lambda _e: self.browse())

        ttk.Button(top, text="Browse", command=self.browse).grid(row=1, column=3, sticky="e", pady=(8, 0))

        # Toggle widgets based on mode
        self.mode.trace_add("write", lambda *_: self._update_mode_widgets())
        self._types_loaded = False
        self._update_mode_widgets()

        lf = ttk.LabelFrame(filters, text="Results", padding=(8, 8))
        lf.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        lf.columnconfigure(0, weight=1)
        lf.rowconfigure(0, weight=1)

        self.results = Listbox(lf)
        self.results.grid(row=0, column=0, sticky="nsew")
        self.results.bind("<Double-Button-1>", lambda _e: self.open_selected())
        self.results.configure(
            background=THEME["panel_alt"],
            foreground=THEME["text"],
            selectbackground=THEME["accent"],
            selectforeground=THEME["button_text"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )

        sb = ttk.Scrollbar(lf, orient="vertical", command=self.results.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.results.configure(yscrollcommand=sb.set)

        btns = ttk.Frame(filters)
        btns.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(btns, text="Open Details", command=self.open_selected).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(btns, text="Copy Name", command=self.copy_selected_name).grid(row=0, column=1)

        self._effect_var = StringVar(value="")
        self.effect_label = ttk.Label(
            filters,
            textvariable=self._effect_var,
            foreground=THEME["text_muted"],
            wraplength=860,
            justify="left",
        )
        self.effect_label.grid(row=3, column=0, sticky="w", pady=(10, 0))

        self._status.set("Discover popular Pokémon above, or browse by type/ability below.")
        self.status_label = ttk.Label(
            self.content,
            textvariable=self._status,
            style="Status.TLabel",
            anchor="w",
            padding=(8, 6),
        )
        self.status_label.grid(row=3, column=0, sticky="ew")

    def on_show(self):
        self._ensure_types_loaded()
        self._focus_input()
        if not self._popular_loaded:
            self._build_popular_pages()
        self.quick_entry.focus_set()

    def _update_mode_widgets(self):
        mode = self.mode.get()
        if mode == "type":
            self.value_entry.grid_remove()
            self.type_combo.grid()
        else:
            self.type_combo.grid_remove()
            self.value_entry.grid()
        self._focus_input()

    def _focus_input(self):
        if self.mode.get() == "type":
            self.type_combo.focus_set()
        else:
            self.value_entry.focus_set()

    def _ensure_types_loaded(self):
        if self._types_loaded:
            return

        def work():
            return self.controller.api.list_types()

        def ok(types):
            # Filter out non-battle types that can confuse beginners
            filtered = [t for t in types if t not in {"unknown", "shadow"}]
            self.type_combo.configure(values=filtered)
            if not self.type_var.get().strip() and filtered:
                self.type_var.set(filtered[0])
            self._types_loaded = True

        def err(e):
            # Don't block the page if type list fails; user can still type manually later
            self._types_loaded = False
            self.set_status(f"Could not load type list: {e}")

        self.controller.run_in_thread(work, ok, err)

    def quick_search(self):
        q = self.quick_query.get().strip()
        if not q:
            messagebox.showwarning("Missing input", "Please enter a Pokémon name or ID.")
            return

        def work():
            raw = self.controller.api.get_pokemon(q)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.select_pokemon(p)
            self.set_status(f"Opened {p.name.title()} from search.")

        def err(e):
            messagebox.showerror("Search failed", str(e))
            self.set_status("Search failed.")

        self.set_status("Searching…")
        self.controller.run_in_thread(work, ok, err)

    def refresh_popular(self):
        self._build_popular_pages()

    def prev_popular_page(self):
        if not self.popular_pages:
            return
        self.popular_page_index -= 1
        if self.popular_page_index < 0:
            self.popular_page_index = len(self.popular_pages) - 1
        self._render_popular_page()

    def next_popular_page(self):
        if not self.popular_pages:
            return
        self.popular_page_index += 1
        if self.popular_page_index >= len(self.popular_pages):
            self.popular_page_index = 0
        self._render_popular_page()

    def _set_discover_status(self, text):
        self.discover_status_var.set(text)

    def _bind_card(self, card, name):
        def handler(_e):
            self._open_pokemon_by_name(name)

        for w in (card["frame"], card["name_label"], card["img_label"]):
            w.bind("<Button-1>", handler)
            w.configure(cursor="hand2")

    def _build_popular_pages(self):
        # Shuffle popular picks and split them into pages.
        pool = list(POPULAR_POKEMON)
        random.shuffle(pool)
        take = self.popular_page_size * POPULAR_PAGE_COUNT
        selected = pool[:take]
        if not selected:
            self.popular_pages = []
            self.page_var.set("Page 0/0")
            self._set_discover_status("No popular Pokémon configured.")
            return

        self.popular_pages = [
            selected[i:i + self.popular_page_size]
            for i in range(0, len(selected), self.popular_page_size)
        ]
        self.popular_page_index = 0
        self._popular_loaded = True
        self._render_popular_page()

    def _render_popular_page(self):
        if not self.popular_pages:
            self._set_discover_status("No popular Pokémon configured.")
            self.page_var.set("Page 0/0")
            return

        names = self.popular_pages[self.popular_page_index]
        self.page_var.set(f"Page {self.popular_page_index + 1}/{len(self.popular_pages)}")
        self._set_discover_status("Loading popular Pokémon…")
        self._popular_request_id += 1
        req_id = self._popular_request_id

        for idx, card in enumerate(self.popular_cards):
            if idx < len(names):
                name = names[idx]
                display = name.replace("-", " ").title()
                card["name"] = name
                card["name_label"].configure(text=display, bg=card["color"])
                card["img_label"].configure(text="Loading…", image="", bg=card["color"])
                card["img_ref"] = None
                self._bind_card(card, name)
                card["frame"].grid()
            else:
                card["name"] = ""
                card["img_label"].configure(image="", text="")
                card["name_label"].configure(text="")
                card["frame"].grid_remove()

        def work():
            results = []
            for name in names:
                try:
                    raw = self.controller.api.get_pokemon(name)
                    results.append(self.controller.api.parse_pokemon(raw))
                except Exception:
                    results.append(None)
            return results

        def ok(results):
            if req_id != self._popular_request_id:
                return
            for card, p in zip(self.popular_cards, results):
                if not card["name"]:
                    continue
                if not p:
                    card["img_label"].configure(text="[unavailable]", image="")
                    continue
                img_url = p.official_artwork_url or p.sprite_url
                photo = None
                if img_url and can_use_pillow():
                    try:
                        photo = load_photoimage_from_url(img_url, max_size=96)
                    except ImageLoadError:
                        photo = None
                if photo:
                    card["img_label"].configure(image=photo, text="")
                    card["img_ref"] = photo
                else:
                    card["img_label"].configure(text="[no image]", image="")
            self._set_discover_status("Popular picks ready.")

        def err(e):
            if req_id != self._popular_request_id:
                return
            self._set_discover_status(f"Popular load failed: {e}")

        self.controller.run_in_thread(work, ok, err)

    def _open_pokemon_by_name(self, name):
        if not name:
            return

        def work():
            raw = self.controller.api.get_pokemon(name)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.select_pokemon(p)
            self.set_status(f"Opened {p.name.title()} from popular picks.")

        def err(e):
            messagebox.showerror("Open failed", str(e))

        self.controller.run_in_thread(work, ok, err)

    def browse(self):
        mode = self.mode.get()
        if mode == "type":
            val = self.type_var.get().strip().lower()
        else:
            val = self.value.get().strip().lower()
        if not val:
            messagebox.showwarning("Missing input", f"Please enter a {mode} (e.g., fire or overgrow).")
            return

        self.results.delete(0, "end")
        self._effect_var.set("")

        def work():
            if mode == "type":
                raw = self.controller.api.get_type(val)
                summaries = self.controller.api.summaries_from_type(raw, max_items=250)
                return ("type", summaries, "")
            else:
                raw = self.controller.api.get_ability(val)
                summaries = self.controller.api.summaries_from_ability(raw, max_items=250)
                effect = self.controller.api.english_ability_effect(raw)
                return ("ability", summaries, effect)

        def ok(result):
            _mode, summaries, effect = result
            for s in summaries:
                self.results.insert("end", s.name)
            if _mode == "ability":
                self._effect_var.set(f"Ability effect (EN): {effect}")
            self.set_status(f"Loaded {len(summaries)} Pokémon for {_mode}: {val}")

        def err(e):
            messagebox.showerror("Browse failed", str(e))
            self.set_status("Browse failed.")

        self.set_status("Loading…")
        self.controller.run_in_thread(work, ok, err)

    def open_selected(self):
        sel = self.results.curselection()
        if not sel:
            messagebox.showinfo("Select an item", "Select a Pokémon from the list.")
            return
        name = self.results.get(sel[0])

        def work():
            raw = self.controller.api.get_pokemon(name)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.select_pokemon(p)

        def err(e):
            messagebox.showerror("Open failed", str(e))

        self.controller.run_in_thread(work, ok, err)

    def copy_selected_name(self):
        sel = self.results.curselection()
        if not sel:
            return
        name = self.results.get(sel[0])
        self.clipboard_clear()
        self.clipboard_append(name)
        self.set_status(f"Copied '{name}' to clipboard.")


class DetailPage(BasePage):
    # Detail view with sprite, stats, and evolution cycling.
    PAGE_NAME = "detail"

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Detail", "Full Pokémon details")

        body = ttk.Frame(self.content, padding=(6, 6))
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(1, weight=1)
        body.rowconfigure(1, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 12))

        ttk.Label(left, text="Image", font=("TkDefaultFont", 12, "bold")).grid(row=0, column=0, sticky="w")
        self.sprite_label = ttk.Label(left, text="[sprite]", relief="solid", padding=(14, 14), width=22)
        self.sprite_label.grid(row=1, column=0, sticky="w", pady=(6, 10))

        self.cry_button = ttk.Button(left, text="Play Cry", command=self.play_selected_cry)
        self.cry_button.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        ttk.Button(left, text="Add to Favourites", command=self.controller.add_selected_to_favourites).grid(row=3, column=0, sticky="ew", pady=(0, 6))
        ttk.Button(left, text="Set as Compare LEFT", command=self._set_left).grid(row=4, column=0, sticky="ew", pady=(0, 6))
        ttk.Button(left, text="Set as Compare RIGHT", command=self._set_right).grid(row=5, column=0, sticky="ew")

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)

        self.title_var = StringVar(value="No Pokémon selected.")
        ttk.Label(right, textvariable=self.title_var, font=("TkDefaultFont", 16, "bold")).grid(row=0, column=0, sticky="w")

        info = ttk.LabelFrame(right, text="Info", padding=(10, 10))
        info.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        info.columnconfigure(1, weight=1)

        self.types_var = StringVar(value="-")
        self.abilities_var = StringVar(value="-")
        self.size_var = StringVar(value="-")
        self.moves_var = StringVar(value="-")
        self.stats_total_var = StringVar(value="Total: -")
        self.stats_widgets = {}

        ttk.Label(info, text="Types:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Label(info, textvariable=self.types_var).grid(row=0, column=1, sticky="w", pady=2)

        ttk.Label(info, text="Abilities:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Label(info, textvariable=self.abilities_var).grid(row=1, column=1, sticky="w", pady=2)

        ttk.Label(info, text="Size:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Label(info, textvariable=self.size_var).grid(row=2, column=1, sticky="w", pady=2)

        ttk.Label(info, text="Base stats:").grid(row=3, column=0, sticky="nw", padx=(0, 8), pady=2)
        self.stats_frame = ttk.Frame(info)
        self.stats_frame.grid(row=3, column=1, sticky="ew", pady=2)
        self.stats_frame.columnconfigure(1, weight=1)
        for i, key in enumerate(STAT_ORDER):
            label = STAT_LABELS.get(key, key.replace("-", " ").title())
            ttk.Label(self.stats_frame, text=f"{label}:").grid(row=i, column=0, sticky="w")
            bar = ttk.Progressbar(self.stats_frame, maximum=STAT_MAX)
            bar.grid(row=i, column=1, sticky="ew", padx=(6, 8), pady=1)
            val = ttk.Label(self.stats_frame, text="-")
            val.grid(row=i, column=2, sticky="w")
            self.stats_widgets[key] = (bar, val)
        ttk.Label(self.stats_frame, textvariable=self.stats_total_var).grid(
            row=len(STAT_ORDER), column=0, columnspan=3, sticky="w", pady=(4, 0)
        )

        ttk.Label(info, text="Top moves:").grid(row=4, column=0, sticky="nw", padx=(0, 8), pady=2)
        ttk.Label(info, textvariable=self.moves_var, justify="left", wraplength=700).grid(row=4, column=1, sticky="w", pady=2)

        evo = ttk.LabelFrame(right, text="Evolution chain", padding=(10, 10))
        evo.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        evo.columnconfigure(0, weight=1)

        top_evo = ttk.Frame(evo)
        top_evo.grid(row=0, column=0, sticky="ew")
        top_evo.columnconfigure(0, weight=1)
        ttk.Label(top_evo, text="Click to load the evolution chain (may branch):", style="Subheader.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.evo_button = ttk.Button(top_evo, text="Load Evolution", command=self.load_evolution)
        self.evo_button.grid(row=0, column=1, sticky="e")

        self.evolution_var = StringVar(value="(not loaded)")
        ttk.Label(evo, textvariable=self.evolution_var, justify="left", wraplength=760).grid(row=1, column=0, sticky="w", pady=(8, 0))

        self._status.set("Open a Pokémon from Search, Browse, or Favourites.")
        ttk.Label(self.content, textvariable=self._status, style="Status.TLabel", anchor="w", padding=(8, 6)).grid(
            row=3, column=0, sticky="ew"
        )

        # Keep reference to PhotoImage to avoid garbage collection.
        self._img_ref = None
        self._evo_lines = []
        self._evo_names = []
        self._evo_index = -1
        self._cry_player = CryPlayer()

    def on_show(self):
        p = self.controller.state.get("selected")
        if not p:
            self.title_var.set("No Pokémon selected.")
            self.types_var.set("-")
            self.abilities_var.set("-")
            self.size_var.set("-")
            self.moves_var.set("-")
            self.evolution_var.set("(not loaded)")
            self.sprite_label.configure(text="[sprite]")
            self._img_ref = None
            self._set_stats(None)
            self._reset_evolution_state()
            self.cry_button.state(["disabled"])
            return

        self._render_pokemon(p, reset_evolution=True)

    def _set_stats(self, stats):
        if not stats:
            for key in STAT_ORDER:
                bar, val = self.stats_widgets[key]
                bar.configure(value=0)
                val.configure(text="-")
            self.stats_total_var.set("Total: -")
            return

        total = 0
        for key in STAT_ORDER:
            value = int(stats.get(key, 0))
            total += value
            bar, val = self.stats_widgets[key]
            bar.configure(value=min(value, STAT_MAX))
            val.configure(text=str(value))
        self.stats_total_var.set(f"Total: {total}")

    def _reset_evolution_state(self):
        self._evo_lines = []
        self._evo_names = []
        self._evo_index = -1
        self.evolution_var.set("(not loaded)")
        self.evo_button.configure(text="Load Evolution")

    def _render_pokemon(self, p, reset_evolution):
        # Update all labels, stats, and sprite for the selected Pokemon.
        self.title_var.set(f"{p.name.title()}  (ID: {p.id})")
        self.cry_button.state(["!disabled"])
        self.types_var.set(", ".join([t.title() for t in p.types]) if p.types else "-")
        self.abilities_var.set(", ".join([a.replace('-', ' ').title() for a in p.abilities]) if p.abilities else "-")
        self.size_var.set(f"Height: {p.height_m:.1f} m   Weight: {p.weight_kg:.1f} kg")

        if getattr(p, "top_moves", None):
            self.moves_var.set(", ".join([m.replace("-", " ").title() for m in p.top_moves]))
        else:
            self.moves_var.set("-")

        if reset_evolution:
            self._reset_evolution_state()

        self._set_stats(p.stats)

        img_url = p.official_artwork_url or p.sprite_url
        if img_url and can_use_pillow():
            try:
                photo = load_photoimage_from_url(img_url, max_size=240)
                self.sprite_label.configure(image=photo, text="")
                self._img_ref = photo
            except ImageLoadError:
                self.sprite_label.configure(text="[image failed]")
                self._img_ref = None
        else:
            self.sprite_label.configure(text="[sprite unavailable]")
            self._img_ref = None

        self.set_status(f"Showing details for {p.name.title()}.")

    def play_selected_cry(self):
        # Play the cry audio for the current Pokemon.
        p = self.controller.state.get("selected")
        if not p or not getattr(p, "id", None):
            messagebox.showinfo("No selection", "Select a Pokémon first.")
            return

        def work():
            self._cry_player.play_cry(p.id)
            return True

        def ok(_):
            self.set_status(f"Played cry for {p.name.title()}.")

        def err(e):
            if isinstance(e, AudioPlayerError):
                messagebox.showerror("Audio error", str(e))
            else:
                messagebox.showerror("Audio error", f"Failed to play cry: {e}")

        self.set_status("Playing cry…")
        self.controller.run_in_thread(work, ok, err)

    def _update_evolution_text(self, current_name):
        lines = list(self._evo_lines)
        if lines:
            lines.append("")
        lines.append(f"Now showing: {current_name.replace('-', ' ').title()} ({self._evo_index + 1}/{len(self._evo_names)})")
        self.evolution_var.set("\n".join(lines))

    def _cycle_evolution(self):
        # Cycle to the next evolution and refresh the detail panel.
        current = self.controller.state.get("selected")
        if not current or not self._evo_names:
            return

        if self._evo_index < 0:
            current_name = str(current.name).lower()
            if current_name in self._evo_names:
                self._evo_index = self._evo_names.index(current_name)
            else:
                self._evo_index = -1

        self._evo_index = (self._evo_index + 1) % len(self._evo_names)
        target = self._evo_names[self._evo_index]
        self._update_evolution_text(target)
        self.set_status(f"Loading evolution: {target.replace('-', ' ').title()}…")

        def work():
            raw = self.controller.api.get_pokemon(target)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.state["selected"] = p
            self._render_pokemon(p, reset_evolution=False)

        def err(e):
            messagebox.showerror("Evolution failed", str(e))
            self.set_status("Evolution load failed.")

        self.controller.run_in_thread(work, ok, err)

    def load_evolution(self):
        # First click loads the chain; later clicks cycle through evolutions.
        p = self.controller.state.get("selected")
        if not p:
            messagebox.showinfo("No selection", "Select a Pokémon first.")
            return
        if not getattr(p, "species_url", None):
            messagebox.showinfo("Unavailable", "This Pokémon has no species URL in the current data.")
            return
        if self._evo_names:
            self._cycle_evolution()
            return

        def work():
            species = self.controller.api.get_species_by_url(p.species_url)
            evo_url = (species.get("evolution_chain") or {}).get("url")
            if not evo_url:
                return ([], [])
            chain = self.controller.api.get_evolution_chain_by_url(evo_url)
            lines = self.controller.api.evolution_lines_from_chain(chain)
            names = self.controller.api.evolution_species(chain)
            return (lines, names)

        def ok(result):
            lines, names = result
            if not names or len(names) <= 1:
                self.evolution_var.set("No evolution data found.")
                self.set_status("No evolution data found.")
                return
            self._evo_lines = lines
            self._evo_names = [str(n).lower() for n in names]
            self._evo_index = -1
            self.evo_button.configure(text="Next Evolution")
            self._cycle_evolution()

        def err(e):
            messagebox.showerror("Evolution failed", str(e))
            self.evolution_var.set("(not loaded)")
            self.set_status("Evolution load failed.")

        self.evolution_var.set("Loading…")
        self.set_status("Loading evolution…")
        self.controller.run_in_thread(work, ok, err)

    def _set_left(self):
        p = self.controller.state.get("selected")
        if not p:
            return
        self.controller.set_compare_side("left", p)

    def _set_right(self):
        p = self.controller.state.get("selected")
        if not p:
            return
        self.controller.set_compare_side("right", p)


class FavouritesPage(BasePage):
    # Persistent favourites list with export support.
    PAGE_NAME = "favourites"
    BACKGROUND_PATH = ALT_BG_IMAGE_PATH
    BACKGROUND_OVERLAY_ALPHA = 60

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Favourites", "Saved Pokémon (persistent)")

        body = ttk.Frame(self.content, padding=(6, 6))
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        lf = ttk.LabelFrame(body, text="Favourites", padding=(8, 8))
        lf.grid(row=0, column=0, sticky="nsew")
        lf.columnconfigure(0, weight=1)
        lf.rowconfigure(0, weight=1)

        self.listbox = Listbox(lf)
        self.listbox.grid(row=0, column=0, sticky="nsew")
        self.listbox.bind("<Double-Button-1>", lambda _e: self.open_selected())
        self.listbox.configure(
            background=THEME["panel_alt"],
            foreground=THEME["text"],
            selectbackground=THEME["accent"],
            selectforeground=THEME["button_text"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )

        sb = ttk.Scrollbar(lf, orient="vertical", command=self.listbox.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.listbox.configure(yscrollcommand=sb.set)

        btns = ttk.Frame(body)
        btns.grid(row=1, column=0, sticky="w", pady=(10, 0))
        ttk.Button(btns, text="Open Details", command=self.open_selected).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(btns, text="Remove Selected", command=self.remove_selected).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(btns, text="Clear All", command=self.clear_all).grid(row=0, column=2)
        ttk.Button(btns, text="Export CSV", command=self.export_csv).grid(row=0, column=3, padx=(8, 0))

        self._status.set("Favourites are stored in data/favourites.json (export: data/favourites_export.csv)")
        ttk.Label(self.content, textvariable=self._status, style="Status.TLabel", anchor="w", padding=(8, 6)).grid(
            row=3, column=0, sticky="ew"
        )

        self._favs = []

    def on_show(self):
        self.refresh()

    def refresh(self):
        # Reload favourites from disk and refresh the listbox.
        self.controller.favs.load()
        self._favs = list(self.controller.favs.items)
        self.listbox.delete(0, "end")
        for f in self._favs:
            self.listbox.insert("end", f"{f.id:>4}  {f.name}")
        self.set_status(f"Loaded {len(self._favs)} favourites.")

    def _selected_fav(self):
        sel = self.listbox.curselection()
        if not sel:
            return None
        idx = sel[0]
        if idx < 0 or idx >= len(self._favs):
            return None
        return self._favs[idx]

    def open_selected(self):
        fav = self._selected_fav()
        if not fav:
            messagebox.showinfo("Select an item", "Select a favourite first.")
            return

        def work():
            raw = self.controller.api.get_pokemon(fav.id)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.select_pokemon(p)

        def err(e):
            messagebox.showerror("Open failed", str(e))

        self.controller.run_in_thread(work, ok, err)

    def remove_selected(self):
        fav = self._selected_fav()
        if not fav:
            return
        removed = self.controller.favs.remove_by_id(fav.id)
        if removed:
            self.refresh()

    def clear_all(self):
        if not self.controller.favs.items:
            return
        if messagebox.askyesno("Clear favourites", "Remove all favourites?"):
            self.controller.favs.clear()
            self.refresh()

    def export_csv(self):
        out = self.controller.favs.export_csv("data/favourites_export.csv")
        messagebox.showinfo("Exported", f"Exported favourites to:\n{out}")


class ComparePage(BasePage):
    # Side-by-side stat comparison with sprite previews.
    PAGE_NAME = "compare"

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.header("Compare", "Compare two Pokémon by base stats")

        # Inputs at the top, comparison output below.
        body = ttk.Frame(self.content, padding=(6, 6))
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(2, weight=1)

        form = ttk.LabelFrame(body, text="Inputs", padding=(10, 10))
        form.grid(row=0, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(form, text="Left (name/id):").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.left_var = StringVar()
        self.left_entry = ttk.Entry(form, textvariable=self.left_var)
        self.left_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.left_entry.bind("<Return>", lambda _e: self.load_left())

        ttk.Label(form, text="Right (name/id):").grid(row=0, column=2, sticky="w", padx=(0, 8))
        self.right_var = StringVar()
        self.right_entry = ttk.Entry(form, textvariable=self.right_var)
        self.right_entry.grid(row=0, column=3, sticky="ew")
        self.right_entry.bind("<Return>", lambda _e: self.load_right())

        btns = ttk.Frame(form)
        btns.grid(row=1, column=3, sticky="e", pady=(8, 0))
        ttk.Button(btns, text="Load Left", command=self.load_left).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(btns, text="Load Right", command=self.load_right).grid(row=0, column=1)

        out = ttk.LabelFrame(body, text="Comparison", padding=(10, 10))
        out.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        out.columnconfigure(0, weight=1)
        out.rowconfigure(2, weight=1)

        self.out_var = StringVar(value="Tip: From Detail page, you can set Left/Right quickly.")
        ttk.Label(out, textvariable=self.out_var, justify="left").grid(row=0, column=0, sticky="w")

        # Sprite preview row for quick visual comparison.
        sprite_row = ttk.Frame(out)
        sprite_row.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        sprite_row.columnconfigure(0, weight=1)
        sprite_row.columnconfigure(1, weight=1)

        self.left_sprite_label = ttk.Label(sprite_row, text="[left sprite]", anchor="center")
        self.left_sprite_label.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.right_sprite_label = ttk.Label(sprite_row, text="[right sprite]", anchor="center")
        self.right_sprite_label.grid(row=0, column=1, sticky="ew")
        self._left_sprite_ref = None
        self._right_sprite_ref = None

        stats = ttk.Frame(out)
        stats.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        stats.columnconfigure(1, weight=1)
        stats.columnconfigure(3, weight=1)

        ttk.Label(stats, text="Stat").grid(row=0, column=0, sticky="w")
        ttk.Label(stats, text="Left").grid(row=0, column=1, columnspan=2, sticky="w")
        ttk.Label(stats, text="Right").grid(row=0, column=3, columnspan=2, sticky="w")

        self.compare_stat_widgets = {}
        for i, key in enumerate(STAT_ORDER, start=1):
            label = STAT_LABELS.get(key, key.replace("-", " ").title())
            ttk.Label(stats, text=label).grid(row=i, column=0, sticky="w")
            left_bar = ttk.Progressbar(stats, maximum=STAT_MAX)
            left_bar.grid(row=i, column=1, sticky="ew", padx=(0, 6), pady=1)
            left_val = ttk.Label(stats, text="-")
            left_val.grid(row=i, column=2, sticky="w")
            right_bar = ttk.Progressbar(stats, maximum=STAT_MAX)
            right_bar.grid(row=i, column=3, sticky="ew", padx=(12, 6), pady=1)
            right_val = ttk.Label(stats, text="-")
            right_val.grid(row=i, column=4, sticky="w")
            self.compare_stat_widgets[key] = (left_bar, left_val, right_bar, right_val)

        self._status.set("Load two Pokémon to compare totals and stat-by-stat advantages.")
        ttk.Label(self.content, textvariable=self._status, style="Status.TLabel", anchor="w", padding=(8, 6)).grid(
            row=3, column=0, sticky="ew"
        )

    def on_show(self):
        left = self.controller.state.get("compare_left")
        right = self.controller.state.get("compare_right")
        if left and not self.left_var.get().strip():
            self.left_var.set(str(left.id))
        if right and not self.right_var.get().strip():
            self.right_var.set(str(right.id))
        self.render()

    def load_left(self):
        q = self.left_var.get().strip()
        if not q:
            messagebox.showwarning("Missing input", "Enter a Pokémon name/id for LEFT.")
            return

        def work():
            raw = self.controller.api.get_pokemon(q)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.state["compare_left"] = p
            self.render()
            self.set_status(f"Loaded LEFT: {p.name.title()}")

        def err(e):
            messagebox.showerror("Load left failed", str(e))

        self.controller.run_in_thread(work, ok, err)

    def load_right(self):
        q = self.right_var.get().strip()
        if not q:
            messagebox.showwarning("Missing input", "Enter a Pokémon name/id for RIGHT.")
            return

        def work():
            raw = self.controller.api.get_pokemon(q)
            return self.controller.api.parse_pokemon(raw)

        def ok(p):
            self.controller.state["compare_right"] = p
            self.render()
            self.set_status(f"Loaded RIGHT: {p.name.title()}")

        def err(e):
            messagebox.showerror("Load right failed", str(e))

        self.controller.run_in_thread(work, ok, err)

    def render(self):
        # Build the comparison summary and refresh stat bars/sprites.
        left = self.controller.state.get("compare_left")
        right = self.controller.state.get("compare_right")

        if not left or not right:
            self.out_var.set("Load both LEFT and RIGHT Pokémon to compare.")
            self._set_compare_stats(None, None)
            self._set_compare_sprites(None, None)
            return

        def total(p):
            return sum(int(p.stats.get(k, 0)) for k in STAT_ORDER)

        left_total = total(left)
        right_total = total(right)

        lines = []
        lines.append(f"LEFT:  {left.name.title()} (ID {left.id})  — Total: {left_total}")
        lines.append(f"RIGHT: {right.name.title()} (ID {right.id}) — Total: {right_total}")

        left_wins = 0
        right_wins = 0

        for k in STAT_ORDER:
            l = int(left.stats.get(k, 0))
            r = int(right.stats.get(k, 0))
            if l > r:
                left_wins += 1
            elif r > l:
                right_wins += 1
        if left_wins > right_wins:
            winner = f"Winner: LEFT ({left_wins} vs {right_wins})"
        elif right_wins > left_wins:
            winner = f"Winner: RIGHT ({right_wins} vs {left_wins})"
        else:
            winner = f"Overall: Tie ({left_wins} vs {right_wins})"

        lines.append(f"Stat wins: LEFT {left_wins}, RIGHT {right_wins}")
        lines.append(winner)

        self.out_var.set("\n".join(lines))
        self._set_compare_stats(left.stats, right.stats)
        self._set_compare_sprites(left, right)

    def _set_compare_stats(self, left_stats, right_stats):
        if not left_stats or not right_stats:
            for key in STAT_ORDER:
                left_bar, left_val, right_bar, right_val = self.compare_stat_widgets[key]
                left_bar.configure(value=0)
                right_bar.configure(value=0)
                left_val.configure(text="-")
                right_val.configure(text="-")
            return

        for key in STAT_ORDER:
            l_val = int(left_stats.get(key, 0))
            r_val = int(right_stats.get(key, 0))
            left_bar, left_val, right_bar, right_val = self.compare_stat_widgets[key]
            left_bar.configure(value=min(l_val, STAT_MAX))
            right_bar.configure(value=min(r_val, STAT_MAX))
            left_val.configure(text=str(l_val))
            right_val.configure(text=str(r_val))

    def _set_compare_sprites(self, left, right):
        self._left_sprite_ref = None
        self._right_sprite_ref = None

        def set_sprite(label, data, side):
            if not data:
                label.configure(text=f"[{side} sprite]", image="")
                return
            img_url = data.official_artwork_url or data.sprite_url
            if img_url and can_use_pillow():
                try:
                    photo = load_photoimage_from_url(img_url, max_size=120)
                    label.configure(image=photo, text="")
                    return photo
                except ImageLoadError:
                    label.configure(text="[image failed]", image="")
                    return None
            label.configure(text="[sprite unavailable]", image="")
            return None

        self._left_sprite_ref = set_sprite(self.left_sprite_label, left, "left")
        self._right_sprite_ref = set_sprite(self.right_sprite_label, right, "right")
