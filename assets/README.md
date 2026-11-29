# Photos for the home page

Put these files in this folder with exactly these names (JPG, about 1600 px wide, under 400 KB each):

| File | What to show |
|---|---|
| hero.jpg | Wide field or valley at sunrise (full-width top photo) |
| wheat.jpg | Wheat field |
| cotton.jpg | Cotton plantation |
| farmer.jpg | Farmer working in the field |
| irrigation.jpg | Irrigation channel or system |
| valley.jpg | Mountains and an agricultural valley |
| satellite.jpg | Satellite view of farmland |
| final.jpg | Wide landscape for the closing call to action |

Use only photos you have the right to use. Free sources such as Unsplash or Pexels are fine.
Write the photo credits (author and site) in the team's notes; the app does not show them yet.

Until a file is here, its block shows a flat forest colour with faint contour lines.

## Region map

`uz_regions.geojson` holds the outlines of the 13 regions for the map on the Explore page. Source: Natural Earth
1:10m admin-1 (public domain). Tashkent city is merged into Tashkent region and the outlines are simplified.
Rebuild it with `python make_region_map.py`.
