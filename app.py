import os
import time
from datetime import datetime
from dotenv import load_dotenv
import streamlit as st
from google import genai
from google.genai import types
from google.genai.errors import APIError

load_dotenv(".env", override=True)
api_key = (os.getenv("GEMINI_API_KEY") or "").strip()

st.set_page_config(page_title="BusinessMind AI", page_icon="💼", layout="centered")
st.title("💼 BusinessMind AI")
st.caption("Small businesses ke liye AI Business Assistant — Replies, Offers, Sales & Growth")

if not api_key:
    st.error("GEMINI_API_KEY nahi mili. Project root mein .env file banayein ya cloud secrets mein GEMINI_API_KEY set karein.")
    st.stop()

if "history" not in st.session_state:
    st.session_state.history = []

BIZ_PRESETS = {
    "Clothing Store": ("Urban Threads", "Online clothing store, hoodies, kurtis, COD across Pakistan"),
    "Skincare & Beauty": ("Glow Rituals", "Skincare serums, moisturizers, beauty bundles"),
    "Cafe & Food": ("Crave Corner", "Fresh snacks, coffee, dessert boxes, local delivery"),
}

def apply_biz_preset(preset_name: str):
    biz_n, biz_t = BIZ_PRESETS[preset_name]
    st.session_state["biz_name_input"] = biz_n
    st.session_state["biz_type_input"] = biz_t


with st.sidebar:
    st.header("Business Profile")
    p_col1, p_col2, p_col3 = st.columns(3)
    p_col1.button("Clothing", key="preset_cloth", on_click=apply_biz_preset, args=("Clothing Store",))
    p_col2.button("Beauty", key="preset_skin", on_click=apply_biz_preset, args=("Skincare & Beauty",))
    p_col3.button("Cafe", key="preset_cafe", on_click=apply_biz_preset, args=("Cafe & Food",))
    business_name = st.text_input("Business Ka Naam", key="biz_name_input", placeholder="Maslan: Urban Threads")
    business_type = st.text_input("Business Ki Type / Products", key="biz_type_input", placeholder="Maslan: Online clothing store, salon, cafe")
    output_lang = st.selectbox("Jawab Ki Zaban", ["Roman Urdu", "English"])
    st.caption("Yeh settings tamam tabs ke liye apply hongi.")

client = genai.Client(api_key=api_key)

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Replies",
    "Posts",
    "Products",
    "Sales",
    "Offers",
    "Advisor",
    "Campaign Pack",
])

MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
MAX_INPUT_CHARS = 4000

SAMPLES = {
    "reply": {
        "Late Order Inquiry": "Assalam-o-Alaikum, maine 4 din pehle order diya tha, abhi tak tracking update nahi mili. Kab tak deliver hoga?",
        "Size Exchange Request": "Hi, mujhe jo shirt mili hai uska size thora tight hai. Kya medium se large mein exchange ho sakta hai?",
    },
    "promo": {
        "Weekend 20% Flash Sale": "Weekend par tamam winter wear par 20% off aur Rs. 2,500+ order par free delivery",
        "New Arrival Drop": "Nayi linen kurti collection live ho gayi hai, limited stock aur cash on delivery available",
    },
    "prod": {
        "name": "Cotton Oversized Hoodie",
        "details": "400 GSM combed fleece, unisex relaxed fit, breathable aur pill-resistant, price Rs. 3,499",
    },
    "sales": {
        "Price Objection (Rs. 3,499)": "Product: Cotton Oversized Hoodie (Rs. 3,499). Customer keh raha hai ke price thori zyada hai aur COD chahiye.",
        "Cart / Inquiry Follow-up": "Customer ne kal serum aur moisturizer ki price poochi thi, phir reply nahi kiya. Polite follow-up bhejna hai.",
    },
    "offer": {
        "Weekend Bundle Offer": "2 hoodies bundle banana hai: ek hoodie Rs. 3,499 ki hai, cost Rs. 1,750 per piece, profit margin bacha kar attractive combo offer chahiye",
        "Price Value Justification": "Handmade skincare set Rs. 2,800 ka hai, cost Rs. 1,250, customer ko quality aur ingredients ka value samjhana hai",
    },
    "adv": {
        "Repeat Customers Plan": "Hamare paas pichle 3 mahine ke 180 customers ka WhatsApp data hai, is mahine repeat orders kaise barhayein?",
        "Slow Weekday Sales": "Monday se Thursday sales kam rehti hain, kam budget mein orders kaise improve karein?",
    },
    "pack": {
        "Winter Hoodie Launch": "Product: Cotton Oversized Hoodie (Rs. 3,499), 400 GSM fleece, unisex. Offer: 2 hoodies par Rs. 500 off aur free delivery. Goal: WhatsApp broadcast aur Instagram se orders lena.",
        "Skincare Combo Promo": "Product: Vitamin C Serum + Moisturizer Set (Rs. 2,800), suit all skin types. Goal: DM inquiries ko jaldi order mein convert karna.",
    },
}



