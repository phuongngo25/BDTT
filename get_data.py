from vnstock import Vnstock
import pandas as pd
import time
import warnings

# 1. Tắt các cảnh báo "rác" của Pandas để console sạch sẽ
warnings.simplefilter(action='ignore', category=FutureWarning)

# 2. Danh sách 30 mã đa dạng (Blue-chip ít, Mid-cap nhiều, Có cả mã Rủi ro)
tickers = [
    # -- Nhóm Ổn định / Tăng trưởng --
    'DGW', 'VHC', 'HAH', 'SZC', 'PC1', 'DBC', 'ANV', 'VCS', 'GIL', 'NT2',
    'REE', 'GMD', 'FPT', 'PNJ', # Giữ lại vài blue-chip làm chuẩn so sánh
    
    # -- Nhóm Trung bình / Nhỏ --
    'VTO', 'TCL', 'BTT', 'VIP', 'ASP', 'ABS', 'DAG',
    
    # -- Nhóm Có vấn đề tài chính / Rủi ro cao (Để test thuật toán cảnh báo) --
    'HBC', 'TTF', 'HAG', 'POM', 'HVN', 'QCG', 'ITA', 'LDG', 'SJD'
]

writer = pd.ExcelWriter('DuLieu_BCTC_DaDang.xlsx', engine='xlsxwriter')
vn = Vnstock()

print(f"Bắt đầu tải dữ liệu cho {len(tickers)} doanh nghiệp...")
print("-" * 50)

for symbol in tickers:
    try:
        print(f"⏳ Đang tải {symbol}...", end=" ")
        
        # Tạo object stock
        stock = vn.stock(symbol=symbol, source='VCI')
        
        # Lấy dữ liệu (Thử lấy Balance Sheet trước)
        df_bs = stock.finance.balance_sheet(period='year', lang='vi')
        df_is = stock.finance.income_statement(period='year', lang='vi')
        
        # Ghi vào Excel
        if df_bs is not None:
            df_bs.to_excel(writer, sheet_name=f'{symbol}_BS')
        if df_is is not None:
            df_is.to_excel(writer, sheet_name=f'{symbol}_IS')
            
        print("✅ OK")
        
        # QUAN TRỌNG: Tăng thời gian nghỉ lên 10 giây để không bị chặn IP
        time.sleep(10) 
        
    except Exception as e:
        print(f"\n❌ Lỗi tải {symbol}: {e}")
        # Nếu lỗi quá nặng, nghỉ lâu hơn chút (30s) rồi chạy tiếp
        time.sleep(30)

writer.close()
print("-" * 50)
print("🎉 Hoàn tất! File đã lưu: DuLieu_BCTC_DaDang.xlsx")
