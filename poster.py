"""Render the 28 November 2026 news poster using only Pillow and local fonts."""

from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# Region, field, reliability, headline, summary, source, significance, icon.
CARDS = [
    ("Middle East", "politics/conflict", "REPORTED",
     "MSF 'outraged' as two workers killed in Israeli strike on Gaza",
     "An Israeli strike hit an MSF clinic in Gaza City, killing two staff.",
     "CNN", "MSF condemned the attack on a medical facility.", "clinic"),
    ("Europe", "politics/conflict", "REPORTED",
     "Russia says it downed 1,246 Ukrainian drones overnight, as attacks kill 10",
     "Russia reported downing 1,246 drones. Attacks in Ukraine killed nine to ten people.",
     "Reuters", "Both sides struck energy infrastructure.", "drone"),
    ("North America", "economy", "REPORTED",
     "Black Friday sees $13.1 billion in online sales, driven by AI traffic",
     "Adobe Analytics put US Black Friday online sales at a record $13.1bn.",
     "New York Post / Reuters · Adobe Analytics", "AI-referred shopping traffic surged.", "cart"),
    ("Asia", "politics", "REPORTED",
     "Delimitation Bill: INDIA bloc meets ahead of special Parliament session; Cabinet clears 50% increase",
     "INDIA bloc leaders met to plan a joint strategy against the delimitation bills.",
     "The Hindu", "The bloc planned a nationwide campaign.", "assembly"),
    ("Oceania", "politics", "REPORTED",
     "Liberals take power in Australian state of Victoria in 'brutal' result for Labor",
     "Conservatives ousted Labor in Victoria's state election.",
     "Politico", "Liberal Jess Wilson will become premier.", "ballot"),
    ("Europe", "tech", "REPORTED",
     "U.K.'s biggest-spending government department confirms it was hit by a cyberattack",
     "The Department for Work and Pensions confirmed a cyberattack.",
     "Los Angeles Times (AP)", "Online benefits and pensions services went down.", "screen"),
    ("Europe", "sport", "REPORTED",
     "Brentford 4-0 Manchester United: Wilson double deepens United's crisis",
     "Callum Wilson scored twice at Old Trafford.",
     "The Athletic", "United sit 19th, in the relegation zone.", "pitch"),
    ("North America", "politics", "REPORTED",
     "Trump reversed GOP trade orthodoxy. Some in the party see a chance to flip it back",
     "Republicans are split on challenging Trump's tariffs.",
     "Politico", "Trump is sticking with tariffs.", "trade"),
    ("Europe", "economy/climate", "REPORTED",
     "EU set to delay plug-in hybrid emissions rating update until 2030",
     "Reuters reported a planned delay to plug-in hybrid ratings.",
     "Reuters", "The delay affects carmakers' compliance plans.", "plug"),
    ("Asia", "society", "OFFICIAL",
     "Japan's 1st-half births rise for 1st time in 11 years",
     "First-half births rose by 1,379 to 320,458.",
     "Nippon.com · Health ministry data", "It was the first rise in 11 years.", "births"),
    ("North America", "sport", "REPORTED",
     "Ohio State finds hope by humiliating Michigan in rivalry shutout",
     "Jeremiah Smith caught three touchdowns in the shutout.",
     "The Athletic", "The game closed the regular season.", "football"),
]