def apply_sample(state_key: str, text: str):
    st.session_state[state_key] = text

def clear_keys(keys: list[str]):
    for k in keys:
        st.session_state[k] = ""

def validate_text(value: str, label: str) -> bool:
    cleaned = (value or "").strip()
    if not cleaned:
        st.warning(f"Pehle {label} likhein.")
        return False
    if len(cleaned) > MAX_INPUT_CHARS:
        st.warning(f"{label} bohot lamba hai ({len(cleaned)} characters). Baraye meherbani {MAX_INPUT_CHARS} characters ke andar rakhein.")
        return False
    return True

def format_user_error(err: Exception) -> str:
    msg = str(err)
    upper = msg.upper()
    if "API_KEY_INVALID" in upper or "PERMISSION_DENIED" in upper or "403" in upper or "401" in upper:
        return "API key invalid ya unauthorized lag rahi hai. Apni GEMINI_API_KEY check karein."
    if "429" in upper or "RESOURCE_EXHAUSTED" in upper or "QUOTA" in upper:
        return "API rate limit ya quota full ho gaya hai. 1–2 minute ruk kar dobara try karein."
    if "503" in upper or "UNAVAILABLE" in upper or "OVERLOADED" in upper:
        return "AI model abhi busy hai. Thori der baad dobara try karein."
    if "CONNECT" in upper or "NETWORK" in upper or "TIMED OUT" in upper or "TIMEOUT" in upper:
        return "Internet ya network connection mein masla aaya hai. Connection check kar ke dobara try karein."
    return f"Request complete nahi ho saki. Dobara try karein ({msg[:180]})."

def build_history_markdown(items: list[dict], filter_label: str) -> str:
    biz_title = (business_name or "").strip() or "Not specified"
    biz_kind = (business_type or "").strip() or "General small business"
    out_lines = [
        "# BusinessMind AI - Exported Output History",
        f"- Exported At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Business Name: {biz_title}",
        f"- Business Type: {biz_kind}",
        f"- Filter: {filter_label}",
        f"- Total Items: {len(items)}",
        "",
    ]
    for idx, item in enumerate(items, start=1):
        out_lines.extend([
            f"## {idx}. {item['tool']} ({item['lang']}) - {item['time']}",
            "",
            item["text"],
            "",
        ])
    return "\n".join(out_lines).strip() + "\n"

def run_ai(system_prompt: str, user_prompt: str) -> str:
    if output_lang == "Roman Urdu":
        lang_rule = "Write the entire response in clear, natural Roman Urdu (Urdu written in English/Latin script) that sounds like a real, polite Pakistani/South Asian small business owner on WhatsApp or social media. End with a short line starting with 'Next Step:' giving one practical execution tip. Keep brand names and numbers clear. Never use bracket placeholders like [Price] or [Customer Name]; write clean ready-to-send wording even from short inputs."
    else:
        lang_rule = "Write the entire response in clear, natural, human-sounding English suited to a small business owner. End with a short line starting with 'Next Step:' giving one practical execution tip. Never use bracket placeholders like [Price] or [Customer Name]; write clean ready-to-send wording."
    biz_name_clean = (business_name or "Not specified").strip()
    biz_type_clean = (business_type or "General small business").strip()
    biz_ctx = f"Business Name: {biz_name_clean} | Business Type: {biz_type_clean}"
    final_system = f"{system_prompt}\n{biz_ctx}\n{lang_rule}"
    last_err = None
    for model_name in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt.strip(),
                    config=types.GenerateContentConfig(
                        system_instruction=final_system,
                        temperature=0.65,
                    ),
                )
                if response.text and response.text.strip():
                    return response.text.strip()
                last_err = RuntimeError("Empty response received from model.")
            except APIError as e:
                last_err = e
                msg = str(e)
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
            except Exception as e:
                last_err = e
                break
    raise RuntimeError(format_user_error(last_err or Exception("Unknown error")))

