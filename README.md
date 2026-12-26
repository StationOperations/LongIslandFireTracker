# Long Island Fire Tracker

**Current version: v3.1.1**

A static GitHub Pages dashboard for tracking Nassau and Suffolk County working fire counts by year, month, battalion or division, and department.

## iOS Web App (Add to Home Screen)

The dashboard can be installed on an iPhone or iPad as a full-screen web app:

1. Open the live site in **Safari**: https://firetracker.stationops.io/
2. Tap the **Share** button (box with an arrow pointing up) in the Safari toolbar.
3. Scroll down and tap **Add to Home Screen**.
4. Edit the name if desired (e.g. "LI Fire Tracker"), then tap **Add**.
5. The app icon (an orange flame) will appear on your Home Screen and launch in full-screen mode without the Safari browser chrome.

> **Note:** Add to Home Screen only works in Safari on iOS. It will not appear as an option in Chrome or other iOS browsers.

## Links

- **Live site:** https://firetracker.stationops.io/
## Files

- `index.html` — the dashboard application
- `fires.json` — the data file loaded by the dashboard
- `fire-details.json` — date and street for each fire behind the counts, loaded for the fire lists
- `map.json` — department shapes for the Fire map tab, loaded when the tab is opened
- `tools/build-map.py` — rebuilds `map.json` from Census boundary files
- `pins.js`, `leaflet.css` — the pin maps, loaded only when one opens
- `fire-locations.json` — where each street's pin goes, by county, department and street
- `map-geo.json`, `roads/` — outlines and roads drawn behind the pins
- `tools/build-locations.py` — rebuilds the pin map files from Census road files. `tools/location-fixes.json` holds hand fixes and `tools/location-report.csv` lists how every street was matched
- `logos/` — department patches
- `firetracker-mark.svg` — the FireTracker logo (the StationOps flame inside a dial), used in the menu, phone header and loading screen
- `favicon.svg`, `favicon-32.png` — the small version of the logo for the browser tab, with heavier marks and no ring
- `stationops-tagline-on-dark.svg`, `stationops-tagline-on-light.svg` — StationOps logo with its tagline, for the night and day themes
- `manifest.webmanifest`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` — home screen icon and name

## Layout and themes

A sidebar lists the sections on wider screens. On phones a tab bar at the bottom holds Overview, Live (In Progress), Trends and Grid, with the rest under More. The sun/moon button switches between night and day themes and remembers the choice in the browser (`lift-theme` in localStorage). The first visit follows the device's light or dark setting. On phones, where the sidebar is hidden, the top bar shows the logo, with "LI Fire Tracker" above the county name. The county switch in the top bar is a small map of Long Island. Tap Nassau or Suffolk on the map to switch, and the selected county is filled in red. Switching counties keeps you on the tab you're viewing. On wider screens the bottom of the sidebar shows "Powered by" and the StationOps logo, then the version and the Data updated date. On phones the StationOps logo is at the top of the footer. The logo links to https://stationops.io/ in a new tab. Nassau's tap area reaches a little past the map's left edge and the county line so it's large enough to hit on a phone.

Colors and fonts are named once, at the top of the styles in `index.html`, with the same names as the StationOps app (`--card`, `--ink`, `--accent`, `--due` and so on). The charts read them too, so change a color there, not where it is used. Words, dates and big numbers use Barlow, all-caps labels use Barlow Condensed, and counts in tables use JetBrains Mono.

## Tabs

| Tab | Description |
|-----|-------------|
| **Overview** | The year so far with a progress bar toward the projected year end and the change against last year at the same point, four stat cards (month so far, last year's total, annual average, peak year), the year by month with projected months and the historical average, the most active departments, annual totals, and the latest fires. A year picker shows any past year |
| **Trends** | Year-over-year line and bar charts, battalion average bar chart, and a detailed annual trends table; the annual totals line chart includes the current in-progress year as a dashed, yellow-highlighted point labeled "(YTD)" to distinguish it from completed years |
| **Battalions** (Nassau) or **Divisions** (Suffolk) | Fire totals broken down by battalion or division, filterable by year, with monthly breakdown charts and a summary table |
| **Monthly Grid** | Full county monthly fire grid by year with an Avg row; secondary grid filterable by battalion or division — both grids highlight the current month and include the year in progress as a highlighted row, with an unfinished month in yellow |
| **Fire map** | A map of the county with each department's area shaded by its fire count, darker for more fires. A year picker shows one year or all years together, and the legend splits departments into five shades. Tap or click an area to see the department and its count, then **See fires** to open its fire list for that year or **Department page** to open its page. The **Find** list picks a department by name and highlights its area. Areas come from Census village and hamlet boundaries, so they are close to the fire districts but not exact. Departments with no matching Census area are named under the map. On phones it is under More |
| **Every fire** | The second view on the Fire map tab. One pin per block or street in each department of the selected county, for one year or all years. Pins group together when zoomed out. Tap a pin for its street, department and dates. Pins mark the block or street, not the exact address, and the note under the map counts the fires that could not be placed |
| **What's new** | The main features from each update, newest first. The text is the `NEWS` list in `index.html`. Add an entry for each new MAJOR or MINOR version |
| **Department page** | Opens from any department name. Shows totals, county rank, fires by year and month, a map of that department's fires and the full list. Click a year's bar or use the year picker to filter all of it. Tap a fire in the list to find its pin. On phones the map opens full screen when tapped |
| **Departments** | Sortable, searchable department table with per-year totals, averages, trends, peak years, and zero-fire year counts. The year in progress has its own yellow column and counts toward Total. Avg, Trend, Highest Yr and Zero Yrs use completed years only. Tapping a department's Total lists all of its fires, grouped by year. The Highest Yr column shows the year with the most fires, and the most recent of them when years tie. The Overview's Peak year and the Records tab follow the same rule |
| **In Progress** | Live-year tracking with pace indicator (on track / ahead / behind last year, compared at the same point in the year), current month projection (fires so far plus the historical average for the days left), projected full-year totals based on historical averages, and range comparison against historical min/avg/max. A month still in progress (data updated before the month's last day) is shown in yellow on the charts and table. The projected year-end bar shows the fires so far as a solid fill inside the projection. The Department Breakdown table can be sorted by year total, latest month, above historical average, historical average, name, or battalion or division |
| **Department logos** | Department patches appear beside the names in the Overview's Most active list, in the Overview's Recent fires list, in the Departments table, in the In Progress Department Breakdown table, on the Department Records tiles, in the Fire map's department box and at the top of a single department's fire list. Fire lists that open for a whole month or battalion show no logos. Logos are kept in `logos/` and keyed by department code in the `LOGO` map in index.html. A department without a logo shows its name alone |
| **Fire lists** | Click any underlined fire count to see the date and street of each fire behind it. This works on the Monthly Grid, Battalions or Divisions, Departments, In Progress and Compare tables, and on the In Progress month charts. A month covering several departments is listed in date order with the department on each row. A full year covering several departments is grouped by department, and a department's full year is grouped by month. Long lists scroll inside the popup, and on phones the list opens as a panel from the bottom of the screen. A \* marks counts where some fires have no details. County-wide year totals don't open a list |
| **Records** | All-time records for the county, individual departments, and each calendar month. Most Consistent is the department with the fewest zero-fire years, and among those the one with the highest count in its slowest year ("At least 8 fires every year since 2016"). All-Time Total and Most Fires All-Time include the year in progress. The other tiles use completed years only |
| **Compare** | Side-by-side year-to-year comparison with monthly and battalion or division breakdowns |

## Data accuracy

Unofficial counts compiled from publicly available reports. Data may be incomplete or revised, and a fire can be counted for more than one department. Address numbers are left out, and map pins mark the block or street, not the exact address. Not affiliated with any fire department or county agency. Department patches belong to their departments and are shown for identification only. The same note opens from the "Data note" link in the site footer.

Address numbers are left out on purpose, for every fire. A number stays only when it is part of the road's name, such as "50 Acre Road South". Map pins are approximate: each one marks the block or the middle of the street, not the exact address.

## Data format

`fires.json` structure:

```json
{
  "metadata": {
    "last_updated": "2025-12-31",
    "years_complete": [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
    "years_in_progress": [2026]
  },
  "counties": {
    "nassau": {
      "name": "Nassau County",
      "departments": [],
      "years": {}
    },
    "suffolk": {
      "name": "Suffolk County",
      "departments": [],
      "years": {}
    }
  }
}
```

Each department entry under `years` uses a 12-number monthly array (January through December):

```json
"720 Hempstead": [1, 2, 0, 1, 0, 3, 1, 1, 2, 4, 0, 2]
```

### fire-details.json

Lists each fire behind the counts in `fires.json`, by county, year and department. Each entry is `["MM-DD", "street"]`. Only street names are kept, never house numbers.

```json
"720 Hempstead": [["11-11", "Duryea Place"], ["11-26", "Kensington Court"]]
```

- Day `00` means the day isn't known.
- An empty street means the address isn't known.
- A department and month never has more entries than its count in `fires.json`. It can have fewer when some fires have no details, so the dashboard should mark those months as incomplete.

### map.json

Department shapes for the Fire map tab, one object per county: `w` and `h` (the SVG size), `land` (the county outline as an SVG path), `deps` (department name → SVG path) and `none` (departments with no shape). Department names must match `fires.json`.

The shapes are built by `tools/build-map.py` from the U.S. Census Bureau's 2023 cartographic boundary files for places and county subdivisions (public domain). Each department gets the Census villages and hamlets named for it, plus a hand-picked list for departments with other names (Lawrence-Cedarhurst, the Great Neck departments, Roslyn and so on). Places left over go to the nearest department in the same county. Rerun the script if a department is added or renamed.

### fire-locations.json

`[latitude, longitude]` for each street, by county, department and the street name exactly as it is written in `fire-details.json`. After adding fires or changing a street name, rerun `tools/build-locations.py` so new streets get a pin. A street left out has no pin.

`tools/street-corrections.json` lists misspelled street names and wrong endings, with the right name for each, by county and department. Street names follow the official road name in the Census road files. Apply this list after every data update so old misspellings don't come back.

`blocks` holds a better spot for fires whose block is known, by county, department and `YYYY-MM-DD|street`. `tools/build-blocks.py` writes it from a private list of house numbers kept outside this repo. **Never commit house numbers.** Only the middle of the block is saved. Short blocks are joined to their neighbors first, and a street that is short from end to end keeps its street pin.

### Page addresses

`#nassau-trends` opens a tab, `#nassau-fires` opens Every fire and `#nassau-720` opens a department by its code.

## Updating data

1. Open `fires.json` in GitHub.
2. Search for the department name, e.g. `720 Hempstead`.
3. Update the 12 monthly values.
4. Update `metadata.last_updated` to the actual date of the last data entry.
5. Commit the change.

Data-only updates to `fires.json` can be committed directly to `main`. When counts change, update `fire-details.json` to match.

On load, the dashboard validates `fires.json` (department names matching between `departments` and `years`, and each monthly array having exactly 12 numeric values) and shows a dismissible warning banner — plus a `console.warn` — if anything doesn't match, since a mismatched name or bad value otherwise fails silently by reading as 0.

If `fires.json` can't be loaded (error, or no answer within 15 seconds), the page says so with a **Try again** button. Names from `fires.json` are shown as text: the characters `<`, `>`, `"` and `'` are swapped for look-alike quote and angle characters on load so they can never be read as HTML.

## Deployment

Place `index.html` and `fires.json` in the same GitHub Pages directory. If using a `/docs` folder or a separate branch for Pages, both files must be present in that published location.

## Versioning

This project follows [Semantic Versioning](https://semver.org/): `vMAJOR.MINOR.PATCH`

| Part | When to bump | Example |
|------|-------------|---------|
| **MAJOR** | Breaking change to `fires.json` format, or complete UI overhaul | `v2.0.0` → `v3.0.0` |
| **MINOR** | New tab, new chart, or new feature | `v2.0.7` → `v2.1.0` |
| **PATCH** | Bug fix, label tweak, or cosmetic change | `v2.0.7` → `v2.0.8` |

Update the version number in two places when releasing:
- The version line at the top of this README
- The comment at the top of `index.html`: `<!-- Long Island Fire Tracker vX.X.X | YYYY-MM-DD -->`

## Branch strategy

- **`main`** — live production branch, served by GitHub Pages at https://firetracker.stationops.io/. The `CNAME` file sets that address, so keep it in the repo.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for full version history.

## License

Copyright © 2026 RJLcode (https://github.com/RJLcode). All rights reserved.

This project is **proprietary and not open source**. No part of the source code, data, design, or documentation may be copied, modified, distributed, or used without explicit written permission. See [LICENSE](LICENSE) for the full terms.

## Department logos

Every Nassau department has a logo except Floral Park Centre, South Floral Park, Meadowmere Park and Plandome, where no usable patch was found. Suffolk has logos for 102 of its 105 departments. East Hampton, Shelter Island and Shelter Island Heights have none yet, since no clean department patch was found.

Logos come from each department's own website or, where the site had none, its Facebook profile picture. Each is cut from its background and saved as a PNG that fits in 128 px, in `logos/`. To add one, save the file there and add its department code to the `LOGO` map in index.html. Logo addresses end with the site version (for example `logos/freeport.png?v3.0.2`), so a replaced logo shows up for every visitor once the version is bumped. After each monthly update, check the Most active list and the Department Records tiles for Suffolk departments that still need a logo.
