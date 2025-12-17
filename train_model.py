import pandas as pd
import numpy as np
import json
import os

# Cấu hình
INPUT_FILE = 'KetQua_Cleaned.csv'
KNOWLEDGE_FILE = 'Knowledge_Base.json'

# --- CẤU HÌNH LUẬT SUY LUẬN (QUAN TRỌNG) ---
# Dựa trên lý thuyết tài chính và kết quả Cronbach:
# 1: Càng cao càng tốt (Higher is Better)
# -1: Càng thấp càng tốt (Lower is Better)

VARIABLE_CONFIG = {
    # Nhóm A (Alpha tốt): Các chỉ số thanh khoản càng cao càng an toàn
    'A1': {'dir': 1, 'name': 'Thanh toán hiện thời'},
    'A2': {'dir': 1, 'name': 'Thanh toán nhanh'},
    'A3': {'dir': 1, 'name': 'Thanh toán tức thời'},
    
    # Nhóm B (Alpha kém -> Đánh giá độc lập)
    'B1': {'dir': -1, 'name': 'Tỷ số Nợ/Tài sản'},    # Nợ càng ít càng tốt
    'B2': {'dir': -1, 'name': 'Nợ/Vốn chủ sở hữu'},   # Đòn bẩy thấp càng an toàn
    'B3': {'dir': 1,  'name': 'Khả năng trả lãi (TIE)'}, # Khả năng trả lãi cao là tốt
    
    # Nhóm C (Alpha kém -> Đánh giá độc lập)
    'C1': {'dir': 1,  'name': 'Vòng quay tồn kho'},    # Quay càng nhanh càng tốt
    'C2': {'dir': -1, 'name': 'Tỷ số Phải thu/Doanh thu'}, # Càng thấp càng tốt (Thu tiền nhanh)
    'C3': {'dir': 1,  'name': 'Vòng quay TSCĐ'},       # Hiệu quả sử dụng tài sản cao là tốt
    
    # Nhóm D (Alpha tốt): Sinh lời càng cao càng tốt
    'D1': {'dir': 1,  'name': 'ROS (Lợi nhuận/Doanh thu)'},
    'D2': {'dir': 1,  'name': 'Sinh lời cơ bản (BEP)'},
    'D3': {'dir': 1,  'name': 'ROA (Lợi nhuận/Tài sản)'}
}

def train_scoring_model():
    if not os.path.exists(INPUT_FILE):
        print(f"[ERROR] Không tìm thấy {INPUT_FILE}")
        return

    print("🧠 Đang xây dựng 'Bộ não' đánh giá rủi ro từ 30 doanh nghiệp...")
    df = pd.read_csv(INPUT_FILE)
    
    # Khởi tạo cấu trúc tri thức
    knowledge_base = {
        "meta": {
            "source": "Project 9 - Financial Risk Analysis",
            "benchmark_size": len(df),
            "method": "Quartile Scoring (Q1-Q3)"
        },
        "rules": {}
    }
    
    # Tính toán thống kê mô tả
    stats = df.describe()
    
    print("-" * 50)
    print(f"{'Biến':<5} | {'Xu hướng':<20} | {'Ngưỡng Rủi ro':<15} | {'Ngưỡng Tốt':<15}")
    print("-" * 50)

    for col, config in VARIABLE_CONFIG.items():
        if col not in df.columns:
            print(f"[WARNING] Không tìm thấy biến {col} trong dữ liệu")
            continue
            
        # Lấy các ngưỡng phân vị từ thị trường
        # Q1 (25%): Mức thấp của thị trường
        # Q3 (75%): Mức cao của thị trường
        val_q1 = stats.at['25%', col]
        val_q3 = stats.at['75%', col]
        
        direction = config['dir']
        
        # LOGIC XÁC ĐỊNH NGƯỠNG (Dựa trên hướng tốt/xấu)
        rule = {
            "name": config['name'],
            "direction": direction,
            "weight": 1.0 # Mặc định trọng số là 1 (có thể chỉnh nếu muốn ưu tiên nhóm A, D)
        }

        if direction == 1: # Càng CAO càng tốt (A, C1, C3, D)
            # Dưới Q1 là Kém (Rủi ro)
            # Trên Q3 là Tốt (An toàn)
            rule["threshold_risk"] = float(val_q1) # Dưới mức này là xấu
            rule["threshold_good"] = float(val_q3) # Trên mức này là tốt
            trend_str = "Càng Cao Càng Tốt"
            risk_val = f"< {val_q1:.2f}"
            good_val = f"> {val_q3:.2f}"
            
        else: # Càng THẤP càng tốt (B1, B2, C2)
            # Dưới Q1 là Tốt (An toàn - vì Nợ ít)
            # Trên Q3 là Kém (Rủi ro - vì Nợ nhiều)
            rule["threshold_good"] = float(val_q1) # Dưới mức này là tốt
            rule["threshold_risk"] = float(val_q3) # Trên mức này là xấu
            trend_str = "Càng Thấp Càng Tốt"
            risk_val = f"> {val_q3:.2f}"
            good_val = f"< {val_q1:.2f}"

        # Lưu luật vào Knowledge Base
        knowledge_base["rules"][col] = rule
        
        print(f"{col:<5} | {trend_str:<20} | {risk_val:<15} | {good_val:<15}")

    # Lưu file JSON
    with open(KNOWLEDGE_FILE, 'w', encoding='utf-8') as f:
        json.dump(knowledge_base, f, indent=4, ensure_ascii=False)
        
    print("-" * 50)
    print(f"✅ Đã lưu Tri thức hệ thống tại: {KNOWLEDGE_FILE}")
    print("👉 Bước tiếp theo: Dùng file JSON này để chấm điểm cho 1 công ty cụ thể.")

if __name__ == "__main__":
    train_scoring_model()