def render_result(text: str, label: str = "Copy Text", tool_name: str = "AI Output"):
    st.markdown(text)
    st.caption(label)
    st.code(text, language=None)
    st.session_state.history.insert(0, {
        "time": datetime.now().strftime("%H:%M:%S"),
        "tool": tool_name,
        "lang": output_lang,
        "text": text,
    })

with tab1:
    c1, c2, c3 = st.columns([1.4, 1.4, 1])
    c1.button("Sample: Late Order", key="samp_reply_1", on_click=apply_sample, args=("customer_msg_input", SAMPLES["reply"]["Late Order Inquiry"]))
    c2.button("Sample: Size Exchange", key="samp_reply_2", on_click=apply_sample, args=("customer_msg_input", SAMPLES["reply"]["Size Exchange Request"]))
    c3.button("Clear", key="clr_reply", on_click=clear_keys, args=(["customer_msg_input"],))
    customer_msg = st.text_area("Customer Ka Message", key="customer_msg_input", placeholder="Customer ka sawal ya shikayat yahan paste karein...")
    tone = st.selectbox("Andaz (Tone)", ["Friendly & Helpful", "Polite & Professional", "Short & Direct"], key="reply_tone")
    if st.button("Generate Reply", key="btn_reply"):
        if validate_text(customer_msg, "customer ka message"):
            with st.spinner("Reply tayyar ho raha hai..."):
                try:
                    out = run_ai(f"You are a customer support assistant. Write a {tone} reply that acknowledges the customer's message, gives a helpful answer or clear next step, and stays concise and easy to read.", customer_msg)
                    render_result(out, "One-Click Copy Reply", "Customer Reply")
                except Exception as err:
                    st.error(str(err))

with tab2:
    p1, p2, p3 = st.columns([1.4, 1.4, 1])
    p1.button("Sample: Weekend Sale", key="samp_promo_1", on_click=apply_sample, args=("promo_goal_input", SAMPLES["promo"]["Weekend 20% Flash Sale"]))
    p2.button("Sample: New Arrival", key="samp_promo_2", on_click=apply_sample, args=("promo_goal_input", SAMPLES["promo"]["New Arrival Drop"]))
    p3.button("Clear", key="clr_promo", on_click=clear_keys, args=(["promo_goal_input"],))
    promo_goal = st.text_input("Offer / Campaign Ka Topic", key="promo_goal_input", placeholder="Maslan: Weekend par 20% discount")
    platform = st.selectbox("Platform", ["Instagram", "Facebook", "WhatsApp Broadcast"])
    if st.button("Generate Post", key="btn_promo"):
        if validate_text(promo_goal, "campaign ka topic"):
            with st.spinner("Marketing post likhi ja rahi hai..."):
                try:
                    out = run_ai("You are a practical small-business marketing copywriter.", f"Create a high-converting {platform} post for: {promo_goal}. Include a hook, key details, and a clear call to action matched to {platform}.")
                    render_result(out, "One-Click Copy Post", f"Marketing Post ({platform})")
                except Exception as err:
                    st.error(str(err))

with tab3:
    pr1, pr2 = st.columns([2, 1])
    if pr1.button("Load Hoodie Sample", key="samp_prod_1"):
        st.session_state["prod_name_input"] = SAMPLES["prod"]["name"]
        st.session_state["prod_details_input"] = SAMPLES["prod"]["details"]
    pr2.button("Clear", key="clr_prod", on_click=clear_keys, args=(["prod_name_input", "prod_details_input"],))
    product_name = st.text_input("Product Ka Naam", key="prod_name_input", placeholder="Maslan: Cotton Oversized Hoodie")
    product_details = st.text_area("Khasoosiyat / Qeemat / Material", key="prod_details_input", placeholder="Maslan: 400 GSM fleece, unisex, Rs. 3,499")
    if st.button("Write Description", key="btn_prod"):
        if validate_text(product_name, "product ka naam"):
            with st.spinner("Description likhi ja rahi hai..."):
                try:
                    details_clean = (product_details or "").strip() or "Not provided"
                    out = run_ai("You are an e-commerce product copywriter.", f"Write a clear, persuasive product description and 3 crisp bullet highlights (fit/material, everyday benefit, and buying confidence) for '{product_name.strip()}'. Details: {details_clean}")
                    render_result(out, "One-Click Copy Description", "Product Writer")
                except Exception as err:
                    st.error(str(err))

