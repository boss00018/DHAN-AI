import requests
import os
from dotenv import load_dotenv

load_dotenv()

STOCK_API_KEY = os.getenv('STOCK_API_KEY')
STOCK_API_BASE = "https://stock.indianapi.in"

def test_api(endpoint, name):
    headers = {'x-api-key': STOCK_API_KEY, 'Content-Type': 'application/json'}
    url = f"{STOCK_API_BASE}/{endpoint}"
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"\n{name}:")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {str(data)[:200]}...")
            return True
        else:
            print(f"Error: {response.text[:100]}")
            return False
    except Exception as e:
        print(f"{name} Error: {e}")
        return False

# Test all APIs
apis = [
    ('trending', 'Trending Stocks'),
    ('NSE_most_active', 'NSE Active'),
    ('BSE_most_active', 'BSE Active'),
    ('news', 'Market News'),
    ('commodities', 'Gold/Commodities'),
    ('mutual_funds', 'Mutual Funds'),
    ('ipo', 'IPO Data'),
    ('price_shockers', 'Price Shockers'),
    ('stocks/RELIANCE', 'Reliance Stock'),
    ('stocks/HDFCBANK', 'HDFC Bank Stock')
]

working = 0
total = len(apis)

print("=== API Integration Test ===")
for endpoint, name in apis:
    if test_api(endpoint, name):
        working += 1

print(f"\n=== SUMMARY ===")
print(f"Working APIs: {working}/{total}")
print(f"Success Rate: {(working/total)*100:.1f}%")

if working < total:
    print("\n⚠️ Some APIs not working - check API key or endpoints")
else:
    print("\n✅ All APIs integrated properly!")