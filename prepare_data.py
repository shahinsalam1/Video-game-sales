"""
Turns the raw Excel workbook into two clean CSV files that the dashboard reads.
Run once:  python prepare_data.py path/to/VIdeo_Games_Dataset.xlsx

Cleaning decisions (mention these in the report):
- Main table = sheet "Video_Games_Sales_as_at_22_Dec_" (the only sheet with critic/user scores).
  Sheet "vgsales" is an older near-duplicate of it and is not used.
- Rows without a name/genre (2) or release year (269) are dropped.
- Years after 2016 are dropped (only 4 rows; the data snapshot is Dec 2016).
- Platforms are grouped by manufacturer (Nintendo / Sony / Microsoft / PC / Other).
- Sheets "PS4_GamesSales" + "XboxOne_GameSales" are stacked into one table for the
  PS4-vs-Xbox One comparison (they include sales up to ~2018).
"""
import sys
from pathlib import Path

import pandas as pd

MAKER = {
    "Nintendo": ["Wii", "NES", "GB", "DS", "SNES", "GBA", "3DS", "N64", "GC", "WiiU"],
    "Sony": ["PS", "PS2", "PS3", "PS4", "PSP", "PSV"],
    "Microsoft": ["XB", "X360", "XOne"],
    "PC": ["PC"],
}
PLATFORM_TO_MAKER = {p: m for m, ps in MAKER.items() for p in ps}


def main(xlsx: str, out_dir: str = "data") -> None:
    out = Path(out_dir)
    out.mkdir(exist_ok=True)

    df = pd.read_excel(xlsx, sheet_name="Video_Games_Sales_as_at_22_Dec_")
    df = df.dropna(subset=["Name", "Genre", "Year_of_Release"])
    df = df[df["Year_of_Release"] <= 2016].copy()
    df["Year"] = df["Year_of_Release"].astype(int)
    df["Maker"] = df["Platform"].map(PLATFORM_TO_MAKER).fillna("Other")
    df = df.rename(columns={"NA_Sales": "NA", "EU_Sales": "EU", "JP_Sales": "JP",
                            "Other_Sales": "Other", "Global_Sales": "Global"})
    cols = ["Name", "Platform", "Maker", "Year", "Genre", "Publisher", "NA", "EU", "JP",
            "Other", "Global", "Critic_Score", "Critic_Count", "User_Score", "User_Count", "Rating"]
    df[cols].to_csv(out / "games.csv", index=False)

    frames = []
    for sheet, console in [("PS4_GamesSales", "PS4"), ("XboxOne_GameSales", "Xbox One")]:
        c = pd.read_excel(xlsx, sheet_name=sheet)
        c = c.rename(columns={"North America": "NA", "Europe": "EU", "Japan": "JP",
                              "Rest of World": "Other"})
        c["Console"] = console
        frames.append(c[["Game", "Console", "Year", "Genre", "Publisher", "NA", "EU", "JP", "Other", "Global"]])
    pd.concat(frames).to_csv(out / "consoles.csv", index=False)
    print(f"games.csv: {len(df)} rows, consoles.csv: {sum(len(f) for f in frames)} rows")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "VIdeo_Games_Dataset.xlsx")
