# Data Directory

This folder stores scraped wine data. Files are gitignored due to size.

Run the scraper to populate:
```python
from scraper import build_dataset
build_dataset("data/vivino_wines.json", "data/vivino_wines.csv")
```
