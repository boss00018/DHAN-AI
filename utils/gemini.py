import os
import requests
from dotenv import load_dotenv
load_dotenv()
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
GEMINI_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent'

def get_financial_advice(data):
    prompt = data.get('prompt', '')
    user_type = data.get('user_type', 'general')
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    headers = {"Authorization": f"Bearer {GEMINI_API_KEY}", "Content-Type": "application/json"}
    try:
        response = requests.post(GEMINI_URL, json=payload, headers=headers)
        result = response.json()
        advice = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', 'No advice available.')
        return {"advice": advice, "confidence": "85%"}
    except Exception as e:
        return {"error": str(e)}

def analyze_chart_image(image):
    # Placeholder for image analysis using Gemini
    return {"trend": "Bullish", "support": "₹110", "resistance": "₹135", "suggestion": "Hold with stop-loss at ₹108", "confidence": "80%"}
