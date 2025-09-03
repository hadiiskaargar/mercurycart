# MercuryCart 🛒  
**Multi-marketplace Price & Stock Intelligence Scraper**

---

## ✨ Overview
MercuryCart is a modular scraping framework that collects product data from e-commerce marketplaces.  
The initial implementation supports **eBay search results**, with flexible architecture to add more sources (e.g., Google Shopping, Etsy, Shopify).

**Key features:**
- Fetch product listings (title, price, currency, URL, images, rating, reviews).
- Anti-bot ready: proxy rotation, user-agent pool, request backoff.
- Normalization of text and price.
- Deduplication across pages.
- Storage in **CSV** or **Parquet**.
- CLI interface for running jobs.
- Optional **enrichment step**: open each item page to extract seller & availability.

---

## 🗂 Project Structure
```
mercurycart/          # core package
  ├── fetcher/        # HTTP + Playwright browser fetchers
  ├── sources/ebay/   # builder, parser, strategy for eBay
  ├── storage/        # CSV / Parquet writers
  ├── normalizers/    # text & price normalization
  ├── orchestrator/   # run manager
  └── ...
scripts/              # helper scripts (e.g., clean_csv.py)
examples/             # sample outputs for demo
```

---

## ⚡️ Installation
```bash
git clone https://github.com/<your-username>/mercurycart.git
cd mercurycart
python -m venv .venv
source .venv/bin/activate   # (Linux/macOS)
pip install -r requirements.txt
```

---

## 🚀 Usage

### Basic scrape (eBay)
```bash
python -m mercurycart.cli scrape --source ebay --q "iphone 15" --limit 20 --out data/output.csv
```

### With enrichment (also collects seller & availability)
```bash
python -m mercurycart.cli scrape --source ebay --q "iphone 15" --limit 10 --enrich --out data/output.csv
```

---

## 📊 Example Output
From query: `iphone 15`

| title                               | price  | currency | url                                      | seller        |
|-------------------------------------|--------|----------|------------------------------------------|---------------|
| Apple iPhone 15 Pro Max - 128GB     | 1099.0 | USD      | https://www.ebay.com/itm/1234567890      | best_seller   |
| Apple iPhone 15 - Fully Unlocked    | 485.0  | USD      | https://www.ebay.com/itm/9876543210      | trusted_store |

📌 See full sample in [`examples/sample_output.csv`](examples/sample_output.csv)  

---

## 🛠 Roadmap
- [ ] Add Google Shopping connector
- [ ] Add Etsy connector
- [ ] Integrate proxy pool & user-agent rotation
- [ ] Deploy with Docker for reproducible runs

---

## 📜 License
MIT License

ℹ️ Notes on Missing Fields (null values)

In the sample rows (4–10), some fields appear as null.
This is expected behavior due to how eBay’s search results work:

Seller & Availability → These fields are not displayed on search result pages. They can only be extracted from each product’s detail page (handled by the optional enrichment step).

Rating & Review Count → Not all products in search results show ratings or review counts; therefore, these fields may be empty for certain items.

Images / Price variations → Some cards use dynamic loading or range-based prices (e.g., “$10–$15”), which may not always parse into a single numeric value.

📌 This demonstrates the difference between search-level data (fast, lightweight) and enriched item-level data (slower but more complete).