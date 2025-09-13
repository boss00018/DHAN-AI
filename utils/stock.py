import os
import requests
from dotenv import load_dotenv
load_dotenv()
STOCK_API_KEY = os.getenv('STOCK_API_KEY')
BASE_URL = 'https://indian-stock-api.example.com'  # Replace with actual API URL

def get_stock_details(stock_name):
    url = f"{BASE_URL}/stock?name={stock_name}&apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_trending_stocks():
    url = f"{BASE_URL}/trending?apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_mutual_funds():
    url = f"{BASE_URL}/mutual_funds?apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_52_week_high_low(stock_name):
    url = f"{BASE_URL}/fetch_52_week_high_low_data?name={stock_name}&apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_historical_data(stock_name):
    url = f"{BASE_URL}/historical_data?name={stock_name}&apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_ipo_details():
    url = f"{BASE_URL}/ipo?apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def get_market_news():
    url = f"{BASE_URL}/news?apikey={STOCK_API_KEY}"
    try:
        response = requests.get(url)
        return response.json()
    except Exception as e:
        return {"error": str(e)}
