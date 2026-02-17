"""
Vivino Wine Data Scraper - Updated with correct API field mappings
Scrapes wine data from Vivino's internal API for building a price prediction dataset.
"""

import requests
import json
import time
import csv
from typing import Optional
from dataclasses import dataclass, asdict, fields


@dataclass
class WineRecord:
    """Represents a single wine record."""
    wine_id: int
    vintage_id: int
    name: str
    winery: str
    year: Optional[int]
    country: str
    region: str
    wine_type: str
    grape_variety: Optional[str]
    average_rating: float
    ratings_count: int
    price: Optional[float]
    currency: str
    bottle_size_ml: int
    link: str
    thumb: str


class VivinoScraper:
    """Scraper for Vivino wine data."""
    
    BASE_URL = "https://www.vivino.com/api/explore/explore"
    
    # Wine type IDs from Vivino's classification
    WINE_TYPES = {
        "red": 1,
        "white": 2,
        "sparkling": 3,
        "rose": 4,
        "dessert": 7,
        "fortified": 24,
    }
    
    def __init__(self, country_code: str = "US", state: str = "CA", delay: float = 1.0):
        """        
        Args:
            country_code: Country for shipping/pricing (e.g., 'US', 'UK', 'FR')
            state: State code for US (e.g., 'CA', 'NY')
            delay: Seconds to wait between requests
        """
        self.country_code = country_code
        self.state = state
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        })
    
    def search_wines(
        self,
        wine_type_id: int = 1,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        min_rating: Optional[float] = None,
        min_ratings_count: Optional[int] = None,
        page: int = 1,
        per_page: int = 50
    ) -> dict:
        """
        Search for wines using Vivino's API.
        
        Args:
            wine_type_id: 1=Red, 2=White, 3=Sparkling, 4=Rosé, 7=Dessert, 24=Fortified
            min_price: Minimum price filter
            max_price: Maximum price filter
            min_rating: Minimum average rating (e.g., 3.5)
            min_ratings_count: Minimum number of ratings
            page: Page number (1-indexed)
            per_page: Results per page (max 50)
            
        Returns:
            Raw API response as dict
        """
        params = {
            "country_code": self.country_code,
            "currency_code": "USD" if self.country_code == "US" else "EUR",
            "wine_type_ids[]": wine_type_id,
            "page": page,
            "per_page": per_page,
        }
        
        if self.state and self.country_code == "US":
            params["state"] = self.state
            
        if min_price is not None:
            params["price_range_min"] = min_price
        if max_price is not None:
            params["price_range_max"] = max_price
        if min_rating is not None:
            params["min_rating"] = min_rating
        if min_ratings_count is not None:
            params["min_ratings_count"] = min_ratings_count
            
        response = self.session.get(self.BASE_URL, params=params)
        response.raise_for_status()
        
        return response.json()
    
    def parse_wine_matches(self, api_response: dict, wine_type_name: str) -> list[WineRecord]:
        """Parse API response into WineRecord objects."""
        wines = []
        
        matches = api_response.get("explore_vintage", {}).get("matches", [])
        
        for match in matches:
            try:
                vintage = match.get("vintage", {})
                wine = vintage.get("wine", {})
                statistics = vintage.get("statistics", {})            
                price_info = match.get("price", {})
                price = price_info.get("amount") if price_info else None
                currency = price_info.get("currency", {}).get("code", "USD") if price_info else "USD"
                bottle_type = price_info.get("bottle_type", {}) if price_info else {}
                bottle_size = bottle_type.get("volume_ml", 750)                
                region = wine.get("region", {})
                country = region.get("country", {})               
                vintage_name = vintage.get("name", "")
                year = vintage.get("year")          
                grape = None
                if wine.get("style"):
                    grapes = wine["style"].get("grapes", [])
                    if grapes:
                        grape = grapes[0].get("name")
                record = WineRecord(
                    wine_id=wine.get("id", 0),
                    vintage_id=vintage.get("id", 0),
                    name=wine.get("name", vintage_name),
                    winery=wine.get("winery", {}).get("name", "Unknown"),
                    year=year,
                    country=country.get("name", "Unknown"),
                    region=region.get("name", "Unknown"),
                    wine_type=wine_type_name,
                    grape_variety=grape,
                    average_rating=statistics.get("ratings_average", 0),
                    ratings_count=statistics.get("ratings_count", 0),
                    price=price,
                    currency=currency,
                    bottle_size_ml=bottle_size,
                    link=f"https://www.vivino.com/w/{wine.get('id', '')}",
                    thumb=vintage.get("image", {}).get("location", ""),
                )
                wines.append(record)
                
            except Exception as e:
                print(f"    Warning: Failed to parse wine: {e}")
                continue
                
        return wines
    
    def scrape_category(
        self,
        wine_type: str,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        min_rating: float = 2.5,
        max_pages: int = 20
    ) -> list[WineRecord]:
        """
        Scrape all wines in a category within price range.
        
        Args:
            wine_type: One of 'red', 'white', 'sparkling', 'rose', 'dessert', 'fortified'
            min_price: Minimum price
            max_price: Maximum price
            min_rating: Minimum rating to include
            max_pages: Maximum pages to scrape per category
            
        Returns:
            List of WineRecord objects
        """
        wine_type_id = self.WINE_TYPES.get(wine_type.lower())
        if wine_type_id is None:
            raise ValueError(f"Unknown wine type: {wine_type}. Use one of {list(self.WINE_TYPES.keys())}")
        
        all_wines = []
        
        for page in range(1, max_pages + 1):
            print(f"  Scraping {wine_type} page {page}...")
            
            try:
                response = self.search_wines(
                    wine_type_id=wine_type_id,
                    min_price=min_price,
                    max_price=max_price,
                    min_rating=min_rating,
                    page=page,
                )
                
                wines = self.parse_wine_matches(response, wine_type)
                
                if not wines:
                    print(f"  No more results at page {page}")
                    break
                    
                all_wines.extend(wines)
                print(f"    Found {len(wines)} wines (total: {len(all_wines)})")
                
                # Check if we've hit the last page
                records_matched = response.get("explore_vintage", {}).get("records_matched", 0)
                if page * 50 >= records_matched:
                    print(f"  Reached end of results ({records_matched} total)")
                    break
                    
                time.sleep(self.delay)
                
            except requests.RequestException as e:
                print(f"  Error on page {page}: {e}")
                import traceback
                traceback.print_exc()
                break
                
        return all_wines