# Region, field, reliability, headline. The display sorts by geography.
GRID = [
    ("Middle East", "politics/conflict", "REPORTED", "Palestinian killed, 5 others wounded in Israel's ongoing ceasefire violations in Gaza"),
    ("Asia", "tech/politics", "REPORTED", "Indian police disperse protest outside Meta offices with water cannon"),
    ("Asia", "politics", "REPORTED", "'Last local militant': India declares victory but Kashmir's rebels adapt"),
    ("Europe", "politics", "REPORTED", "'Georgia is Europe': thousands march in Tbilisi on anniversary of EU talks suspension"),
    ("North America", "politics", "REPORTED", "UN rapporteur Albanese arrives in Mexico after Costa Rica barred her entry"),
    ("Caribbean", "politics", "REPORTED", "Thousands of Puerto Ricans join 'Day of National Outrage' protest"),
    ("Africa", "politics", "REPORTED", "African Union backs phased Somalia pullout"),
    ("Africa", "politics", "CLAIM", "Herman Mashaba elected Johannesburg mayor, 170 votes to 97"),
    ("Africa", "politics", "REPORTED", "Ramaphosa urges ANC members to raise concerns within party structures"),
    ("North America", "politics", "REPORTED", "US civil rights group challenges ICE subpoenas as attack on speech"),
    ("North America", "politics", "REPORTED", "Trump highlights flooding to make case for golf course renovation"),
    ("North America", "society", "REPORTED", "Trump's SNAP cuts are costing millions of children food stamps"),
    ("Europe", "defence", "REPORTED", "US military repelled drones at UK airbase this month, FT reports"),
    ("Asia", "tech", "REPORTED", "Japan outlines AI law bill with penalties"),
    ("Asia", "defence", "REPORTED", "Japanese Self-Defense Forces identify Chinese Y-9LG electronic warfare aircraft near Nagasaki"),
    ("Asia", "tech", "CLAIM", "Korea Post cyberattack exposes personal data of at least 113,855 customers"),
    ("Europe", "weather", "REPORTED", "Black ice warning in Germany as freezing rain hits on first Sunday of Advent"),
    ("Europe", "sport", "REPORTED", "Chelsea suffer third straight Premier League defeat in 3-2 loss at Nottingham Forest"),
    ("North America", "sport", "OFFICIAL", "Navy holds off Charlotte 28-26 for third-straight victory"),
    ("North America", "sport", "REPORTED", "Ball State football falls to Central Michigan, 17-10"),
    ("North America", "sport", "OFFICIAL", "Bulldogs fall to Georgia Southern in regular-season finale, 41-3"),
    ("Asia", "sport", "REPORTED", "Pakistan vs Sri Lanka: ACC Men's Asia Cup Rising Stars 2026"),
    ("Global", "tech/science", "REPORTED", "AI labs sitting on 'bombshell' revelations that could cause global chaos, experts believe"),
    ("Europe", "politics/conflict", "OFFICIAL", "Ukraine's defence ministry publishes updated Russian combat-loss tallies"),
    ("Middle East", "sport", "REPORTED", "Formula 1's Qatar Grand Prix weekend reaches qualifying day at Lusail"),
]

NUMBERS = [
    ("1,246", "Ukrainian drones Russia\nsays it downed"),
    ("$13.1bn", "US Black Friday online\nsales · Adobe figures\nreported Saturday"),
    ("320,458", "First-half births\nin Japan"),
    ("113,855", "Korea Post customers\nexposed at least · CLAIM"),
    ("4-0", "Brentford over\nManchester United"),
    ("170-97", "Johannesburg mayoral\nvote · CLAIM"),
]

DATE_CHECK = [
    ("25 NOV", "Trump unveils new tariffs on 14 trading partners"),
    ("23 NOV", "CrowdStrike unveils ~$43.9bn Zscaler acquisition"),
    ("27 NOV", "Germany's parliament approves €556bn budget"),
    ("27 NOV", "Antonelli tops first practice at the Qatar GP"),
    ("17–23 NOV", "Cobre Panama mine talks and protests"),
    ("26 NOV", "South Korea raises interest rates"),
    ("23–25 NOV", "Thanksgiving storm coverage"),
    ("27 NOV", "ISW Russian Offensive Campaign Assessment"),
]

PAPER, WHITE, INK = "#f4efe4", "#fffcf5", "#172421"
RED, MUTED, RULE = "#a42420", "#404b45", "#c6c3b6"
BURGUNDY = "#7a1020"
REGIONS = {
    "North America": "#254639", "Europe": "#254c66", "Asia": "#633c61",
    "Middle East": "#8b3828", "Africa": "#70521f", "Oceania": "#345754",
    "Caribbean": "#79404d", "Global": "#44433e",
}
BADGES = {"OFFICIAL": "#235943", "REPORTED": "#294d65", "CLAIM": "#9a471c"}

