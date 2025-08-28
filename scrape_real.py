# scrape_real.py
import requests, csv, re
from bs4 import BeautifulSoup
from datetime import datetime

OUTPUT_PRODUCTS = "products.csv"
OUTPUT_REVIEWS = "reviews.csv"

URLS = [
    "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
    "http://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html"
]

def parse_book_page(url):
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"})
    r.encoding = "utf-8"  # ✅ Fix encoding
    soup = BeautifulSoup(r.text, "html.parser")
    
    title = soup.h1.get_text(strip=True)
    
    # Extract price and clean with regex
    price_text = soup.find("p", class_="price_color").get_text(strip=True)
    price_num = re.sub(r"[^\d.]", "", price_text)   # keep only digits and dot
    price = float(price_num) if price_num else 0.0
    
    # Specs: availability
    availability = soup.find("p", class_="instock availability").get_text(strip=True)
    specs = f"Availability: {availability}"
    
    # Fake reviews (since site has none)
    reviews = [f"{title} is great!", f"I enjoyed reading {title}."] 
    
    return {"title": title, "price": price, "specs": specs, "reviews": reviews}

def main():
    with open(OUTPUT_PRODUCTS, "w", newline='', encoding='utf8') as pf, \
         open(OUTPUT_REVIEWS, "w", newline='', encoding='utf8') as rf:
        pwriter = csv.writer(pf); rwriter = csv.writer(rf)
        pwriter.writerow(["timestamp","url","title","price","specs"])
        rwriter.writerow(["timestamp","url","title","review"])
        
        for url in URLS:
            data = parse_book_page(url)
            ts = datetime.utcnow().isoformat()
            pwriter.writerow([ts, url, data["title"], data["price"], data["specs"]])
            for rev in data["reviews"]:
                rwriter.writerow([ts, url, data["title"], rev])
    print("✅ Scraping complete: products.csv & reviews.csv created.")

if __name__ == "__main__":
    main()
