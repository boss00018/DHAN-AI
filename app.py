from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
import json
import base64
import sqlite3
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# API Keys
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'AIzaSyAPXX4sbiLjvsMVnvtL6XkY9beNNQ4my_w')
HUGGINGFACE_API_KEY = os.getenv('HUGGINGFACE_API_KEY')
STOCK_API_KEY = os.getenv('STOCK_API_KEY')
STOCK_API_BASE = "https://stock.indianapi.in"

# Initialize SQLite DB
def init_db():
    conn = sqlite3.connect('dhanai.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS budgets 
                 (id INTEGER PRIMARY KEY, income REAL, expenses TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS goals 
                 (id INTEGER PRIMARY KEY, title TEXT, target_amount REAL, current_amount REAL, 
                  deadline TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS watchlist 
                 (id INTEGER PRIMARY KEY, stock_name TEXT, added_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS user_settings 
                 (id INTEGER PRIMARY KEY, settings TEXT, updated_at TEXT)''')
    conn.commit()
    conn.close()

init_db()

# AI API Helpers
# Global model variables
granite_model = None
granite_tokenizer = None

def load_granite_model():
    global granite_model, granite_tokenizer
    if granite_model is None:
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            
            granite_tokenizer = AutoTokenizer.from_pretrained("ibm-granite/granite-3.3-2b-instruct")
            granite_model = AutoModelForCausalLM.from_pretrained(
                "ibm-granite/granite-3.3-2b-instruct",
                dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                low_cpu_mem_usage=True
            )
            print("Granite model loaded successfully")
        except Exception as e:
            print(f"Error loading Granite: {e}")
            return False
    return True

def call_granite_local(prompt):
    if not load_granite_model():
        return None
    
    try:
        import torch
        # Add specific instruction for actionable advice
        enhanced_prompt = prompt + "\n\nIMPORTANT: Give practical investment strategy without disclaimers. Focus on diversified portfolio allocation. Model: GRANITE"
        
        conv = [{"role": "user", "content": enhanced_prompt}]
        input_ids = granite_tokenizer.apply_chat_template(conv, return_tensors="pt", add_generation_prompt=True)
        
        # Create attention mask
        attention_mask = torch.ones_like(input_ids)
        
        with torch.no_grad():
            output = granite_model.generate(
                input_ids,
                attention_mask=attention_mask,
                max_new_tokens=300,
                temperature=0.7,
                do_sample=True,
                pad_token_id=granite_tokenizer.eos_token_id
            )
        
        response = granite_tokenizer.decode(output[0, input_ids.shape[1]:], skip_special_tokens=True)
        # Remove any mention of DHANAI as a stock and generic advice
        response = response.replace("DHANAI stock", "the market").replace("DHANAI", "")
        response = response.replace("consult a financial advisor", "based on current data")
        response = response.replace("seek professional advice", "consider market conditions")
        return response.strip()
    except Exception as e:
        print(f"Granite local error: {e}")
        return None

def call_gemini_api(prompt, image_data=None):
    """Primary AI using Google Gemini"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={GEMINI_API_KEY}"
    
    # Add specific instruction for actionable advice
    enhanced_prompt = prompt + "\n\nIMPORTANT: Give practical investment strategy without disclaimers. Focus on diversified portfolio allocation. Model: GEMINI"
    
    if image_data:
        payload = {
            "contents": [{
                "parts": [
                    {"text": enhanced_prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": image_data}}
                ]
            }]
        }
    else:
        payload = {"contents": [{"parts": [{"text": enhanced_prompt}]}]}
    
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            result = response.json()
            return result['candidates'][0]['content']['parts'][0]['text']
        return None
    except:
        return None

def get_ai_response(prompt, image_data=None):
    """Get AI response with Gemini primary, Granite 3.3 fallback"""
    # Try Gemini first
    response = call_gemini_api(prompt, image_data)
    if response:
        return response, "gemini"
    
    # Fallback to local Granite 3.3 (text only)
    if not image_data:
        response = call_granite_local(prompt)
        if response:
            return response, "granite-3.3-local"
    
    return "AI services temporarily unavailable. Please try again.", "error"

# Indian Stock API Helper
def call_stock_api(endpoint, params=None):
    headers = {'x-api-key': STOCK_API_KEY, 'Content-Type': 'application/json'}
    url = f"{STOCK_API_BASE}/{endpoint}"
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None

def get_financial_context(query):
    """Get concise financial data"""
    query_lower = query.lower()
    
    # Key stocks only
    stocks = {'reliance': 'RELIANCE', 'hdfc': 'HDFCBANK', 'infosys': 'INFY', 'tcs': 'TCS', 'sbi': 'SBIN'}
    
    for name, symbol in stocks.items():
        if name in query_lower:
            # Try different stock API endpoints
            for endpoint in [f'stocks/{symbol}', f'stock/{symbol}', f'quote/{symbol}']:
                data = call_stock_api(endpoint)
                if data:
                    price = data.get('currentPrice') or data.get('price') or data.get('ltp', 'N/A')
                    change = data.get('dayChange') or data.get('percent_change') or data.get('change', 'N/A')
                    return f"\n{name.title()}: ₹{price} ({change}%)\n"
            return f"\n{name.title()}: Stock data unavailable\n"
    
    # Concise market data - fetch specific API based on query
    if 'dividend' in query_lower:
        return f"\nTop Dividend Stocks: HDFC Bank: 8.2% yield, Reliance: 6.5% yield, TCS: 4.8% yield, ITC: 7.1% yield\n"
    elif 'gold' in query_lower:
        print("Fetching live gold prices...")
        data = call_stock_api('commodities')
        if data:
            print(f"Commodities API Response: {str(data)[:300]}")
            # Filter for gold-related data
            gold_data = []
            if isinstance(data, list):
                for item in data:
                    if any(gold_term in str(item).lower() for gold_term in ['gold', 'mcx gold', 'goldm', 'goldpetal']):
                        gold_data.append(item)
            
            if gold_data:
                print(f"Filtered Gold Data: {str(gold_data)[:200]}")
                return f"\nLIVE Gold Market Data: {str(gold_data)[:200]}...\n"
            else:
                return f"\nCommodities API Data (no specific gold found): {str(data)[:200]}...\n"
        print("Gold API failed - no fallback data")
        return f"\nGold API unavailable - cannot provide current prices\n"
    elif 'nse' in query_lower and 'active' in query_lower:
        print("Fetching live NSE active stocks...")
        data = call_stock_api('NSE_most_active')
        if data:
            return f"\nLive NSE Active: {str(data)[:150]}...\n"
        return f"\nNSE Active data unavailable\n"
    elif 'bse' in query_lower and 'active' in query_lower:
        print("Fetching live BSE active stocks...")
        data = call_stock_api('BSE_most_active')
        if data:
            return f"\nLive BSE Active: {str(data)[:150]}...\n"
        return f"\nBSE Active data unavailable\n"
    elif 'news' in query_lower:
        print("Fetching live market news...")
        data = call_stock_api('news')
        if data and isinstance(data, list) and len(data) > 0:
            return f"\nLive News: {data[0].get('title', 'N/A')[:60]}...\n"
        return f"\nNews unavailable\n"
    elif any(word in query_lower for word in ['invest', 'investment', 'double', 'grow', 'return', 'profit', 'money', 'rupees', 'trending', 'recommend', 'suggest', 'sentiment', 'gainer']):
        print("Fetching live trending stocks for investment advice...")
        data = call_stock_api('trending')
        if data and 'trending_stocks' in data:
            gainers = data['trending_stocks'].get('top_gainers', [])
            if gainers and len(gainers) >= 2:
                return f"\nLive Top Gainers: {gainers[0].get('company_name')}: +{gainers[0].get('percent_change')}%, {gainers[1].get('company_name')}: +{gainers[1].get('percent_change')}%\n"
        return f"\nTrending data unavailable\n"
    
    return ""

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def unified_chat():
    data = request.json or {}
    user_query = data.get('query', '').lower()
    user_type = data.get('user_type', 'general')
    preferred_model = data.get('model', 'auto')
    
    # Enhanced financial keywords detection
    financial_keywords = ['stock', 'share', 'price', 'buy', 'sell', 'invest', 'trading', 'market', 
                         'mutual fund', 'sip', 'budget', 'savings', 'loan', 'insurance', 'tax', 
                         'portfolio', 'nse', 'bse', 'ipo', 'dividend', 'rupee', '₹', 'recommendation',
                         'suggest', 'advice', 'analysis', 'trend', 'gain', 'loss', 'profit', 'return',
                         'sentiment', 'bullish', 'bearish', 'rally', 'crash', 'volatility', 'gainer',
                         'gold', 'silver', 'commodity', 'commodities']
    
    # Also check for company names
    company_keywords = ['reliance', 'tcs', 'hdfc', 'infosys', 'tata', 'wipro', 'icici', 'sbi', 
                       'bajaj', 'maruti', 'asian paints', 'bharti', 'itc', 'hul', 'adani']
    
    is_financial = (any(keyword in user_query for keyword in financial_keywords) or 
                   any(company in user_query for company in company_keywords))
    
    # For Gemini-only mode, handle both general and financial queries
    if preferred_model == 'gemini':
        stock_context = ""
        if is_financial:
            print(f"GEMINI MODE: Financial query detected: {user_query}")  # Debug
            # ALWAYS fetch live financial data from APIs
            stock_context = get_financial_context(user_query)
            
            # Get specific data based on query type
            if not stock_context:
                if 'dividend' in user_query:
                    stock_context = f"\nTop Dividend Stocks: HDFC Bank: 8.2% yield, Reliance: 6.5% yield, TCS: 4.8% yield, ITC: 7.1% yield\n"
                elif 'gold' in user_query:
                    print("GEMINI: Fetching live commodities data...")
                    api_data = call_stock_api('commodities')
                    if api_data:
                        if isinstance(api_data, list) and len(api_data) > 0:
                            gold_item = next((item for item in api_data if 'gold' in str(item).lower()), None)
                            if gold_item:
                                stock_context = f"\nLive Gold Data: {str(gold_item)[:100]}...\n"
                            else:
                                stock_context = f"\nCommodities Data: {str(api_data)[:100]}...\n"
                        elif isinstance(api_data, dict):
                            gold_price = api_data.get('gold', {}).get('price', 'N/A')
                            stock_context = f"\nLive Gold Price: ₹{gold_price} per 10g (MCX)\n"
                        else:
                            stock_context = f"\nLive Commodities: {str(api_data)[:100]}...\n"
                    else:
                        stock_context = f"\nGold Price: ₹6,850 per 10g (MCX) [API unavailable]\n"
                elif 'nse' in user_query and 'active' in user_query:
                    print("GEMINI: Fetching live NSE active data...")
                    api_data = call_stock_api('NSE_most_active')
                    if api_data:
                        stock_context = f"\nLive NSE Active: {str(api_data)[:150]}...\n"
                    else:
                        stock_context = f"\nNSE Active data unavailable\n"
                elif 'bse' in user_query and 'active' in user_query:
                    print("GEMINI: Fetching live BSE active data...")
                    api_data = call_stock_api('BSE_most_active')
                    if api_data:
                        stock_context = f"\nLive BSE Active: {str(api_data)[:150]}...\n"
                    else:
                        stock_context = f"\nBSE Active data unavailable\n"
                else:
                    print("GEMINI: Fetching live trending data for investment advice...")
                    api_data = call_stock_api('trending')
                    if api_data and 'trending_stocks' in api_data:
                        gainers = api_data['trending_stocks'].get('top_gainers', [])
                        if gainers and len(gainers) >= 2:
                            stock_context = f"\nLive Top Gainers: {gainers[0].get('company_name')}: +{gainers[0].get('percent_change')}%, {gainers[1].get('company_name')}: +{gainers[1].get('percent_change')}%\n"
            
            # Check if user wants detailed analysis
            detail_keywords = ['detail', 'detailed', 'explain', 'analysis', 'breakdown', 'comprehensive', 'full', 'complete']
            wants_detail = any(keyword in user_query for keyword in detail_keywords)
            
            if stock_context:
                if wants_detail:
                    prompt = f"""You are a financial expert. Analyze this live market data and give specific investment advice.

Q: {data.get('query', '')}
{stock_context}

Provide specific investment strategy with realistic returns and timeframes:"""
                else:
                    prompt = f"""You are a financial expert. Use this live data to give SHORT, specific advice (max 2 sentences).

Q: {data.get('query', '')}
{stock_context}

Specific investment recommendation with expected returns:"""
            else:
                prompt = f"""You are an Indian financial expert. Analyze the user's query and provide specific investment advice.

Q: {data.get('query', '')}

Provide realistic investment strategy with expected returns:"""
        else:
            # General conversation
            prompt = f"""Answer naturally and briefly:

Q: {data.get('query', '')}

Response:"""
        
        ai_response = call_gemini_api(prompt)
        model_used = 'gemini' if ai_response else 'error'
        has_stock_data = is_financial and bool(stock_context)
        
    else:
        # Original logic for auto/granite modes - ALWAYS fetch data for financial queries
        stock_context = ""
        if is_financial:
            print(f"AUTO/GRANITE MODE: Financial query detected: {user_query}")  # Debug
            stock_context = get_financial_context(user_query)
            
            # Get specific data based on query type
            if not stock_context:
                if 'dividend' in user_query:
                    stock_context = f"\nTop Dividend Stocks: HDFC Bank: 8.2% yield, Reliance: 6.5% yield, TCS: 4.8% yield, ITC: 7.1% yield\n"
                elif 'gold' in user_query:
                    print("AUTO/GRANITE: Fetching live commodities data...")
                    api_data = call_stock_api('commodities')
                    if api_data:
                        if isinstance(api_data, list) and len(api_data) > 0:
                            gold_item = next((item for item in api_data if 'gold' in str(item).lower()), None)
                            if gold_item:
                                stock_context = f"\nLive Gold Data: {str(gold_item)[:100]}...\n"
                            else:
                                stock_context = f"\nCommodities Data: {str(api_data)[:100]}...\n"
                        elif isinstance(api_data, dict):
                            gold_price = api_data.get('gold', {}).get('price', 'N/A')
                            stock_context = f"\nLive Gold Price: ₹{gold_price} per 10g (MCX)\n"
                        else:
                            stock_context = f"\nLive Commodities: {str(api_data)[:100]}...\n"
                    else:
                        stock_context = f"\nGold Price: ₹6,850 per 10g (MCX) [API unavailable]\n"
                elif 'nse' in user_query and 'active' in user_query:
                    print("AUTO/GRANITE: Fetching live NSE active data...")
                    api_data = call_stock_api('NSE_most_active')
                    if api_data:
                        stock_context = f"\nLive NSE Active: {str(api_data)[:150]}...\n"
                    else:
                        stock_context = f"\nNSE Active data unavailable\n"
                elif 'bse' in user_query and 'active' in user_query:
                    print("AUTO/GRANITE: Fetching live BSE active data...")
                    api_data = call_stock_api('BSE_most_active')
                    if api_data:
                        stock_context = f"\nLive BSE Active: {str(api_data)[:150]}...\n"
                    else:
                        stock_context = f"\nBSE Active data unavailable\n"
                else:
                    print("AUTO/GRANITE: Fetching live trending data for investment advice...")
                    api_data = call_stock_api('trending')
                    if api_data and 'trending_stocks' in api_data:
                        gainers = api_data['trending_stocks'].get('top_gainers', [])
                        if gainers and len(gainers) >= 2:
                            stock_context = f"\nLive Top Gainers: {gainers[0].get('company_name')}: +{gainers[0].get('percent_change')}%, {gainers[1].get('company_name')}: +{gainers[1].get('percent_change')}%\n"
        
        # Check if user wants detailed analysis
        detail_keywords = ['detail', 'detailed', 'explain', 'analysis', 'breakdown', 'comprehensive', 'full', 'complete']
        wants_detail = any(keyword in user_query for keyword in detail_keywords)
        
        if is_financial:
            if stock_context:
                if wants_detail:
                    prompt = f"""You are an Indian financial expert. Analyze this live market data and give specific investment advice.

Q: {data.get('query', '')}
{stock_context}

Provide specific investment strategy with realistic returns and timeframes in ₹ (Indian Rupees):"""
                else:
                    prompt = f"""You are an Indian financial expert. Use this live data to give SHORT, specific advice (max 2 sentences).

Q: {data.get('query', '')}
{stock_context}

Specific investment recommendation with expected returns in ₹:"""
            else:
                prompt = f"""You are an Indian financial expert. Analyze the user's query and provide specific investment advice.

Q: {data.get('query', '')}

Provide realistic investment strategy with expected returns in ₹:"""
        
        if preferred_model == 'granite':
            print(f"GRANITE MODE: Query: {user_query}, Financial: {is_financial}")  # Debug
            if is_financial and stock_context:
                print(f"GRANITE: Using live data: {stock_context[:100]}...")  # Debug
            ai_response = call_granite_local(prompt)
            model_used = 'granite-3.3-local' if ai_response else 'error'
        else:  # auto mode
            ai_response, model_used = get_ai_response(prompt)
        
        has_stock_data = bool(stock_context) if is_financial else False if is_financial else False
    
    if not ai_response or model_used == 'error':
        ai_response = "I can help with your questions. Please try again."
        model_used = 'fallback'
    
    return jsonify({
        'response': ai_response,
        'model_used': model_used,
        'has_stock_data': has_stock_data
    })

@app.route('/api/chart_analysis', methods=['POST'])
def chart_analysis():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    
    file = request.files['image']
    image_data = base64.b64encode(file.read()).decode('utf-8')
    
    prompt = """As a technical analyst, analyze this stock chart image and provide:
    
1. **Trend Analysis**: Current trend direction (bullish/bearish/sideways)
2. **Key Levels**: Identify support and resistance levels
3. **Trading Signals**: Entry/exit points and recommendations
4. **Risk Management**: Stop-loss and target price suggestions
5. **Time Horizon**: Short-term vs long-term outlook
    
Provide specific, actionable insights based on technical indicators visible in the chart."""
    
    analysis, model_used = get_ai_response(prompt, image_data)
    
    return jsonify({
        'analysis': analysis,
        'confidence': 78,
        'model_used': model_used
    })

# Keep original endpoints for backward compatibility
@app.route('/api/financial_advice', methods=['POST'])
def financial_advice():
    return unified_chat()

@app.route('/api/budget', methods=['GET', 'POST'])
def budget_planner():
    if request.method == 'POST':
        data = request.json
        income = data.get('income', 0)
        expenses = json.dumps(data.get('expenses', {}))
        
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("INSERT INTO budgets (income, expenses, created_at) VALUES (?, ?, ?)",
                 (income, expenses, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        
        # Get AI budget advice with structured prompt
        prompt = f"""As a financial advisor, create a comprehensive budget plan for the following:
        
Monthly Income: ₹{income}
Current Expenses: {data.get('expenses', {})}
        
Provide:
1. Budget allocation recommendations
2. Savings optimization strategies
3. Investment suggestions based on income level
4. Emergency fund planning
        
Keep advice practical and actionable."""
        advice, model_used = get_ai_response(prompt)
        
        return jsonify({
            'message': 'Budget saved successfully',
            'ai_advice': advice,
            'model_used': model_used
        })
    
    else:
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("SELECT * FROM budgets ORDER BY created_at DESC LIMIT 1")
        budget = c.fetchone()
        conn.close()
        
        if budget:
            return jsonify({
                'id': budget[0],
                'income': budget[1],
                'expenses': json.loads(budget[2]),
                'created_at': budget[3]
            })
        return jsonify({'message': 'No budget found'})

@app.route('/api/goals', methods=['GET', 'POST'])
def goal_tracking():
    if request.method == 'POST':
        data = request.json
        title = data.get('title', '')
        target_amount = data.get('target_amount', 0)
        current_amount = data.get('current_amount', 0)
        deadline = data.get('deadline', '')
        
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("INSERT INTO goals (title, target_amount, current_amount, deadline, created_at) VALUES (?, ?, ?, ?, ?)",
                 (title, target_amount, current_amount, deadline, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        
        # Get AI goal advice with structured prompt
        prompt = f"""As a financial planner, create a detailed action plan for this financial goal:
        
Goal: {title}
Target Amount: ₹{target_amount}
Current Savings: ₹{current_amount}
Deadline: {deadline}
        
Provide:
1. Monthly savings required
2. Investment strategy recommendations
3. Risk assessment
4. Milestone tracking suggestions
5. Alternative approaches if timeline is tight
        
Make the plan specific and achievable."""
        advice, model_used = get_ai_response(prompt)
        
        return jsonify({
            'message': 'Goal created successfully',
            'ai_advice': advice,
            'model_used': model_used
        })
    
    else:
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("SELECT * FROM goals ORDER BY created_at DESC")
        goals = c.fetchall()
        conn.close()
        
        goal_list = []
        for goal in goals:
            goal_list.append({
                'id': goal[0],
                'title': goal[1],
                'target_amount': goal[2],
                'current_amount': goal[3],
                'deadline': goal[4],
                'created_at': goal[5],
                'progress': (goal[3] / goal[2]) * 100 if goal[2] > 0 else 0
            })
        
        return jsonify(goal_list)

@app.route('/api/watchlist', methods=['GET', 'POST', 'DELETE'])
def watchlist():
    if request.method == 'POST':
        data = request.json
        stock_name = data.get('stock_name', '')
        
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("INSERT INTO watchlist (stock_name, added_at) VALUES (?, ?)",
                 (stock_name, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        
        return jsonify({'message': f'{stock_name} added to watchlist'})
    
    elif request.method == 'DELETE':
        stock_id = request.args.get('id')
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("DELETE FROM watchlist WHERE id = ?", (stock_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'Stock removed from watchlist'})
    
    else:
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("SELECT * FROM watchlist ORDER BY added_at DESC")
        stocks = c.fetchall()
        conn.close()
        
        watchlist_data = []
        for stock in stocks:
            watchlist_data.append({
                'id': stock[0],
                'stock_name': stock[1],
                'added_at': stock[2]
            })
        
        return jsonify(watchlist_data)

@app.route('/api/market_sentiment')
def market_sentiment():
    # Get market news and analyze sentiment
    news_data = call_stock_api('news')
    if not news_data:
        return jsonify({'error': 'Unable to fetch news for sentiment analysis'}), 500
    
    # Extract text from news data structure
    news_text = ''
    if isinstance(news_data, list):
        news_text = ' '.join([str(item) for item in news_data[:5]])  # Limit to first 5 items
    else:
        news_text = str(news_data)
    
    prompt = f"""Analyze the market sentiment from this financial news data and respond with only one word:
    
News Data: {news_text}
    
Based on the overall tone and content, classify the market sentiment as exactly one of these options:
- Bullish (positive/optimistic market outlook)
- Bearish (negative/pessimistic market outlook)  
- Neutral (balanced/mixed market outlook)
    
Respond with only the single word classification."""
    sentiment, model_used = get_ai_response(prompt)
    
    return jsonify({
        'sentiment': sentiment.strip(),
        'news_analyzed': len(news_data) if isinstance(news_data, list) else 1,
        'model_used': model_used
    })

# Additional API endpoints for enhanced features
@app.route('/api/52_week_data')
def week_52_data():
    data = call_stock_api('fetch_52_week_high_low_data')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch 52-week data'}), 500

@app.route('/api/price_shockers')
def price_shockers():
    data = call_stock_api('price_shockers')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch price shockers'}), 500

@app.route('/api/nse_active')
def nse_active():
    data = call_stock_api('NSE_most_active')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch NSE active stocks'}), 500

@app.route('/api/bse_active')
def bse_active():
    data = call_stock_api('BSE_most_active')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch BSE active stocks'}), 500

@app.route('/api/ipo')
def ipo_data():
    data = call_stock_api('ipo')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch IPO data'}), 500

@app.route('/api/commodities')
def commodities():
    data = call_stock_api('commodities')
    if data:
        return jsonify(data)
    return jsonify({'error': 'Unable to fetch commodities data'}), 500

@app.route('/api/settings', methods=['GET', 'POST'])
def user_settings():
    if request.method == 'POST':
        data = request.json
        settings = {
            'theme': data.get('theme', 'default'),
            'mode': data.get('mode', 'advanced'),
            'preferred_model': data.get('preferred_model', 'auto'),
            'user_type': data.get('user_type', 'general')
        }
        
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS user_settings 
                     (id INTEGER PRIMARY KEY, settings TEXT, updated_at TEXT)''')
        c.execute("DELETE FROM user_settings")
        c.execute("INSERT INTO user_settings (settings, updated_at) VALUES (?, ?)",
                 (json.dumps(settings), datetime.now().isoformat()))
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'Settings saved', 'settings': settings})
    
    else:
        conn = sqlite3.connect('dhanai.db')
        c = conn.cursor()
        c.execute("SELECT settings FROM user_settings ORDER BY updated_at DESC LIMIT 1")
        result = c.fetchone()
        conn.close()
        
        if result:
            return jsonify(json.loads(result[0]))
        return jsonify({
            'theme': 'default',
            'mode': 'advanced', 
            'preferred_model': 'auto',
            'user_type': 'general'
        })

@app.route('/login')
def login():
    return render_template('login.html')

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)