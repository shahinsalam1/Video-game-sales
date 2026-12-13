# Video Game Sales dashboard (186.868 Visual Data Science)

An interactive one-screen dashboard (Python, Plotly Dash) built on `VIdeo_Games_Dataset.xlsx`.

## Files
| File | What it is |
|---|---|
| `app.py` | The dashboard (layout, 5 charts, filters and linked interactions) |
| `assets/style.css` | Layout and styling (one-screen grid) |
| `prepare_data.py` | Cleans the Excel file into `data/games.csv` and `data/consoles.csv` |
| `data/` | The cleaned data the dashboard reads (already generated) |
| `build_exe.bat` | Builds `dist\VideoGameDashboard.exe` on a Windows PC |
| `.github/workflows/build-exe.yml` | Builds the EXE on GitHub's Windows machines (for Mac users) |

## Run it from source (Mac or Windows)
```
pip install -r requirements.txt
python app.py
```
The dashboard opens in your browser at http://127.0.0.1:8050.

## Build the EXE
PyInstaller can only build an `.exe` on Windows. Two options:

**A. On any Windows PC:** double-click `build_exe.bat` (needs Python 3.10+ installed).
The result is `dist\VideoGameDashboard.exe` (about 70 MB, single file).

**B. From a Mac with GitHub:** push this folder to a GitHub repository, open the
**Actions** tab, choose **Build Windows EXE** and click **Run workflow**. After about
3 minutes, download the `VideoGameDashboard-exe` artifact. The workflow also
starts the EXE and checks that the dashboard loads before uploading it.

Double-clicking the EXE opens a small console window (keep it open; close it to quit)
and the dashboard in the default browser. The first start takes 10-20 seconds while
the single-file EXE unpacks.

## The dashboard

| # | Chart | Why this chart / encoding | Interaction |
|---|---|---|---|
| A | Stacked area: units sold per release year by platform maker | Change over time + part-to-whole; maker colours kept consistent (Sony blue, Microsoft green, Nintendo red) | **Drag across years to set the year filter** for every chart; double-click resets |
| B | Heatmap: genre × region, % of each region's units | Compares a share across two categorical dimensions; one-hue sequential scale (light = small) | **Click a row to filter by that genre** (click again to remove); selected region is outlined |
| C | Scatter (log y): review score vs units sold, with median line per score band | Relationship between two numeric variables; log scale because sales are extremely skewed | Toggle critic / user score; zoom and pan; hover for game details |
| D | Diverging bars: average (user score×10 − critic score) per year | Signed difference from zero; blue/red diverging pair | Follows all filters |
| E | Grouped horizontal bars: PS4 vs Xbox One units by region | Direct comparison of two consoles across regions, same colours as chart A | Follows year and genre filters |

Global filters (top row): release years, sales region (changes the measure in A, C, E-tiles),
platform maker, genre, reset. KPI tiles show totals, number of games, how concentrated sales are,
and the best seller for the current selection.

The categorical palette was checked with a colour-vision-deficiency validator
(all adjacent pairs pass for protanopia/deuteranopia/tritanopia).

## Findings (for the report / presentation)
1. **The market peaked in 2008 and then halved.** Games released in 2008 sold 672M units;
   by 2015 it was 268M. Nintendo (Wii/DS) drove the peak; its share collapsed afterwards.
   (2016 is incomplete: the data snapshot is December 2016.)
2. **Regional taste differs strongly.** Role-playing games are 27% of Japanese sales but only
   ~8% in North America and Europe; shooters are 13% in the West but only 3% in Japan.
3. **Good reviews sell, critics predict sales better than players.** The median game with a
   critic score above 90 sold 1.72M units vs 0.12M for scores of 50 or below (about 14×). Rank correlation
   with sales: critic score ρ ≈ 0.39, user score ρ ≈ 0.15.
4. **Players became harsher than critics.** Until ~2009 users scored games higher than critics
   (up to +7 points in 2003); from 2011 on they score 3-5 points lower every year.
5. **Sales are hit-driven.** The top 10% of games earn 59% of all units (top 1% earn 21%).
6. **PS4 won Europe and Japan.** PS4 sold 74% of PS4+Xbox One units in Europe and 98% in Japan,
   while North America was close (54%).

## Data cleaning
- Main table: sheet `Video_Games_Sales_as_at_22_Dec_` (the only sheet with review scores).
  `vgsales` is an older near-duplicate and is not used.
- Dropped rows with no name/genre (2) or release year (269), and the 4 rows dated after 2016.
- User scores are 0-10 and critic scores 0-100, so user scores are ×10 for the gap chart.
- `PS4_GamesSales` and `XboxOne_GameSales` are combined for chart E (sales up to ~2018).
