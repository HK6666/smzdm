# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ZDM Crawler is a web scraping and monitoring system for Smzdm.com (什么值得买), a Chinese deal-sharing website. Built with Python/FastAPI, it aggregates special offers, monitors prices, and provides AI-powered product analysis.

## Commands

**Run the application:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 9527 --reload
# or
python app/main.py
```

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Environment setup:**
```bash
cp .env.example .env
# Configure: DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
# Optional: OPENAI_API_KEY for AI analysis features
```

## Architecture

The project follows a layered architecture:

```
app/
├── api/routes/     # FastAPI REST endpoints (products.py, monitor.py)
├── crawler/        # Web scraping logic with anti-detection
├── crud/           # Database operations (SQLAlchemy)
├── database/       # MySQL connection setup
├── models/         # SQLAlchemy ORM models
├── schemas/        # Pydantic validation schemas
├── services/       # Business logic (AI analyzer)
├── config.py       # Pydantic-settings configuration
└── main.py         # Application entry point
```

**Key Data Flow:**
1. Scheduled crawler fetches from SMZDM API endpoints
2. Spider parses, deduplicates, and optionally validates via Selenium
3. Products saved to MySQL, checked against price monitors
4. Alerts created when deals match monitor criteria
5. REST API serves data to frontend SPA

## Key Components

**Spider (`crawler/spider.py`):** Core crawler with multi-page pagination, random UA rotation, incremental delays with jitter, cookie rotation, and retry logic with exponential backoff.

**TargetedSpider (`crawler/targeted_spider.py`):** Keyword-based search crawler that uses SMZDM search API to find specific products. Supports monitor matching and AI analysis for matched items.

**Scheduler (`crawler/scheduler.py`):** Background worker with two tasks:
- Every 10 minutes: cleans stale data, scrapes new deals via full crawler
- Every 30 minutes: runs targeted search for all enabled monitor keywords

**Validator (`crawler/validator.py`):** Selenium headless browser checks if deals are expired by visiting detail pages.

**CookieManager (`crawler/cookie_manager.py`):** Manages browser cookies with auto-refresh and anti-automation detection hiding.

**AIAnalyzer (`services/ai_analyzer.py`):** OpenAI integration for product quality analysis.

## Singleton Patterns

`CookieManager`, `AutoRefresher`, and `AIAnalyzer` use singleton patterns for resource pooling - access via their module-level instances or class methods.

## Database

- MySQL with SQLAlchemy ORM
- Models: `Product` (deal listings), `Monitor` (price rules), `MonitorAlert` (notifications)
- Connection pooling configured in `database/connection.py`
- Sessions injected via FastAPI's `Depends()` pattern

## API Endpoints

- `GET /api/products` - List with filtering/sorting
- `POST /api/crawler/start` - Manual full crawl trigger
- `POST /api/crawler/search?keyword=xxx` - Targeted search crawl for keyword
- `GET /api/crawler/status` - Crawler status
- `GET /api/stats` - Statistics
- `POST /api/monitor/add` - Add monitor with keyword and optional max_price
- `GET /api/monitor/list` - List all monitors
- `POST /api/monitor/toggle/{id}` - Enable/disable monitor
- `POST /api/monitor/delete/{id}` - Delete monitor
- `GET /api/monitor/alerts` - Get alert list with AI analysis

## Configuration

All settings via environment variables (see `.env.example`), loaded through Pydantic's `BaseSettings` with caching in `config.py`.
