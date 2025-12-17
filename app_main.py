import streamlit as st
import pandas as pd
import json
import matplotlib.pyplot as plt
import numpy as np
import os
import google.generativeai as genai

# --- CẤU HÌNH GIAO DIỆN (Bỏ icon page) ---
st.set_page_config(
    page_title="Project 9 - Financial Risk AI",
    layout="wide"
)

# --- FILE DỮ LIỆU ---
DATA_FILE_OLD = 'KetQua_Cleaned.csv'
DATA_FILE_NEW = 'KetQua_Moi.csv'
KNOWLEDGE_FILE = 'Knowledge_Base.json'

# --- HÀM LOAD DỮ LIỆU ---
@st.cache_data
def load_resources():
    if not os.path.exists(KNOWLEDGE_FILE):
        return None, None
    
    with open(KNOWLEDGE_FILE, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    df_list = []
    if os.path.exists(DATA_FILE_OLD):
        df_list.append(pd.read_csv(DATA_FILE_OLD))
    if os.path.exists(DATA_FILE_NEW):
        df_list.append(pd.read_csv(DATA_FILE_NEW))
    
    if not df_list:
        return None, kb

    df_final = pd.concat(df_list, ignore_index=True)
    return df_final, kb

# --- HÀM CHẤM ĐIỂM (Đã bỏ icon trong text) ---
def score_company(ticker, df, kb):
    company_data = df[df['Ticker'] == ticker]
    if company_data.empty:
        return None

    row = company_data.iloc[0]
    rules = kb['rules']
    
    score_details = []
    total_score = 0
    weaknesses = []
    strengths = []
    
    for var_name, rule in rules.items():
        val = float(row.get(var_name, 0))
        direction = rule['direction']
        t_risk = rule['threshold_risk']
        t_good = rule['threshold_good']
        
        point = 0
        status = "TRUNG BINH"
        
        if direction == 1: # Càng cao càng tốt
            if val < t_risk:
                point = -1
                status = "RUI RO"
                weaknesses.append(f"{rule['name']} ({var_name}) thap: {val:.2f} < {t_risk:.2f}")
            elif val > t_good:
                point = 1
                status = "TOT"
                strengths.append(f"{rule['name']} ({var_name}) tot: {val:.2f} > {t_good:.2f}")
        
        else: # Càng thấp càng tốt
            if val > t_risk:
                point = -1
                status = "RUI RO"
                weaknesses.append(f"{rule['name']} ({var_name}) cao: {val:.2f} > {t_risk:.2f}")
            elif val < t_good:
                point = 1
                status = "TOT"
                strengths.append(f"{rule['name']} ({var_name}) an toan: {val:.2f} < {t_good:.2f}")

        score_details.append({
            "Chi so": var_name,
            "Ten": rule['name'],
            "Gia tri": round(val, 4),
            "Nguong Rui ro": t_risk,
            "Nguong Tot": t_good,
            "Diem": point,
            "Trang thai": status
        })
        total_score += point

    return {
        "ticker": ticker,
        "total_score": total_score,
        "details": pd.DataFrame(score_details),
        "weaknesses": weaknesses,
        "strengths": strengths
    }

# --- HÀM PHÂN LOẠI (Chỉ trả về Text và Màu, bỏ Icon) ---
def classify_risk(score):
    if score >= 5: return "AN TOAN (TOT)", "success"
    if score <= -5: return "RUI RO CAO (CANH BAO)", "error"
    return "TRUNG BINH (THEO DOI)", "warning"

def draw_radar_chart(result):
    df_details = result['details']
    
    def get_group_score(prefix):
        return df_details[df_details['Chi so'].str.startswith(prefix)]['Diem'].sum()

    groups = {
        'Thanh Khoan (A)': get_group_score('A'),
        'Can Doi Von (B)': get_group_score('B'),
        'Hieu Qua (C)':    get_group_score('C'),
        'Sinh Loi (D)':    get_group_score('D')
    }
    
    labels = list(groups.keys())
    values = list(groups.values())
    values += values[:1]
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    ax.fill(angles, values, color='#1f77b4', alpha=0.25)
    ax.plot(angles, values, color='#1f77b4', linewidth=2)
    ax.set_yticklabels([])
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=10, fontweight='bold')
    plt.title(f"Radar Chart: {result['ticker']}", y=1.1)
    
    return fig

