import pygame
import requests
import time
import os
import sys
import json
import configparser
from urllib.parse import quote

_cfg = configparser.ConfigParser()
_cfg.read("config.ini")

# Config values
USERNAME      = _cfg["Player"]["username"]
ACCOUNT_TYPE  = _cfg["Player"]["account_type"]
SCREEN_W      = _cfg.getint("Display", "screen_w")
SCREEN_H      = _cfg.getint("Display", "screen_h")
FPS           = _cfg.getint("Display", "fps")
REFRESH_SECS  = _cfg.getint("Refresh", "refresh_secs")
FONT_BOLD    = _cfg["Display"]["font_path_bold"]
FONT_REGULAR = _cfg["Display"]["font_path_regular"]

# OSRS hiscores API
_ENDPOINTS = {
    "normal":                 "hiscore_oldschool",
    "ironman":                "hiscore_oldschool_ironman",
    "hardcore_ironman":       "hiscore_oldschool_hardcore_ironman",
    "ultimate_ironman":       "hiscore_oldschool_ultimate",
    "group_ironman":          "hiscore_oldschool_ironman",
    "hardcore_group_ironman": "hiscore_oldschool",
}

_endpoint = _ENDPOINTS.get(ACCOUNT_TYPE)
if _endpoint is None:
    raise ValueError(f"Unknown account_type '{ACCOUNT_TYPE}' in config.ini")

API_URL = f"https://secure.runescape.com/m={_endpoint}/index_lite.ws?player={quote(USERNAME)}"

# Skill order matches the API response exactly
SKILLS = [
    "Overall",
    "Attack",    "Defence",    "Strength",
    "Hitpoints", "Ranged",     "Prayer",
    "Magic",     "Cooking",    "Woodcutting",
    "Fletching", "Fishing",    "Firemaking",
    "Crafting",  "Smithing",   "Mining",
    "Herblore",  "Agility",    "Thieving",
    "Slayer",    "Farming",    "Runecrafting",
    "Hunter",    "Construction", "Sailing",
]

# Layout: 3 columns of 8 skills (Overall spans top)
# Matches the in-game stats panel layout
LAYOUT = [
    ("Attack",       0, 0), ("Hitpoints",    1, 0), ("Mining",       2, 0),
    ("Strength",     0, 1), ("Agility",      1, 1), ("Smithing",     2, 1),
    ("Defence",      0, 2), ("Herblore",     1, 2), ("Fishing",      2, 2),
    ("Ranged",       0, 3), ("Thieving",     1, 3), ("Cooking",      2, 3),
    ("Prayer",       0, 4), ("Crafting",     1, 4), ("Firemaking",   2, 4),
    ("Magic",        0, 5), ("Fletching",    1, 5), ("Woodcutting",  2, 5),
    ("Runecrafting", 0, 6), ("Slayer",       1, 6), ("Farming",      2, 6),
    ("Construction", 0, 7), ("Hunter",       1, 7), ("Sailing",      2, 7),
]

# ── Colours (OSRS palette) ───────────────────────────────────────────────────
BG_COLOUR     = (60,  43,  30)   # dark brown panel
CELL_COLOUR   = (70,  51,  36)   # slightly lighter cell
BORDER_COLOUR = (30,  20,  10)   # dark border
GOLD          = (255, 204,  51)   # level numbers
ORANGE        = (255, 140,   0)   # total level
WHITE         = (255, 255, 255)
GREY          = (160, 160, 160)
RED           = (220,  60,  60)   # error text
GREEN         = ( 80, 220,  80)   # XP gained today
IRONMAN_GREY  = (180, 180, 180)

# ── Hiscores fetch ───────────────────────────────────────────────────────────
def fetch_stats():
    try:
        r = requests.get(API_URL, timeout=10)
        r.raise_for_status()
        lines = r.text.strip().split("\n")
        stats = {}
        for i, skill in enumerate(SKILLS):
            if i >= len(lines):
                break
            parts = lines[i].split(",")
            rank  = int(parts[0]) if parts[0] != "-1" else -1
            level = int(parts[1]) if len(parts) > 1 else 1
            xp    = int(parts[2]) if len(parts) > 2 else 0
            stats[skill] = {"rank": rank, "level": level, "xp": xp}
        return stats, None
    except Exception as e:
        return None, str(e)

