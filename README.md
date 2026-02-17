# Wine Price Prediction

Scrape wines from Vivino -> clean data -> build interpretable price prediction model -> identify undervalued wines.

## Project Structure

```
wine_project/
├── scraper.py          # Vivino data scraper
├── analysis.py         # Data cleaning & modeling (coming soon)
├── data/               # Raw and cleaned datasets
└── models/             # Saved trained models
```

## Setup

```bash
pip install requests
```

## Usage

### Quick Test
```python
from scraper import quick_test
wines = quick_test()  # Scrapes ~100 wines to verify it works
```

### Full Dataset
```python
from scraper import build_dataset
build_dataset("data/vivino_wines.json", "data/vivino_wines.csv", target_count=50000)
```

### Custom Scraping
```python
from scraper import VivinoScraper

scraper = VivinoScraper(
    country_code="US",
    state="CA",
    delay=0.5  # Seconds between requests (lower = faster, but risk rate limiting)
)

# Scrape a specific category
wines = scraper.scrape_category(
    wine_type="red",      # red, white, sparkling, rose, dessert, fortified
    min_price=20,
    max_price=50,
    max_pages=10
)
```

## Data Fields

| Field | Description |
|-------|-------------|
| wine_id | Vivino wine ID |
| vintage_id | Specific vintage ID |
| name | Wine name |
| winery | Producer name |
| year | Vintage year |
| country | Country of origin |
| region | Wine region |
| wine_type | red, white, sparkling, etc. |
| grape_variety | Primary grape (if available) |
| average_rating | Vivino rating (1-5) |
| ratings_count | Number of ratings |
| price | Price in USD |
| currency | Currency code |
| bottle_size_ml | Bottle size (usually 750) |

## Rate Limiting

Start with `delay=0.3`. If you get HTTP 429/403 errors, increase the delay. If no issues, you can try `delay=0.2` for faster scraping.

| Delay | ~Time for 50k wines |
|-------|---------------------|
| 1.0s  | 14 hours |
| 0.5s  | 7 hours |
| 0.2s  | 3 hours |