# Line art in a shared 24-by-24 coordinate space.
ICONS = {
    "clinic": [[(3, 5), (21, 5), (21, 21), (3, 21), (3, 5)],
               [(8, 13), (16, 13)], [(12, 9), (12, 17)]],
    "drone": [[(7, 8), (17, 17)], [(17, 8), (7, 17)],
              [(2, 7), (8, 7)], [(16, 7), (22, 7)], [(2, 18), (8, 18)], [(16, 18), (22, 18)]],
    "cart": [[(2, 4), (5, 4), (8, 16), (19, 16), (22, 8), (6, 8)],
             [(9, 20), (11, 20)], [(16, 20), (18, 20)]],
    "assembly": [[(2, 8), (12, 3), (22, 8), (2, 8)], [(2, 21), (22, 21)],
                 [(6, 11), (6, 18)], [(12, 11), (12, 18)], [(18, 11), (18, 18)]],
    "ballot": [[(3, 12), (21, 12), (21, 21), (3, 21), (3, 12)],
               [(9, 12), (7, 5), (16, 2), (19, 11)]],
    "screen": [[(2, 4), (22, 4), (22, 17), (2, 17), (2, 4)],
               [(8, 21), (16, 21)], [(12, 17), (12, 21)], [(10, 8), (14, 13)], [(14, 8), (10, 13)]],
    "pitch": [[(2, 5), (22, 5), (22, 19), (2, 19), (2, 5)], [(12, 5), (12, 19)],
              [(2, 9), (6, 9), (6, 15), (2, 15)], [(22, 9), (18, 9), (18, 15), (22, 15)]],
    "trade": [[(3, 8), (21, 8), (17, 4)], [(21, 16), (3, 16), (7, 20)]],
    "plug": [[(8, 2), (8, 9)], [(16, 2), (16, 9)], [(5, 9), (19, 9)],
             [(6, 9), (6, 13), (10, 17), (14, 17), (18, 13), (18, 9)], [(12, 17), (12, 22)]],
    "births": [[(4, 9), (20, 9), (17, 16), (7, 16), (4, 9)], [(4, 9), (4, 3), (11, 9)],
               [(8, 19), (8, 21)], [(16, 19), (16, 21)]],
    "football": [[(2, 19), (6, 8), (12, 4), (22, 3), (18, 14), (12, 19), (2, 19)],
                 [(8, 15), (16, 7)], [(9, 10), (13, 14)], [(12, 7), (16, 11)]],
}