with tab4:
    s1, s2, s3 = st.columns([1.4, 1.4, 1])
    s1.button("Sample: Price Objection", key="samp_sales_1", on_click=apply_sample, args=("sales_context_input", SAMPLES["sales"]["Price Objection (Rs. 3,499)"]))
    s2.button("Sample: Follow-up", key="samp_sales_2", on_click=apply_sample, args=("sales_context_input", SAMPLES["sales"]["Cart / Inquiry Follow-up"]))
    s3.button("Clear", key="clr_sales", on_click=clear_keys, args=(["sales_context_input"],))
    sales_mode = st.selectbox("Sales Message Ki Type", ["WhatsApp Sales Pitch", "Customer Follow-up Message", "Objection Reply (Price / Trust)"])
    sales_context = st.text_area("Product, Offer Ya Customer Ki Baat", key="sales_context_input", placeholder="Maslan: Hoodie Rs. 3,499 ki hai, customer keh raha hai price thori zyada hai")
    if st.button("Generate Sales Message", key="btn_sales"):
        if validate_text(sales_context, "product ya customer ki detail"):
            with st.spinner("Sales message tayyar ho raha hai..."):
                try:
                    out = run_ai(f"You are a top-performing WhatsApp sales closer. Write a natural, chat-friendly, respectful, non-pushy {sales_mode} that builds trust, addresses the exact situation cleanly, and ends with an easy next step.", f"Task: {sales_mode}\nDetails: {sales_context}")
                    render_result(out, "One-Click Copy Sales Message", f"Sales Assistant ({sales_mode})")
                except Exception as err:
                    st.error(str(err))

with tab5:
    o1, o2, o3 = st.columns([1.4, 1.4, 1])
    o1.button("Sample: Combo Deal", key="samp_offer_1", on_click=apply_sample, args=("pricing_input_box", SAMPLES["offer"]["Weekend Bundle Offer"]))
    o2.button("Sample: Value Pitch", key="samp_offer_2", on_click=apply_sample, args=("pricing_input_box", SAMPLES["offer"]["Price Value Justification"]))
    o3.button("Clear", key="clr_offer", on_click=clear_keys, args=(["pricing_input_box"],))
    offer_type = st.selectbox("Offer / Pricing Ki Type", ["Discount & Promo Offer", "Combo / Bundle Deal", "Price Justification & Value Pitch"])
    pricing_input = st.text_area("Cost, Price Ya Offer Ki Details", key="pricing_input_box", placeholder="Maslan: Original price Rs. 3,500, cost Rs. 1,800, weekend flash deal banani hai")
    m1, m2 = st.columns(2)
unit_cost = m1.number_input("Unit Cost (Rs.)", min_value=0, step=50, value=0, key="offer_unit_cost")
sell_price = m2.number_input("Selling Price (Rs.)", min_value=0, step=50, value=0, key="offer_sell_price")
margin_ctx = ""
if sell_price > 0:
    profit_rs = sell_price - unit_cost
    margin_pct = (profit_rs / sell_price) * 100
    st.caption(f"Estimated Profit: Rs. {profit_rs:,} | Margin: {margin_pct:.1f}%")
    margin_ctx = f"\nUnit Cost: Rs. {unit_cost:,}, Selling Price: Rs. {sell_price:,}, Estimated Profit: Rs. {profit_rs:,} ({margin_pct:.1f}% margin)"

    if st.button("Generate Offer", key="btn_offer"):
        if validate_text(pricing_input, "price ya offer ki details"):
            with st.spinner("Offer tayyar ho rahi hai..."):
                try:
                    out = run_ai("You are a pricing and promotional offer strategist. Create a clear, attractive offer with compelling customer-facing copy while protecting healthy profit margins (never recommend pricing below cost unless explicitly asked).", f"Offer Type: {offer_type}\nDetails: {pricing_input}{margin_ctx}")
                    render_result(out, "One-Click Copy Offer", f"Offer & Price ({offer_type})")
                except Exception as err:
                    st.error(str(err))

