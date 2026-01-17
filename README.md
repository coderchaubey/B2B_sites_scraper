# Data Engineering Challenge

A modular data pipeline that scrapes IndiaMART product listings, cleans and normalizes the data, and generates exploratory insights through visualizations.
---

## Overview

The pipeline collects product listings across multiple cities and performs exploratory data analysis (EDA) to understand:

- Price distributions
- Supplier presence
- City-level market differences

A focused product analysis (e.g., *iPhone*, *1.5 ton AC*) allows deeper inspection of specific subcategories.

**Data source:** Parquet files in src/data/cleaned/ (one file per city per search term)
---

## What It Does

This project implements an end-to-end data pipeline:

1. Scrapes product listings from IndiaMART
2. Normalizes raw data into a clean, structured schema
3. Stores cleaned data in Parquet format
4. Generates visual and statistical insights via EDA

The architecture is modular and can be extended to other B2B marketplaces (e.g., Alibaba) with minimal changes.

The pipeline supports **both HTML scraping and API-based ingestion**.  
Since IndiaMART APIs are undocumented, both sources are treated as independent ingestion paths and normalized into a common schema.
---

## Project Structure

scraper/        ->  Fetching and parsing logic (HTML + API)
pipeline/       -> Data cleaning and normalization
analysis/       -> EDA, visualizations, and insights
data/raw/       -> Raw scraped CSV files
data/cleaned/   -> Cleaned Parquet datasets
data/raw_html/  -> Cached HTML responses
data/raw_json/  -> Cached API responses
main.py         -> Pipeline entry point



## How It Works

1. Fetch product listings for a search term and city

2. Parse HTML / JSON responses

3. Save raw data as CSV

4. Clean and normalize fields

5. Persist cleaned data as Parquet

6. Run exploratory analysis and visualization


## Responsible Scraping
The scraper is designed to be polite and avoid getting blocked:
- Uses realistic browser headers
- Adds random delays between requests
- Implements retry logic with backoff
- Optional local caching

## Data Schema
Each product listing contains:

| Column           | Description                               |
| ---------------- | ----------------------------------------- |
| `search_term`    | Search term used to query the marketplace |
| `requested_city` | City specified in the request             |
| `name`           | Product title                             |
| `price_raw`      | Raw price string from the source          |
| `price_value`    | Extracted numeric price                   |
| `unit`           | Unit of measurement (if available)        |
| `company`        | Supplier or company name                  |
| `state`          | Supplier state                            |
| `address`        | Supplier address                          |
| `city`           | Supplier city                             |
| `rating`         | Supplier rating                           |
| `rating_count`   | Number of ratings                         |
| `product_url`    | Direct product listing URL                |
| `item_id`        | Product identifier                        |
| `category`       | Product category                          |


## Data Cleaning

- The cleaning pipeline:
- Exracts numeric prices and units
- Normalizes text fields
- Handles missing and malformed values
- Converts ratings and counts to numeric types


# Visualizations & Analysis:
The EDA module (analysis.py) generates insights across multiple cities using the cleaned Parquet datasets.

## Core Analysis

- Summary statistics for price and rating

- Distribution plots to identify skew and outliers

## City-Level Analysis

- Number of listings per city

- Average prices

- Unique supplier counts

## Data Quality Checks

- Missing price and rating percentages

- Invalid rating values

- Zero or negative prices

## Keyword Analysis

- Frequent keywords in product titles


## Insight Generation

- Automatically derived insights include:

- Price variation across cities

- Cities with highest listing volume

- Overall supplier rating trends

## Focused Product Analysis

- Using the --focus flag, the analysis drills down into a specific product type (e.g. iphone, 1.5 ton ac):

- Filters relevant listings

- Compares average prices across cities

- Identifies a representative listing near the market average

- Example:

```python -m src.eda.analysis phones --focus iphone```

## Price vs Rating Hypothesis

A supplier-level comparison evaluates whether higher-priced suppliers tend to have higher ratings, supported by:
- scatter plots
- correlation metrics.

## Quick Start
- **Configuration:**

- Create a VENV using ```python -m venv .venv```
  
- Activate it using ```.\.venv\Scripts\Activate.ps1```
  
- Go to src/config.py

- Set USE_CACHE = True/False (You can toggle according to the need for caching)

- Modify city list as needed

- Parse using JSON: ```python3 -m src.main phones AC fridge --fetcher json```

- Parse using HTML: ```python3 -m src.main phones --fetcher html```

**Install dependencies:**
```pip install -r requirements.txt```

## Scrape products:

```python3 -m src.main phones AC fridge --fetcher html```

- Creates:

data/raw/products_<search_term>_<city_name>.csv

data/cleaned/<search_term>_<city_name>.parquet

## Run EDA:
```python3 -m src.eda.analysis AC```
## Focused mode:
```python3 -m src.eda.analysis phones --focus samsung```

## Extending the Pipeline

- New marketplaces can be added by:

- Implementing a new parser module

- Adding the source URL to config.py

- Emitting the same normalized schema

- No changes are required in cleaning or analysis layers.

- Why Parquet?
Parquet provides efficient compression, preserves data types, and enables faster analytical queries — making it ideal for EDA and downstream analysis.