@lru_cache(maxsize=None)
def font(size, bold=True):
    weight = "-Bold" if bold else ""
    for name in (f"DejaVuSansCondensed{weight}.ttf", f"DejaVuSans{weight}.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def render():
    image = Image.new("RGB", (1024, 1024), PAPER)
    draw = ImageDraw.Draw(image)

    def line(x, y, value, size, color=INK, bold=True, width=None):
        face = font(size, bold)
        left, top, right, bottom = face.getbbox(value)
        natural = right - left
        if width is not None and natural > width:
            mask = Image.new("L", (natural, bottom - top))
            ImageDraw.Draw(mask).text((-left, -top), value, font=face, fill=255)
            mask = mask.resize((width, mask.height), Image.Resampling.LANCZOS)
            image.paste(color, (x, y), mask)
        else:
            draw.text((x - left, y - top), value, font=face, fill=color)

    def wrap(value, size, width, bold):
        rows = []
        current = ""
        for word in value.split(" "):
            trial = f"{current} {word}" if current else word
            if current and font(size, bold).getlength(trial) > width:
                rows.append(current)
                current = word
            else:
                current = trial
        return rows + [current]

    def chip(x, y, tag):
        width = 9 + round(font(9).getlength(tag))
        draw.rectangle((x, y, x + width, y + 13), fill=BADGES[tag])
        line(x + 4, y + 3, tag, 9, WHITE)

    stories = CARDS + GRID
    counts = Counter(story[0] for story in stories)
    fields = {field for story in stories for field in story[1].split("/")}

    draw.rectangle((0, 0, 1023, 9), fill=RED)
    line(28, 23, "ONE DAY IN THE WORLD", 18, RED)
    line(869, 25, "WORLD NEWS  /  UTC", 12, RED)
    line(24, 47, "SATURDAY 28 NOVEMBER 2026", 77, width=974)
    line(28, 117, f"{len(stories)} DATED STORIES   ·   {len(counts)} REGIONS   ·   {len(fields)} FIELDS", 17)

    draw.rectangle((24, 142, 999, 217), fill=INK)
    for index, (value, caption) in enumerate(NUMBERS):
        x = 24 + index * 163
        if index:
            draw.line((x, 151, x, 208), fill="#65746a")
        line(x + 10, 151, value, 35, WHITE)
        caption_rows = caption.splitlines()
        caption_y, caption_size, caption_step = (185, 10, 11) if len(caption_rows) == 3 else (188, 11, 12)
        for row, part in enumerate(caption_rows):
            line(x + 11, caption_y + row * caption_step, part, caption_size, WHITE, width=146)

    for index, (region, color) in enumerate(REGIONS.items()):
        x = 24 + index * 122
        draw.rectangle((x, 224, x + 118, 246), fill=color)
        line(x + 6, 230, f"{region.upper()}  {counts[region]}", 11, WHITE, width=106)

    for index, (region, field, tag, title, summary, source, why, icon) in enumerate(CARDS):
        lead = index < 6
        if lead:
            column, row = index % 3, index // 3
            x, y, width, height = 24 + column * 328, 255 + row * 116, 320, 109
        else:
            x, y, width, height = 24 + (index - 6) * 196, 487, 192, 122

        draw.rectangle((x, y, x + width - 1, y + height), fill=WHITE)
        draw.line((x, y, x + width - 1, y), fill=REGIONS[region], width=3)
        line(x + 7, y + 8, f"{index + 1:02}", 20, RED)
        for points in ICONS[icon]:
            draw.line([(x + 34 + px * .65, y + 7 + py * .65) for px, py in points],
                      fill=RED, width=1)
        line(x + 55, y + 8, region.upper(), 9, RED, width=width - 123)
        line(x + 55, y + 19, field.upper(), 9, RED, width=width - 123)
        chip(x + width - 65, y + 8, tag)

        size = 19 if lead else 15
        if lead and len(wrap(title, size, width - 14, True)) > 2:
            size = 15
        while len(wrap(title, size, width - 14, True)) > (3 if lead else 4):
            size -= 1
        for row, part in enumerate(wrap(title, size, width - 14, True)):
            line(x + 7, y + 31 + row * (size - 1), part, size, width=width - 14)
        line(x + 7, y + height - 33, summary, 11, bold=False, width=width - 14)
        line(x + 7, y + height - 21, source, 9, MUTED, width=width - 14)
        line(x + 7, y + height - 10, "WHY IT MATTERS  ·  " + why, 9, BURGUNDY, width=width - 14)

    line(24, 619, "HOW SURE WE ARE", 12)
    for x, tag, meaning in [(167, "OFFICIAL", "Primary source or official data"),
                            (440, "REPORTED", "Established newsroom reporting"),
                            (729, "CLAIM", "Single-source or unverified")]:
        chip(x, 617, tag)
        line(x + 65, 619, meaning, 11, MUTED)

    draw.rectangle((24, 638, 999, 690), fill="#f7e4da", outline=RED, width=2)
    line(35, 642, "DATE CHECK", 12, RED)
    line(128, 644, "EXCLUDED FROM SATURDAY’S COUNT", 8, RED)
    for index, (date, title) in enumerate(DATE_CHECK):
        x, y = 35 + (index // 4) * 489, 652 + index % 4 * 9
        line(x, y, date, 8, RED)
        line(x + 68, y, title, 8, width=398)

    line(24, 696, "ALSO", 22)
    line(95, 704, f"{len(GRID)} MORE STORIES", 11, RED)
    draw.line((24, 717, 999, 717), fill=INK, width=2)
    ordered = sorted(GRID, key=lambda story: list(REGIONS).index(story[0]))
    for index, (region, _, tag, title) in enumerate(ordered):
        x, y = 24 + (index // 13) * 492, 720 + (index % 13) * 20
        if index % 2 == 0:
            draw.rectangle((x, y, x + 483, y + 19), fill=WHITE)
        draw.rectangle((x + 2, y + 6, x + 5, y + 13), fill=REGIONS[region])
        line(x + 9, y + 3, title, 14, width=425)
        line(x + 438, y + 5, tag, 10, BADGES[tag], width=45)

    draw.line((24, 988, 999, 988), fill=INK, width=2)
    line(24, 998, "Compiled after Saturday ended in UTC · Pictures drawn in code, not photos", 12)
    line(809, 998, "NEWS-IMAGE-20261128", 12, RED)
    return image


if __name__ == "__main__":
    render().save(Path(__file__).with_name("entry_image.jpg"), quality=96, subsampling=0, optimize=True)