with tab6:
    a1, a2, a3 = st.columns([1.4, 1.4, 1])
    a1.button("Sample: Repeat Orders", key="samp_adv_1", on_click=apply_sample, args=("challenge_input_box", SAMPLES["adv"]["Repeat Customers Plan"]))
    a2.button("Sample: Weekday Sales", key="samp_adv_2", on_click=apply_sample, args=("challenge_input_box", SAMPLES["adv"]["Slow Weekday Sales"]))
    a3.button("Clear", key="clr_adv", on_click=clear_keys, args=(["challenge_input_box"],))
    challenge = st.text_area("Business Ka Masla Ya Sawal", key="challenge_input_box", placeholder="Maslan: Is mahine purane customers ko wapas kaise layein?")
    if st.button("Get Advice", key="btn_adv"):
        if validate_text(challenge, "apna sawal ya masla"):
            with st.spinner("Tajziya ho raha hai..."):
                try:
                    out = run_ai("You are a practical small-business advisor. Give realistic, low-budget, step-by-step action items tailored to a small business.", challenge)
                    render_result(out, "One-Click Copy Advice", "Business Advisor")
                except Exception as err:
                    st.error(str(err))

with tab7:
    pk1, pk2, pk3 = st.columns([1.4, 1.4, 1])
    pk1.button("Sample: Hoodie Pack", key="samp_pack_1", on_click=apply_sample, args=("pack_input_box", SAMPLES["pack"]["Winter Hoodie Launch"]))
    pk2.button("Sample: Skincare Pack", key="samp_pack_2", on_click=apply_sample, args=("pack_input_box", SAMPLES["pack"]["Skincare Combo Promo"]))
    pk3.button("Clear", key="clr_pack", on_click=clear_keys, args=(["pack_input_box"],))
    pack_brief = st.text_area("Product, Offer Aur Campaign Goal", key="pack_input_box", placeholder="Maslan: Product, price/offer, aur kahan se orders chahiyein...")
    pack_focus = st.selectbox("Pack Ka Focus", ["Full Launch Pack (WhatsApp + Post + Follow-up)", "Quick Flash Sale Pack", "Repeat Customer Reactivation Pack"])
    if st.button("Generate Campaign Pack", key="btn_pack"):
        if validate_text(pack_brief, "campaign ki details"):
            with st.spinner("Complete campaign pack tayyar ho raha hai..."):
                try:
                    out = run_ai("You are a hands-on small-business growth and copywriting strategist. Produce a structured, ready-to-use pack with clear headings: 1) WhatsApp Message, 2) Social Caption, 3) Quick Follow-Up / Closing Line, keeping copy practical and profit-safe.", f"Focus: {pack_focus}\nBrief: {pack_brief}")
                    render_result(out, "One-Click Copy Campaign Pack", f"Campaign Pack ({pack_focus})")
                except Exception as err:
                    st.error(str(err))

st.divider()
st.subheader(f"🕒 Session Output History ({len(st.session_state.history)})")
if not st.session_state.history:
    st.caption("Abhi is session mein koi output save nahi hua. Kisi bhi tab se message generate karein to yahan aa jayega.")
else:
    col_filter, col_export, col_clear = st.columns([2, 1.3, 1])
    tool_options = ["All Tools"] + sorted({item["tool"] for item in st.session_state.history})
    with col_filter:
        selected_tool = st.selectbox("Filter By Tool", tool_options, key="history_filter")
    filtered_items = [item for item in st.session_state.history if selected_tool == "All Tools" or item["tool"] == selected_tool]
    export_md = build_history_markdown(filtered_items, selected_tool)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    with col_export:
        st.write("")
        st.download_button(label="Export (.md)", data=export_md, file_name=f"businessmind_history_{stamp}.md", mime="text/markdown", key="btn_export_history")
    with col_clear:
        st.write("")
        if st.button("Clear History", key="btn_clear_history"):
            st.session_state.history = []
            st.rerun()
    for idx, item in enumerate(filtered_items):
        with st.expander(f"{item['time']} — {item['tool']} ({item['lang']})", expanded=(idx == 0)):
            st.code(item["text"], language=None)
