# DHANAI - AI-Powered Wealth Management Platform

## Quick Start

1. **Install Dependencies:**
```bash
pip install -r requirements.txt
```

2. **Run the Application:**
```bash
python app.py
```

3. **Open in Browser:**
```
http://127.0.0.1:5000
```

## Features

### 🤖 AI Financial Assistant
- Personalized advice using Google Gemini
- User type adaptation (Student/Professional/General)
- Confidence scoring for recommendations

### 📊 Stock Chart Analysis
- Upload chart images for AI analysis
- Trend detection and trading recommendations
- Support/resistance level identification

### 📈 Real-Time Market Data
- Trending stocks with live prices
- Market news and sentiment analysis
- Mutual fund recommendations

### 💰 Budget Planning
- AI-powered budget recommendations
- Expense tracking and categorization
- Savings optimization suggestions

### 🎯 Goal Tracking
- Financial goal creation and monitoring
- AI-generated action plans
- Progress visualization

### 👁️ Stock Watchlist
- Personal stock monitoring
- Add/remove stocks easily

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/financial_advice` | POST | Get AI financial advice |
| `/api/chart_analysis` | POST | Analyze uploaded chart images |
| `/api/trending` | GET | Get trending stocks |
| `/api/stocks/<name>` | GET | Get specific stock details |
| `/api/mutual_funds` | GET | Get mutual fund data |
| `/api/news` | GET | Get market news |
| `/api/budget` | GET/POST | Budget planning |
| `/api/goals` | GET/POST | Goal tracking |
| `/api/watchlist` | GET/POST/DELETE | Stock watchlist |
| `/api/market_sentiment` | GET | Market sentiment analysis |

## Configuration

Update `.env` file with your API keys:
```
GEMINI_API_KEY=your_gemini_api_key
STOCK_API_KEY=your_stock_api_key
```

## Database

Uses SQLite for local data storage:
- `budgets` - User budget data
- `goals` - Financial goals
- `watchlist` - Stock watchlist

## Tech Stack

- **Backend:** Flask
- **Frontend:** HTML/CSS/JavaScript
- **AI Engine:** Google Gemini API
- **Database:** SQLite
- **Market Data:** Indian Stock API

## Example Usage

1. **Ask AI for advice:**
   - "Should I invest in mutual funds or stocks?"
   - "Create a budget for ₹50,000 monthly income"

2. **Upload stock charts:**
   - Upload candlestick or line charts
   - Get AI-powered technical analysis

3. **Track goals:**
   - Set financial targets
   - Monitor progress with AI guidance

4. **Monitor markets:**
   - View trending stocks
   - Check market sentiment
   - Get latest financial news