def call_llm_analysis(result, classification, api_key):
    prompt = f"""
    [VAI TRO]: Ban la chuyen gia phan tich rui ro tai chinh (Senior Risk Analyst).
    [NHIEM VU]: Phan tich ma co phieu {result['ticker']}.
    
    [DU LIEU]:
    - Tong diem tin dung: {result['total_score']} (Thang tu -12 den +12)
    - Xep loai he thong: {classification}
    
    [DIEM MANH]:
    {chr(10).join(['- ' + s for s in result['strengths']])}
    
    [DIEM YEU]:
    {chr(10).join(['- ' + w for w in result['weaknesses']])}
    
    [YEU CAU]:
    1. Tong quan ve doanh nghiep (1 cau).
    2. Tom tat nhanh tinh hinh tai chinh (2 cau).
    3. Phan tich sau cac rui ro chinh.
    4. Dua ra 3 khuyen nghi hanh dong.
    5. Giong van chuyen nghiep, khach quan. Tieng Viet.
    6. Chi can la 1 ban bao cao tai chinh và khuyen nghi, khong can phai kinh gui lanh dao hay ki ten
    """
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"[ERROR] Loi goi AI: {str(e)}"

# --- GIAO DIỆN CHÍNH ---
def main():
    st.title("Project 9: He thong Du bao Suc khoe Tai chinh")
    st.markdown("---")

    with st.sidebar:
        st.header("Cau hinh")
        api_key = st.text_input("Google API Key:", type="password")
        
        st.header("Phan tich")
        df, kb = load_resources()
        
        if df is not None:
            all_tickers = sorted(df['Ticker'].unique())
            st.info(f"Da tai du lieu cua {len(all_tickers)} doanh nghiep.")
            ticker = st.selectbox("Chon Doanh nghiep:", all_tickers)
            
            analyze_btn = st.button("Phan tich ngay", type="primary")
        else:
            st.error("Chua tim thay file du lieu (KetQua_Cleaned.csv hoac KetQua_Moi.csv)!")
            return

    if analyze_btn:
        result = score_company(ticker, df, kb)
        
        if result:
            # FIX LỖI: Hàm này giờ chỉ trả về 2 giá trị
            classification, status_color = classify_risk(result['total_score'])
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Tong diem Tin dung", f"{result['total_score']}/12")
            with col2:
                st.metric("Xep loai Rui ro", classification)
            with col3:
                st.metric("Ma co phieu", ticker)

            if status_color == "success": st.success(f"Ket luan: {classification}")
            elif status_color == "error": st.error(f"Ket luan: {classification}")
            else: st.warning(f"Ket luan: {classification}")

            st.markdown("---")

            c1, c2 = st.columns([1, 1])
            with c1:
                st.subheader("Bieu do Radar")
                fig = draw_radar_chart(result)
                st.pyplot(fig)
            
            with c2:
                st.subheader("Bang diem chi tiet")
                st.dataframe(result['details'], hide_index=True, use_container_width=True)

            st.markdown("---")
            st.subheader("Tro ly AI Phan tich & Khuyen nghi")
            
            if api_key:
                with st.spinner("AI dang phan tich..."):
                    ai_analysis = call_llm_analysis(result, classification, api_key)
                    st.markdown(ai_analysis)
            else:
                st.info("Nhap Google API Key de xem phan tich chi tiet.")
                
                c3, c4 = st.columns(2)
                with c3:
                    st.write("**Diem manh:**")
                    for s in result['strengths']: st.write(f"- {s}")
                with c4:
                    st.write("**Diem yeu:**")
                    for w in result['weaknesses']: st.write(f"- {w}")

if __name__ == "__main__":
    main()