def build_dataset(
    output_json: str = "vivino_wines.json",
    output_csv: str = "vivino_wines.csv",
    target_count: int = 50000
):
    """
    Build a comprehensive wine dataset.
    
    Args:
        output_json: Path to save the JSON output
        output_csv: Path to save the CSV output
        target_count: Target number of wines to collect
    """
    scraper = VivinoScraper(country_code="US", state="CA", delay=.3)
    
    price_ranges = [
        (5, 15),
        (15, 25),
        (25, 40),
        (40, 60),
        (60, 100),
        (100, 200),
        (200, 500),
        (500, 1000),
    ]
    
    all_wines = []
    seen_ids = set()  # For deduplication by vintage_id
    
    for wine_type in scraper.WINE_TYPES.keys():
        print(f"\n{'='*50}")
        print(f"Scraping {wine_type.upper()} wines")
        print('='*50)
        
        for min_price, max_price in price_ranges:
            print(f"\nPrice range: ${min_price} - ${max_price}")
            
            wines = scraper.scrape_category(
                wine_type=wine_type,
                min_price=min_price,
                max_price=max_price,
                max_pages=30  # ~1500 wines per price bracket max **may want to adjust
            )
            
            # Deduplicate by vintage_id
            new_count = 0
            for wine in wines:
                if wine.vintage_id not in seen_ids:
                    seen_ids.add(wine.vintage_id)
                    all_wines.append(asdict(wine))
                    new_count += 1
            
            print(f"  Added {new_count} new wines (total unique: {len(all_wines)})")
            
            if len(all_wines) >= target_count:
                print(f"\n Reached target of {target_count} wines!")
                break
                
        if len(all_wines) >= target_count:
            break
    
    # Save to JSON
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump({
            "wines": all_wines,
            "count": len(all_wines),
            "metadata": {
                "country": "US",
                "state": "CA",
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
        }, f, indent=2)
    
    print(f"\n Saved {len(all_wines)} wines to {output_json}")
    
    # Save to CSV for easy use with pandas(certain foreign characters get weird)
    if all_wines:
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=all_wines[0].keys())
            writer.writeheader()
            writer.writerows(all_wines)
        print(f" Saved {len(all_wines)} wines to {output_csv}")
    
    return all_wines


# test function
'''
def quick_test():
    """Run a quick test to verify the scraper works."""
    print("Running quick test...")
    scraper = VivinoScraper()
    
    wines = scraper.scrape_category("red", min_price=20, max_price=40, max_pages=2)
    
    print(f"\n Found {len(wines)} wines")
    
    if wines:
        print("\nSample wine:")
        sample = asdict(wines[0])
        for key, value in sample.items():
            print(f"  {key}: {value}")
    
    return wines
'''

#if __name__ == "__main__":
    #wines = quick_test()    
    #build_dataset("vivino_wines.json", "vivino_wines.csv", target_count=50000)
