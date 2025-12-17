import pandas as pd
import numpy as np
import os
import warnings

# Tắt cảnh báo
warnings.simplefilter(action='ignore', category=UserWarning)
warnings.simplefilter(action='ignore', category=FutureWarning)

INPUT_FILE = 'DuLieu_BCTC_DaDang.xlsx'
OUTPUT_FILE = 'KetQua_ChiSo_TaiChinh.csv'
TARGET_YEAR = 2023

def clean_column_name(col_name):
    """Làm sạch tên cột"""
    col = str(col_name).lower().strip()
    col = col.replace('(đồng)', '').replace(',', '').strip()
    if col in ['năm', 'year', 'kỳ báo cáo', 'fiscal year']: return 'year'
    return col

def get_safe_value(row, keywords):
    """Lấy giá trị an toàn, ưu tiên khớp từ khóa"""
    target_col = None
    for col in row.index:
        for key in keywords:
            if key in col:
                target_col = col
                break
        if target_col: break
    
    if target_col:
        try:
            val = row[target_col]
            if isinstance(val, (np.ndarray, list)): val = val[0]
            elif isinstance(val, pd.Series): val = val.iloc[0]
            return float(val) if not pd.isna(val) else 0.0
        except:
            return 0.0
    return 0.0

def calculate_ratios(ticker, df_bs, df_is):
    try:
        # --- BƯỚC 1: TIỀN XỬ LÝ ---
        df_bs.columns = [clean_column_name(c) for c in df_bs.columns]
        df_is.columns = [clean_column_name(c) for c in df_is.columns]

        # Đảm bảo cột year
        if 'year' not in df_bs.columns: df_bs.rename(columns={df_bs.columns[2]: 'year'}, inplace=True)
        if 'year' not in df_is.columns: df_is.rename(columns={df_is.columns[2]: 'year'}, inplace=True)

        # Xóa cột trùng & dòng trùng
        df_bs = df_bs.loc[:, ~df_bs.columns.duplicated()]
        df_is = df_is.loc[:, ~df_is.columns.duplicated()]
        
        # Merge
        df = pd.merge(df_bs, df_is, on='year', how='inner', suffixes=('_bs', '_is'))
        df = df.drop_duplicates(subset=['year'], keep='last')
        df = df.sort_values(by='year')

        # --- BƯỚC 2: LẤY DỮ LIỆU (FIX DẤU ÂM) ---
        try:
            curr_series = df[df['year'] == TARGET_YEAR].iloc[0]
        except IndexError:
            return None
            
        prev_series = None
        if not df[df['year'] == TARGET_YEAR - 1].empty:
            prev_series = df[df['year'] == TARGET_YEAR - 1].iloc[0]

        # >> BS (Tài sản thường là số dương, không cần abs)
        short_asset = get_safe_value(curr_series, ['tài sản ngắn hạn'])
        short_debt  = get_safe_value(curr_series, ['nợ ngắn hạn'])
        inventory   = get_safe_value(curr_series, ['hàng tồn kho'])
        cash        = get_safe_value(curr_series, ['tiền và tương đương tiền'])
        total_asset = get_safe_value(curr_series, ['tổng cộng tài sản', 'tổng tài sản', 'asset'])
        total_debt  = get_safe_value(curr_series, ['nợ phải trả'])
        equity      = get_safe_value(curr_series, ['vốn chủ sở hữu'])
        short_recv  = get_safe_value(curr_series, ['phải thu ngắn hạn', 'các khoản phải thu ngắn hạn'])
        net_fixed_asset = get_safe_value(curr_series, ['tài sản cố định'])

        # >> IS (Lưu ý: Doanh thu, Chi phí thường trái dấu trong dữ liệu thô)
        # Chúng ta dùng abs() để lấy độ lớn tuyệt đối cho tính toán tỷ số
        revenue     = abs(get_safe_value(curr_series, ['doanh thu thuần', 'doanh thu bán hàng']))
        cogs        = abs(get_safe_value(curr_series, ['giá vốn hàng bán']))
        
        # Lợi nhuận trước thuế (Mở rộng từ khóa tìm kiếm)
        # Tìm cột chứa 'trước thuế' nhưng KHÔNG chứa 'thu nhập doanh nghiệp' (để tránh lấy nhầm thuế TNDN)
        profit_tax_col = None
        for col in curr_series.index:
            if 'trước thuế' in col and 'thuế thu nhập' not in col:
                profit_tax_col = col
                break
        
        if profit_tax_col:
             profit_tax = float(curr_series[profit_tax_col])
        else:
             # Fallback
             profit_tax = get_safe_value(curr_series, ['lợi nhuận kế toán trước thuế', 'tổng lợi nhuận trước thuế'])

        profit_after  = get_safe_value(curr_series, ['lợi nhuận sau thuế', 'lợi nhuận kế toán sau thuế'])
        
        # Lãi vay (Lấy trị tuyệt đối vì lãi vay hay ghi âm)
        interest = abs(get_safe_value(curr_series, ['chi phí lãi vay', 'lãi vay']))
        if interest == 0: interest = abs(get_safe_value(curr_series, ['chi phí tài chính']))

        # TÍNH EBIT CHUẨN: EBIT = LNTT + Lãi vay
        # Logic: Nếu LNTT là 100, Lãi vay là 20. EBIT phải là 120 (tiền làm ra trước khi trả lãi).
        ebit = profit_tax + interest

        # --- BƯỚC 3: TÍNH BÌNH QUÂN ---
        def get_avg(curr_val, keywords, is_absolute=False):
            if prev_series is not None:
                prev_val = get_safe_value(prev_series, keywords)
                if is_absolute: prev_val = abs(prev_val)
                return (curr_val + prev_val) / 2
            return curr_val

        avg_inv = get_avg(inventory, ['hàng tồn kho'])
        avg_recv = get_avg(short_recv, ['phải thu ngắn hạn'])
        avg_fixed = get_avg(net_fixed_asset, ['tài sản cố định'])
        avg_asset = get_avg(total_asset, ['tổng cộng tài sản', 'tổng tài sản'])
        avg_rev = get_avg(revenue, ['doanh thu thuần', 'doanh thu bán hàng'], is_absolute=True)

        # --- BƯỚC 4: TÍNH CHỈ SỐ ---
        ratios = {'Ticker': ticker}
        def safe_div(n, d): return n / d if d != 0 else 0.0

        # A. Thanh khoản
        ratios['A1'] = safe_div(short_asset, short_debt)
        ratios['A2'] = safe_div(short_asset - inventory, short_debt)
        ratios['A3'] = safe_div(cash, short_debt)

        # B. Cân đối vốn
        ratios['B1'] = safe_div(total_debt, total_asset)
        ratios['B2'] = safe_div(total_debt, equity)
        ratios['B3'] = safe_div(ebit, interest) 

        # C. Hiệu quả
        ratios['C1'] = safe_div(cogs, avg_inv) # Đã dùng abs(cogs) -> C1 sẽ dương
        ratios['C2'] = safe_div(avg_recv, avg_rev)
        ratios['C3'] = safe_div(revenue, avg_fixed)

        # D. Sinh lợi
        ratios['D1'] = safe_div(profit_after, revenue)
        ratios['D2'] = safe_div(ebit, avg_asset)
        ratios['D3'] = safe_div(profit_after, avg_asset)

        return ratios

    except Exception as e:
        # print(f"[ERROR] {ticker}: {e}") # Bỏ comment để debug nếu cần
        return None

def main():
    if not os.path.exists(INPUT_FILE):
        print("Không tìm thấy file input.")
        return

    print(f"🚀 Bắt đầu tính toán (Fix dấu & Logic) cho năm {TARGET_YEAR}...")
    xls = pd.ExcelFile(INPUT_FILE)
    
    sheet_names = xls.sheet_names
    tickers = list(set([name.split('_')[0] for name in sheet_names if '_' in name]))
    
    results = []
    for ticker in tickers:
        try:
            df_bs = pd.read_excel(xls, sheet_name=f'{ticker}_BS')
            df_is = pd.read_excel(xls, sheet_name=f'{ticker}_IS')
            row = calculate_ratios(ticker, df_bs, df_is)
            if row: results.append(row)
        except: pass

    if results:
        final_df = pd.DataFrame(results)
        cols = ['Ticker'] + sorted([c for c in final_df.columns if c != 'Ticker'])
        final_df = final_df[cols]
        final_df.to_csv(OUTPUT_FILE, index=False)
        print("-" * 30)
        print(f"🎉 HOÀN TẤT! File: {OUTPUT_FILE}")
        print(final_df.head())
    else:
        print("⚠️ Không tính được dữ liệu nào.")

if __name__ == "__main__":
    main()