import urllib.request
import os

icons = {
    "attack":       "https://oldschool.runescape.wiki/images/Attack_icon.png",
    "hitpoints":    "https://oldschool.runescape.wiki/images/Hitpoints_icon.png",
    "mining":       "https://oldschool.runescape.wiki/images/Mining_icon.png",
    "strength":     "https://oldschool.runescape.wiki/images/Strength_icon.png",
    "agility":      "https://oldschool.runescape.wiki/images/Agility_icon.png",
    "smithing":     "https://oldschool.runescape.wiki/images/Smithing_icon.png",
    "defence":      "https://oldschool.runescape.wiki/images/Defence_icon.png",
    "herblore":     "https://oldschool.runescape.wiki/images/Herblore_icon.png",
    "fishing":      "https://oldschool.runescape.wiki/images/Fishing_icon.png",
    "ranged":       "https://oldschool.runescape.wiki/images/Ranged_icon.png",
    "thieving":     "https://oldschool.runescape.wiki/images/Thieving_icon.png",
    "cooking":      "https://oldschool.runescape.wiki/images/Cooking_icon.png",
    "prayer":       "https://oldschool.runescape.wiki/images/Prayer_icon.png",
    "crafting":     "https://oldschool.runescape.wiki/images/Crafting_icon.png",
    "firemaking":   "https://oldschool.runescape.wiki/images/Firemaking_icon.png",
    "magic":        "https://oldschool.runescape.wiki/images/Magic_icon.png",
    "fletching":    "https://oldschool.runescape.wiki/images/Fletching_icon.png",
    "woodcutting":  "https://oldschool.runescape.wiki/images/Woodcutting_icon.png",
    "runecrafting": "https://oldschool.runescape.wiki/images/Runecraft_icon.png",
    "slayer":       "https://oldschool.runescape.wiki/images/Slayer_icon.png",
    "farming":      "https://oldschool.runescape.wiki/images/Farming_icon.png",
    "construction": "https://oldschool.runescape.wiki/images/Construction_icon.png",
    "hunter":       "https://oldschool.runescape.wiki/images/Hunter_icon.png",
    "sailing": "https://oldschool.runescape.wiki/images/Sailing_icon.png",

    # ── Ironman chat badges ───────────────────────────────────────────────────
    "ironman":              "https://oldschool.runescape.wiki/images/Ironman_chat_badge.png",
    "hardcore_ironman":     "https://oldschool.runescape.wiki/images/Hardcore_ironman_chat_badge.png",
    "ultimate_ironman":     "https://oldschool.runescape.wiki/images/Ultimate_ironman_chat_badge.png",
    "group_ironman":        "https://oldschool.runescape.wiki/images/Group_ironman_chat_badge.png",
    "hardcore_group_ironman": "https://oldschool.runescape.wiki/images/Hardcore_group_ironman_chat_badge.png",
    "unranked_group_ironman": "https://oldschool.runescape.wiki/images/Unranked_group_ironman_chat_badge.png",
}

headers = {"User-Agent": "osrs-display/1.0 (raspberry pi project)"}

for name, url in icons.items():
    dest = f"icons/{name}.png"
    if not os.path.exists(dest):
        print(f"Downloading {name}...")
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as resp, open(dest, "wb") as f:
            f.write(resp.read())
    else:
        print(f"Skipping {name} (already exists)")

print("Done!")
