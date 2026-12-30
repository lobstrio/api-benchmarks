# Google's own CSV files (the ground truth)

Downloaded with the CSV button of each chart on Google Trends' classic Explore page, signed out, in a browser:

- `multiTimeline.csv`: "Interest over time" on
  https://trends.google.com/trends/explore?q=coffee,tea&geo=US&date=today%2012-m (job 1);
- `geoMap.csv`: "Interest by subregion" on https://trends.google.com/trends/explore?q=coffee&geo=US&date=today%2012-m
  (job 2);
- `relatedQueries.csv`: "Related queries" on the same page (job 3).

`python3 bench/report.py` compares each API's answer with them, date by date, region by region, row by row.
