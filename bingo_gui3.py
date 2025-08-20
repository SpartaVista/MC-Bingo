import os, sys
base = os.path.dirname(os.path.abspath(sys.executable))
sys.path.append(os.path.join(base, "Lib"))
sys.path.append(os.path.join(base, "DLLs"))

import random
import os
import re
import json
import csv
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk, ImageDraw
from difflib import get_close_matches

# ----------------------------
# Item categories
# ----------------------------
items = {
    "easy": [
        "Dark Oak Log", "Spruce Log", "Apple", "Coal", "Stick",
        "Feather", "Cooked Porkchop", "Leather", "Carrot", "Bricks",
        "Potato", "Sugar Cane", "Melon Slice", "Cactus", "Egg",
        "Bread", "TNT", "Snowball", "Lilypad", "Firefly Bush",
        "Honey", "Beetroot Soup", "Cooked Beef", "Armor Stand", "Bookshelf",
        "Saddle", "Blast Furnace", "Bundle", "Campfire", "Dried Kelp Block",
        "Firework Rocket",
    ],
    "medium": [
        "Iron Ingot", "Bow", "Compass", "Pumpkin", "Golden Apple",
        "Ender Pearl", "Honey Bottle", "Redstone Dust", "Mushroom Stew", "Map",
        "Glowstone Dust", "Bone Block", "Tropical Fish", "Lapis Lazuli", "Amethyst Shard",
        "Phantom Membrane", "Bee Nest", "Bee Hive", "Anvil", "Clock",
        "Pumpkin Pie", "Chiseled Tuff", "Deepslate",
    ],
    "hard": [
        "Diamond", "Enchanted Book", "Trident", "Music Disc", "Emerald",
        "Nether Wart", "Obsidian", "Turtle Shell", "Experience Bottle", "Popped Chorus Fruit",
        "Crossbow", "Shield", "Bell", "Cake", "Fire Charge",
        "Magma Cream", "Fishing Rod", "Bow", "Brewing Stand", "Spectral Arrow",
        "Diamond Sword", "Diamond Pickaxe", "Diamond Hoe", "Enchanting Table", "Pufferfish Bucket",
        "Lava Bucket", "Axolotl Bucket", "Slimeball", "Name Tag", "Rabbit Stew",
        "Resin Clump", "Blaze Rod", "Ghast Tear", "Sea Lantern",
    ],
    "very_hard": [
        "Nether Star", "Beacon", "Dragon Breath", "Wither Skeleton Skull", "Totem of Undying",
        "Dragon Egg", "Shulker Shell", "Ancient Debris", "Netherite Ingot", "Heart of the Sea",
        "Golden Apple", "Pigstep Disc", "Sponge", "End Crystal", "Diamond Armor",
        "Ender Dragon Head", "Conduit", "Elytra", "Disc 5", "Disc 11",
        "Froglight",
    ]
}

SIZE = 5
IMG_SIZE = 128
IMG_DIR = "images"
STATE_FILE = "bingo_state.json"

# ----------------------------
# Utility: Normalize & Image Lookup
# ----------------------------
def normalize(name: str) -> str:
    return re.sub(r'\W+', '_', name.lower())

def find_item_image(name):
    norm = normalize(name)
    files = [f for f in os.listdir(IMG_DIR) if f.lower().endswith(".png")]
    if not files:
        return None

    # Special: Music discs
    if "music disc" in name.lower() or "disc" in name.lower():
        disc_files = [f for f in files if f.startswith("music_disc")]
        if not disc_files:
            return None
        if name.lower() == "music disc":
            return os.path.join(IMG_DIR, random.choice(disc_files))
        keywords = name.lower().replace("disc", "").strip()
        candidates = [f for f in disc_files if keywords in f.lower()]
        if candidates:
            return os.path.join(IMG_DIR, candidates[0])
        return os.path.join(IMG_DIR, random.choice(disc_files))

    # Exact match
    exact = [f for f in files if os.path.splitext(f.lower())[0] == norm]
    if exact:
        return os.path.join(IMG_DIR, exact[0])

    # Fuzzy match
    close = get_close_matches(norm, [os.path.splitext(f)[0].lower() for f in files], n=1, cutoff=0.6)
    if close:
        match = [f for f in files if os.path.splitext(f)[0].lower() == close[0]][0]
        return os.path.join(IMG_DIR, match)

    return None