BASELINE_FILE = "xp_baseline.json"

def load_baseline():
    """Load today's XP baseline for the current USERNAME from disk."""
    try:
        with open(BASELINE_FILE, "r") as f:
            data = json.load(f)
        entry = data.get(USERNAME, {})
        today = time.strftime("%Y-%m-%d")
        if entry.get("date") == today:
            return today, entry.get("xp", {})
        return None, {}
    except Exception:
        return None, {}


def save_baseline(date_str, stats):
    """Save XP baseline for the current USERNAME, preserving other accounts."""
    xp = {skill: info["xp"] for skill, info in stats.items()}
    try:
        # Load existing data so other accounts aren't overwritten
        try:
            with open(BASELINE_FILE, "r") as f:
                data = json.load(f)
        except Exception:
            data = {}
        data[USERNAME] = {"date": date_str, "xp": xp}
        with open(BASELINE_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass


def get_xp_gained(skill, stats, baseline_xp):
    """Return XP gained today for a skill, or 0 if no baseline."""
    if not stats or skill not in stats or skill not in baseline_xp:
        return 0
    gained = stats[skill]["xp"] - baseline_xp[skill]
    return max(0, gained)

def fmt_gained(xp):
    """Format gained XP for display."""
    if xp <= 0:
        return ""
    if xp >= 1_000_000:
        return f"+{xp/1_000_000:.2f}m"
    if xp >= 1_000:
        return f"+{xp//1_000}k"
    return f"+{xp}"


def main():
    if _cfg["Display"]["sdl_videodriver"]:
        os.environ["SDL_VIDEODRIVER"] = _cfg["Display"]["sdl_videodriver"]
    if _cfg["Display"]["sdl_audiodriver"]:
        os.environ["SDL_AUDIODRIVER"] = _cfg["Display"]["sdl_audiodriver"]

    pygame.display.init()
    pygame.font.init()

    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("OSRS Stats")
    pygame.mouse.set_visible(False)
    clock  = pygame.time.Clock()

    # Fonts
    font_large  = pygame.font.Font(FONT_BOLD,    22)
    font_med    = pygame.font.Font(FONT_BOLD,    16)
    font_small  = pygame.font.Font(FONT_REGULAR, 13)

    # Load icons (scale to fit cell)
    icons = {}
    icon_size = 28
    for skill in SKILLS:
        path = f"icons/{skill.lower()}.png"
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert_alpha()
                icons[skill] = pygame.transform.smoothscale(img, (icon_size, icon_size))
            except Exception:
                pass
    ironman_icon = None
    ironman_path = f"icons/{ACCOUNT_TYPE}.png"
    if os.path.exists(ironman_path):
        try:
            img = pygame.image.load(ironman_path).convert_alpha()
            ironman_icon = pygame.transform.smoothscale(img, (22, 22))
        except Exception:
            pass

    # Layout math
    PADDING     = 8
    HEADER_H    = 70   # username + total level bar
    CELL_W      = (SCREEN_W - PADDING * 2) // 3
    CELL_H      = (SCREEN_H - HEADER_H - PADDING * 2) // 8
    GRID_X      = PADDING
    GRID_Y      = HEADER_H + PADDING

    stats       = None
    error       = None
    last_fetch  = 0
    last_fetch_time = "Never"
    baseline_date, baseline_xp = load_baseline()

    def draw_header(stats, last_fetch_time, error, baseline_xp):
        # Background bar
        pygame.draw.rect(screen, (40, 28, 18), (0, 0, SCREEN_W, HEADER_H))
        pygame.draw.line(screen, BORDER_COLOUR, (0, HEADER_H), (SCREEN_W, HEADER_H), 2)

        # Ironman helmet symbol (⚔ fallback to text)
        title = font_large.render(f"{USERNAME}", True, IRONMAN_GREY)
        if ironman_icon:
            screen.blit(ironman_icon, (PADDING, 10))
            screen.blit(title, (PADDING + 28, 10))
        else:
            screen.blit(title, (PADDING, 10))

        if stats:
            overall = stats.get("Overall", {})
            total_lvl = overall.get("level", 0)
            total_xp  = overall.get("xp",    0)
            rank      = overall.get("rank",  -1)

            lvl_text  = font_large.render(f"Total Level: {total_lvl:,}", True, ORANGE)
            lvl_x = (SCREEN_W - lvl_text.get_width()) // 2
            screen.blit(lvl_text, (lvl_x, 10))

            # Total XP + gained today
            xp_label = f"Total XP: {total_xp:,}   Rank: {'#'+str(rank) if rank>0 else 'Unranked'}"
            xp_surf = font_small.render(xp_label, True, GREY)
            screen.blit(xp_surf, (PADDING, 38))

            total_gained = sum(
                max(0, stats[s]["xp"] - baseline_xp.get(s, stats[s]["xp"]))
                for s in stats if s != "Overall"
            )
            if total_gained > 0:
                gained_str = fmt_gained(total_gained).replace("+", "+")
                gained_surf = font_small.render(f"Today: {gained_str} xp", True, GREEN)
                screen.blit(gained_surf, (PADDING + xp_surf.get_width() + 10, 38))

            # Refresh indicator (with optional error flag)
            ts_surf = font_small.render(f"Updated {last_fetch_time}", True, GREY)
            ts_x = SCREEN_W - ts_surf.get_width() - PADDING
            if error:
                err_surf = font_small.render("⚠ Fetch failed", True, RED)
                screen.blit(err_surf, (ts_x - err_surf.get_width() - 10, 54))
            screen.blit(ts_surf, (ts_x, 54))

    def draw_cell(skill, col, row, stats, baseline_xp):
        x = GRID_X + col * CELL_W
        y = GRID_Y + row * CELL_H
        w = CELL_W - 2
        h = CELL_H - 2

        # Cell background
        pygame.draw.rect(screen, CELL_COLOUR, (x, y, w, h))
        pygame.draw.rect(screen, BORDER_COLOUR, (x, y, w, h), 1)

        # Icon
        icon = icons.get(skill)
        icon_x = x + 4
        icon_y = y + (h - icon_size) // 2
        if icon:
            screen.blit(icon, (icon_x, icon_y))

        # Level
        text_x = icon_x + icon_size + 4
        if stats and skill in stats:
            level = stats[skill]["level"]
            lvl_surf = font_med.render(str(level), True, GOLD)
            screen.blit(lvl_surf, (text_x, y + 4))

            xp = stats[skill]["xp"]
            if xp >= 1_000_000:
                xp_str = f"{xp/1_000_000:.2f}m"
            elif xp >= 1_000:
                xp_str = f"{xp//1_000}k"
            else:
                xp_str = str(xp)
            xp_surf = font_small.render(xp_str, True, GREY)
            bottom_y = y + h - xp_surf.get_height() - 4
            screen.blit(xp_surf, (text_x, bottom_y))

            # XP gained today (green, right-aligned in cell)
            gained = get_xp_gained(skill, stats, baseline_xp)
            gained_str = fmt_gained(gained)
            if gained_str:
                g_surf = font_small.render(gained_str, True, GREEN)
                screen.blit(g_surf, (x + w - g_surf.get_width() - 3, bottom_y))
        else:
            dash = font_med.render("—", True, GREY)
            screen.blit(dash, (text_x, y + 4))

        # Skill name (small, top right)
        name_surf = font_small.render(skill, True, WHITE)
        screen.blit(name_surf, (x + w - name_surf.get_width() - 3, y + 4))

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    running = False
                if event.key == pygame.K_r:
                    last_fetch = 0  # force refresh


        # Fetch if due
        now = time.time()
        if now - last_fetch >= REFRESH_SECS:
            new_stats, error = fetch_stats()
            if new_stats:
                stats = new_stats
                last_fetch_time = time.strftime("%H:%M:%S")
                today = time.strftime("%Y-%m-%d")
                if baseline_date is None:
                    # No baseline file exists at all — create one now
                    baseline_date, baseline_xp = today, {s: i["xp"] for s, i in new_stats.items()}
                    save_baseline(today, new_stats)
                elif baseline_date != today:
                    # Midnight rollover — snapshot current XP as the new day's baseline
                    baseline_date, baseline_xp = today, {s: i["xp"] for s, i in new_stats.items()}
                    save_baseline(today, new_stats)
            last_fetch = now

        # Draw
        screen.fill(BG_COLOUR)
        draw_header(stats, last_fetch_time, error, baseline_xp)

        for (skill, col, row) in LAYOUT:
            draw_cell(skill, col, row, stats, baseline_xp)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
