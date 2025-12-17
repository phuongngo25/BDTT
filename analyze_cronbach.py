import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Cấu hình
INPUT_FILE = 'KetQua_Cleaned.csv'
REPORT_FILE = 'BaoCao_Cronbach.txt'
CHART_FILE = 'BiDo_TuongQuan.png'

# Định nghĩa các nhóm biến theo Project 9
GROUPS = {
    'A_ThanhKhoan': ['A1', 'A2', 'A3'],
    'B_CanDoiVon':  ['B1', 'B2', 'B3'],
    'C_HieuQua':    ['C1', 'C2', 'C3'],
    'D_SinhLoi':    ['D1', 'D2', 'D3']
}

def calculate_cronbach_alpha(df_group):
    """
    Tính Cronbach's Alpha (Standardized)
    Công thức dựa trên phương sai của dữ liệu đã chuẩn hóa.
    """
    # 1. Chuẩn hóa dữ liệu (Z-score)
    # Giúp loại bỏ sự khác biệt về độ lớn (Scale) giữa các biến
    df_std = (df_group - df_group.mean()) / df_group.std()
    
    # 2. Tính toán các tham số
    N = df_group.shape[1] # Số lượng biến (Items)
    if N < 2: return 0.0
    
    # Tổng phương sai của từng biến thành phần (với dữ liệu chuẩn hóa, var luôn xấp xỉ 1)
    sum_var_item = df_std.var(ddof=1).sum()
    
    # Phương sai của tổng điểm
    total_score = df_std.sum(axis=1)
    var_total = total_score.var(ddof=1)
    
    if var_total == 0: return 0.0
    
    # 3. Công thức Cronbach
    alpha = (N / (N - 1)) * (1 - (sum_var_item / var_total))
    return alpha

def get_rating(alpha):
    if alpha >= 0.9: return "Xuất sắc"
    if alpha >= 0.8: return "Tốt"
    if alpha >= 0.7: return "Chấp nhận được"
    if alpha >= 0.6: return "Nghi ngờ (Cần xem xét)"
    return "Kém (Không nhất quán)"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"[ERROR] Không tìm thấy file '{INPUT_FILE}'. Hãy chạy clean_data.py trước.")
        return

    print(f"📊 Đang phân tích Cronbach's Alpha từ: {INPUT_FILE}")
    df = pd.read_csv(INPUT_FILE)
    
    # Mở file báo cáo để ghi kết quả
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write("BÁO CÁO KIỂM ĐỊNH CRONBACH'S ALPHA\n")
        f.write("="*50 + "\n\n")

        # Thiết lập biểu đồ (2 dòng, 2 cột)
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        axes = axes.flatten()
        
        for i, (group_name, cols) in enumerate(GROUPS.items()):
            print(f"\n--- Phân tích nhóm {group_name} ---")
            
            # Lọc các cột tồn tại trong file
            valid_cols = [c for c in cols if c in df.columns]
            
            if len(valid_cols) < 2:
                msg = f"⚠️ Nhóm {group_name}: Không đủ biến để tính.\n"
                print(msg)
                f.write(msg)
                continue
                
            data_group = df[valid_cols]
            
            # Tính Alpha
            alpha = calculate_cronbach_alpha(data_group)
            rating = get_rating(alpha)
            
            # In ra console
            print(f"   -> Biến thành phần: {valid_cols}")
            print(f"   -> Cronbach's Alpha: {alpha:.4f} ({rating})")
            
            # Ghi vào file text
            f.write(f"NHÓM: {group_name}\n")
            f.write(f" - Biến: {', '.join(valid_cols)}\n")
            f.write(f" - Alpha: {alpha:.4f}\n")
            f.write(f" - Đánh giá: {rating}\n")
            
            # Phân tích thêm: Tương quan từng biến với tổng (Item-Total Correlation)
            # Giúp trả lời câu hỏi: "Nếu loại bỏ biến nào thì Alpha sẽ tăng?"
            if alpha < 0.6:
                f.write(" - Gợi ý: Các biến trong nhóm này ít tương quan với nhau.\n")
                f.write("          Có thể cân nhắc tách riêng thay vì gộp chung.\n")

            f.write("-" * 30 + "\n")
            
            # VẼ HEATMAP TƯƠNG QUAN
            # Heatmap giúp nhìn thấy rõ biến nào đang "ngược máu" với các biến còn lại
            corr_matrix = data_group.corr()
            sns.heatmap(corr_matrix, annot=True, cmap='RdBu', vmin=-1, vmax=1, ax=axes[i], fmt=".2f")
            axes[i].set_title(f'{group_name}\nAlpha = {alpha:.3f}', fontsize=14, fontweight='bold')

    # Lưu biểu đồ
    plt.tight_layout()
    plt.savefig(CHART_FILE)
    print("\n" + "="*50)
    print(f"✅ Đã lưu báo cáo dạng văn bản: {REPORT_FILE}")
    print(f"✅ Đã lưu biểu đồ tương quan: {CHART_FILE}")
    print("="*50)

if __name__ == "__main__":
    main()