# ----------------------------
# Card generation
# ----------------------------
def generate_new_card(difficulty="easy"):
    if difficulty == "easy":
        diff_mapping = {"easy": "tier1", "medium": "tier2", "hard": "tier3"}
    else:
        diff_mapping = {"medium": "tier1", "hard": "tier2", "very_hard": "tier3"}

    # Pattern ensures 2x tier1, 2x tier2, 1x tier3 per row/col/diag
    pattern = [
        ["tier1", "tier1", "tier2", "tier2", "tier3"],
        ["tier2", "tier3", "tier1", "tier1", "tier2"],
        ["tier3", "tier2", "tier2", "tier1", "tier1"],
        ["tier1", "tier2", "tier3", "tier2", "tier1"],
        ["tier2", "tier1", "tier1", "tier3", "tier2"],
    ]

    chosen_set = set()
    used_disc = False
    item_grid = [[None]*SIZE for _ in range(SIZE)]

    for r in range(SIZE):
        for c in range(SIZE):
            tier = pattern[r][c]
            diff = [k for k, v in diff_mapping.items() if v == tier][0]
            pool = [i for i in items[diff] if i not in chosen_set]

            # enforce music disc limit
            if not used_disc and any("disc" in i.lower() for i in pool):
                candidates = [i for i in pool if "disc" in i.lower()]
                pick = random.choice(candidates)
                used_disc = True
            else:
                pool = [i for i in pool if "disc" not in i.lower()]
                pick = random.choice(pool)

            chosen_set.add(pick)
            item_grid[r][c] = pick

    return {"grid": item_grid, "checked": [], "difficulty": difficulty}

# ----------------------------
# Persistence
# ----------------------------
def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return generate_new_card("easy")

# ----------------------------
# GUI
# ----------------------------
class BingoGUI:
    def __init__(self, root, state):
        self.root = root
        self.root.title("Minecraft Bingo")
        self.state = state

        self.images = {}
        self.buttons = {}
        self.item_grid = state["grid"]
        self.checked = set(tuple(x) for x in state["checked"])

        # difficulty tracking
        self.current_difficulty = state["difficulty"]
        self.next_difficulty = self.current_difficulty

        # title
        self.title_label = tk.Label(root, text=f"Minecraft Bingo — {self.current_difficulty.capitalize()}",
                                    font=("Arial", 16, "bold"))
        self.title_label.grid(row=0, column=0, columnspan=SIZE, pady=(10, 5))

        # grid frame
        self.grid_frame = tk.Frame(root)
        self.grid_frame.grid(row=1, column=0, columnspan=SIZE)
        self.build_grid()

        # controls
        self.diff_btn = tk.Button(root, text=f"New Difficulty: {'Easy' if self.current_difficulty == 'easy' else 'Hard'}",
                                  command=self.toggle_difficulty)
        self.diff_btn.grid(row=2, column=0, columnspan=SIZE//2, pady=5)

        gen_btn = tk.Button(root, text="Generate New Card", command=self.confirm_new_card)
        gen_btn.grid(row=2, column=SIZE//2, columnspan=SIZE//2, pady=5)

    def build_grid(self):
        for r in range(SIZE):
            for c in range(SIZE):
                item = self.item_grid[r][c]
                checked = (r, c) in self.checked
                self.create_cell(r, c, item, checked)

    def create_cell(self, r, c, item, checked):
        path = find_item_image(item)
        if path and os.path.exists(path):
            icon = Image.open(path).convert("RGBA").resize((IMG_SIZE, IMG_SIZE), Image.NEAREST)
        else:
            icon = Image.new("RGB", (IMG_SIZE, IMG_SIZE), (200, 200, 200))
            d = ImageDraw.Draw(icon)
            d.text((10, IMG_SIZE//3), "?", fill="black")

        if checked:
            overlay = Image.new("RGBA", (IMG_SIZE, IMG_SIZE), (50, 50, 50, 180))
            icon = Image.alpha_composite(icon, overlay)

        photo = ImageTk.PhotoImage(icon)
        btn = tk.Button(self.grid_frame, image=photo, command=lambda r=r, c=c: self.toggle_check(r, c))
        btn.image = photo
        btn.grid(row=r, column=c)
        self.buttons[(r, c)] = btn

    def toggle_check(self, r, c):
        if (r, c) in self.checked:
            self.checked.remove((r, c))
        else:
            self.checked.add((r, c))
        self.create_cell(r, c, self.item_grid[r][c], (r, c) in self.checked)
        self.save_progress()

    def toggle_difficulty(self):
        self.next_difficulty = "hard" if self.next_difficulty == "easy" else "easy"
        self.diff_btn.config(text=f"New Difficulty: {self.next_difficulty.capitalize()}")

    def confirm_new_card(self):
        if messagebox.askyesno("Confirm", "Are you sure you want to generate a new card?"):
            new_state = generate_new_card(self.next_difficulty)
            self.item_grid = new_state["grid"]
            self.checked = set()
            self.current_difficulty = self.next_difficulty
            self.build_grid()
            self.title_label.config(text=f"Minecraft Bingo — {self.current_difficulty.capitalize()}")
            self.save_progress()

    def save_progress(self):
        state = {
            "grid": self.item_grid,
            "checked": [list(pos) for pos in self.checked],
            "difficulty": self.current_difficulty
        }
        save_state(state)

# ----------------------------
# Main
# ----------------------------
def main():
    state = load_state()
    root = tk.Tk()
    app = BingoGUI(root, state)
    root.mainloop()

if __name__ == "__main__":
    main()
