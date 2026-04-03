# SEO Crawler — Professional Audit Tool

A powerful Python/Flask web application that crawls any website, checks all internal and external links, analyzes SEO health, and generates professional PDF reports.

## Features

- 🔍 **Deep Website Crawling** — Follows all internal links up to configurable depth
- 🔗 **Link Checker** — Verifies all internal and external links (working / broken)
- 📊 **SEO Analysis** per page:
  - Title tag (length, presence)
  - Meta description (length, presence)
  - H1 / H2 / H3 headings
  - Canonical tags
  - Robots meta
  - Open Graph tags
  - Schema markup (JSON-LD)
  - Image alt text coverage
  - Word count
- 📈 **Performance Metrics** — Load time analysis, slow page detection
- 📄 **PDF Report** — Professional multi-page report with tables, scores, and charts
- 💾 **JSON Export** — Full raw data export
- 🎯 **SEO Score** — Per-page score (0–100) with distribution breakdown

---

## Installation

### Requirements
- Python 3.8+

### Steps

```bash
# 1. Clone or extract this project
cd seo_crawler

# 2. Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Usage

1. Enter the website URL (e.g., `https://example.com`)
2. Choose max pages (20–200) and crawl depth (2–5 levels)
3. Click **Start Audit**
4. Watch the live progress bar
5. View the full report in the browser
6. Download as **PDF** or **JSON**

---

## Project Structure

```
seo_crawler/
├── app.py              # Flask web server + API routes
├── crawler.py          # Core SEO crawling engine
├── report_generator.py # PDF report generation (ReportLab)
├── requirements.txt    # Python dependencies
├── templates/
│   └── index.html      # Frontend UI (dark professional theme)
└── README.md
```

---

## SEO Scoring

| Score | Grade |
|-------|-------|
| 80–100 | Excellent ✅ |
| 60–79  | Good 🔵 |
| 40–59  | Fair ⚠️ |
| 0–39   | Poor ❌ |

Score is calculated based on presence of title, meta description, H1, canonical tag, word count, schema markup, and Open Graph tags.

---

## Notes

- Crawl speed depends on website size and network speed
- External links are checked in parallel (up to 100)
- Respects `max_pages` and `max_depth` limits to avoid overloading target servers
- User-Agent is set to `SEOCrawler/1.0` — always crawl responsibly
