# BusinessMind AI

Small businesses ke liye AI assistant jo **Streamlit** aur **Google GenAI SDK (google-genai)** par bana hai.

## Features
- **Customer Reply:** Customer ke sawal ya shikayat ka tone ke mutabiq jawab.
- **Marketing Post:** Instagram, Facebook, aur WhatsApp Broadcast ke liye promotional post.
- **Product Writer:** Product description aur key highlights.
- **Sales Assistant:** WhatsApp sales pitch, follow-up message, aur objection handling.
- **Offer & Price:** Discount offers, combo/bundle deals, aur price value pitch.
- **Business Advisor:** Business challenges ke liye step-by-step mashwara.
- **Session Output History:** Session ke andar generated outputs ka record, one-click copy box, aur clear history option.
- **Roman Urdu & English:** Har output ke liye language selection (Roman Urdu ya English).
- **Model Fallback & Retry:** 503 ya 429 overload aane par automatic retry aur backup models (gemini-3.5-flash-lite, gemini-2.5-flash-lite, gemini-2.0-flash).

## Setup & Run
1. Virtual environment activate karein aur dependencies install karein:
   source .venv/bin/activate
   pip install -r requirements.txt

2. .env file mein apni API key rakhein (GEMINI_API_KEY Git mein commit nahi hoti):
   GEMINI_API_KEY=your_api_key_here

3. App chalayein:
   streamlit run app.py
