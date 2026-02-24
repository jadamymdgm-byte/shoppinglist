import streamlit as st
import sqlite3
import google.generativeai as genai
from PIL import Image
import json

# --- 1. 設定 & Gemini API準備 ---
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash')
except Exception:
    st.error("⚠️ Gemini APIキーがSecretsに設定されていません。")
    st.stop()

# --- 2. データベース処理 (SQLite) ---
def init_db():
    conn = sqlite3.connect('shopping_list.db', check_same_thread=False)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS items 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, current INTEGER, needed INTEGER)''')
    conn.commit()
    return conn

conn = init_db()

def get_items():
    c = conn.cursor()
    c.execute("SELECT id, name, current, needed FROM items")
    return c.fetchall()

def add_item(name, current, needed):
    c = conn.cursor()
    c.execute("INSERT INTO items (name, current, needed) VALUES (?, ?, ?)", (name, current, needed))
    conn.commit()

def update_item(id, current, needed):
    c = conn.cursor()
    c.execute("UPDATE items SET current = ?, needed = ? WHERE id = ?", (current, needed, id))
    conn.commit()

def delete_item(id):
    c = conn.cursor()
    c.execute("DELETE FROM items WHERE id = ?", (id,))
    conn.commit()

# --- 3. UI設定 & カスタムCSS ---
st.set_page_config(page_title="AI買い物リスト", layout="centered")

st.markdown("""
    <style>
    [data-testid="stVerticalBlock"] > div:nth-child(7) {
        position: sticky;
        top: 3rem;
        background-color: white;
        z-index: 999;
        padding: 10px 0;
        border-bottom: 2px solid #eee;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🛒 AI買い物リスト")

# --- 4. 品物の手動追加 ---
with st.expander("➕ 品物を追加する", expanded=True):
    with st.form("add_form", clear_on_submit=True):
        col_name, col_curr, col_need = st.columns([3, 1, 1])
        with col_name:
            name_input = st.text_input("品名", placeholder="例：バナナ")
        with col_curr:
            curr_input = st.selectbox("在庫", range(16), index=0)
        with col_need:
            need_input = st.selectbox("必要", range(16), index=1)
        
        submit = st.form_submit_button("リストに追加")
        if submit and name_input:
            add_item(name_input, curr_input, need_input)
            st.rerun()

# --- 5. 写真から在庫を追加 ---
with st.expander("📷 写真から在庫を自動追加"):
    img_file = st.camera_input("撮影")
    if not img_file:
        img_file = st.file_uploader("または画像を選択", type=['png', 'jpg', 'jpeg'])
    
    if img_file:
        img = Image.open(img_file)
        if st.button("✨ Geminiで写真を分析", type="primary"):
            with st.spinner("AIが分析中..."):
                try:
                    prompt = "この画像から食品を抽出し、JSON形式でリストアップしてください。形式: [{'item': '品名', 'quantity': 数量}]。日本語で回答してください。"
                    response = model.generate_content([prompt, img], generation_config={"response_mime_type": "application/json"})
                    data = json.loads(response.text)
                    for d in data:
                        add_item(d['item'], d['quantity'], 1)
                    st.success("分析完了！")
                    st.rerun()
                except Exception as e:
                    st.error(f"分析に失敗しました。")

# --- 6. 献立提案 ---
st.divider()
if st.button("🍳 在庫と買い物予定で献立を提案", use_container_width=True):
    items = get_items()
    ingredients = [f"{item[1]}" for item in items if (item[2] > 0 or item[3] > 0)]
    ingredients = list(set(ingredients))
    
    if len(ingredients) < 2:
        st.warning("食材が2種類以上必要です。")
    else:
        with st.spinner("Geminiが提案中..."):
            prompt = f"現在、家に「{', '.join(ingredients)}」があります。これらで作れる料理を3つ提案して。形式は【レシピ名】■材料■作り方で。"
            response = model.generate_content(prompt)
            st.markdown(response.text)

# --- 7. リスト表示 ---
st.divider()
h1, h2, h3, h4 = st.columns([3, 1, 1, 1.5])
h1.markdown("**品名**")
h2.markdown("**在庫**")
h3.markdown("**必要**")
h4.markdown("**操作**")

items = get_items()
for item in items:
    idx, name, curr, need = item
    has_need = need > 0
    bg = "background-color: #fefcbf; border-radius: 8px; padding: 5px; margin-bottom: 5px;" if has_need else ""
    
    st.markdown(f'<div style="{bg}">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([3, 1, 1, 1.5], vertical_alignment="center")
    with c1: st.write(f"**{name}**")
    with c2: 
        new_c = st.selectbox("在庫", range(16), index=curr, key=f"c_{idx}", label_visibility="collapsed")
    with c3:
        new_n = st.selectbox("必要", range(16), index=need, key=f"n_{idx}", label_visibility="collapsed")
    
    if new_c != curr or new_n != need:
        update_item(idx, new_c, new_n)
        st.rerun()
        
    with c4:
        if has_need:
            if st.button("購入", key=f"buy_{idx}", type="primary"):
                update_item(idx, curr + need, 0)
                st.rerun()
        else:
            if st.button("削除", key=f"del_{idx}"):
                delete_item(idx)
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

streamlit
google-generativeai
Pillow
