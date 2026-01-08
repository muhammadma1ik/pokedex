import random
import threading
from tkinter import Tk, messagebox
from tkinter import ttk

from services.pokeapi_client import PokeApiClient
from services.storage import FavouritesStore, Favourite
from ui.pages import HomePage, SearchPage, BrowsePage, DetailPage, FavouritesPage, ComparePage
from ui.theme import THEME, apply_theme


# Main application window that owns all pages and shared state.
class App(Tk):
    def __init__(self):
        super().__init__()

        # Apply ttk theme and base window style.
        apply_theme(self)
        self.configure(bg=THEME["page_bg"])

        self.title("Pokédex Utility Suite")
        self.geometry("1040x680")
        self.minsize(920, 600)

        # API client + persistence store.
        self.api = PokeApiClient(timeout=10)
        self.favs = FavouritesStore(path="data/favourites.json")
        self.favs.load()

        # Shared app state between pages.
        self.state = {
            "selected": None,
            "compare_left": None,
            "compare_right": None,
            "pokemon_count": None,
        }

        # Layout: sidebar + content container.
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self, on_nav=self.show_page)
        self.sidebar.grid(row=0, column=0, sticky="ns")

        self.container = ttk.Frame(self, padding=12, style="PageContainer.TFrame")
        self.container.grid(row=0, column=1, sticky="nsew")
        self.container.columnconfigure(0, weight=1)
        self.container.rowconfigure(0, weight=1)

        # Create and stack all pages.
        self.pages = {}
        for PageCls in (HomePage, SearchPage, BrowsePage, DetailPage, FavouritesPage, ComparePage):
            page = PageCls(self.container, self)
            self.pages[PageCls.PAGE_NAME] = page
            page.grid(row=0, column=0, sticky="nsew")

        # Global key bindings.
        self.bind("<Escape>", lambda _e: self.show_page(HomePage.PAGE_NAME))
        self.bind("<Control-f>", lambda _e: self.show_page(SearchPage.PAGE_NAME))

        self.show_page(HomePage.PAGE_NAME)

    def show_page(self, name):
        # Raise the requested page to the top.
        page = self.pages.get(name)
        if not page:
            messagebox.showerror("Navigation error", f"Unknown page: {name}")
            return
        if hasattr(page, "on_show"):
            page.on_show()
        page.tkraise()
        self.sidebar.highlight(name)

    def run_in_thread(self, work_fn, on_success, on_error):
        # Run background work and update the UI on completion.
        def runner():
            try:
                result = work_fn()
            except Exception as e:
                self.after(0, lambda: on_error(e))
                return
            self.after(0, lambda: on_success(result))

        t = threading.Thread(target=runner, daemon=True)
        t.start()

    # Shared actions used by multiple pages.
    def select_pokemon(self, data):
        # Store selection and jump straight to the Detail page.
        self.state["selected"] = data
        self.show_page(DetailPage.PAGE_NAME)

    def add_selected_to_favourites(self):
        # Save the current selection to disk if it is not already saved.
        p = self.state.get("selected")
        if not p:
            messagebox.showinfo("No selection", "Select a Pokemon first.")
            return
        added = self.favs.add(Favourite(p.id, p.name))
        if added:
            messagebox.showinfo("Saved", f"Added {p.name.title()} to favourites.")
        else:
            messagebox.showinfo("Already saved", f"{p.name.title()} is already in favourites.")

    def set_compare_side(self, side, data):
        # Save the compare side and open the compare page.
        if side == "left":
            self.state["compare_left"] = data
        else:
            self.state["compare_right"] = data
        self.show_page(ComparePage.PAGE_NAME)

    def get_pokemon_count(self):
        # Cache the total count to reduce API calls.
        if isinstance(self.state.get("pokemon_count"), int):
            return int(self.state["pokemon_count"])
        data = self.api.list_pokemon(limit=1, offset=0)
        count = int(data.get("count", 1010))
        self.state["pokemon_count"] = count
        return count

    def random_pokemon_id(self):
        count = self.get_pokemon_count()
        return random.randint(1, max(1, count))


# Simple sidebar for navigation between pages.
class Sidebar(ttk.Frame):
    def __init__(self, parent, on_nav):
        super().__init__(parent, padding=(10, 12), style="Sidebar.TFrame")
        self.on_nav = on_nav
        self.configure(width=230)
        self.grid_propagate(False)

        ttk.Label(self, text="Pokédex Menu", style="Sidebar.TLabel", font=("TkDefaultFont", 14, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )

        self.buttons = {}
        items = [
            (HomePage.PAGE_NAME, "Home"),
            (SearchPage.PAGE_NAME, "Search"),
            (BrowsePage.PAGE_NAME, "Browse"),
            (DetailPage.PAGE_NAME, "Detail"),
            (FavouritesPage.PAGE_NAME, "Favourites"),
            (ComparePage.PAGE_NAME, "Compare"),
        ]
        for i, (name, label) in enumerate(items, start=1):
            b = ttk.Button(self, text=label, command=lambda n=name: self.on_nav(n), style="Nav.TButton")
            b.grid(row=i, column=0, sticky="ew", pady=4)
            self.buttons[name] = b

        self.rowconfigure(len(items) + 1, weight=1)
        ttk.Label(
            self,
            text="Shortcuts:\n• Ctrl+F: Search\n• Esc: Home",
            justify="left",
            style="SidebarMuted.TLabel",
        ).grid(row=len(items) + 2, column=0, sticky="w", pady=(14, 0))

    def highlight(self, page_name):
        # Disable the active page button to indicate selection.
        for name, btn in self.buttons.items():
            if name == page_name:
                btn.state(["disabled"])
            else:
                btn.state(["!disabled"])
