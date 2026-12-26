import os
import tempfile
import zipfile
import pandas as pd
import pantab


def read_twbx_data(twbx_path):
  with tempfile.TemporaryDirectory() as tmpdir:
    with zipfile.ZipFile(twbx_path, "r") as z:
      hyper_files = [f for f in z.namelist() if f.endswith(".hyper")]

      if not hyper_files:
        print("Không tìm thấy file .hyper nào trong .twbx")
        return {}

      extracted_path = z.extract(hyper_files[0], tmpdir)
      tables = pantab.frames_from_hyper(extracted_path)
      return tables


# --- Chạy xử lý dữ liệu ---
twbx_file = r"data\CH4_BBOD_What_If_Analysis-Minimum_Wage-Updated_v2.twbx"
data_tables = read_twbx_data(twbx_file)

if ("Extract", "Extract") in data_tables:
  df = data_tables[("Extract", "Extract")]

  # Chuyển riêng cột ngày tháng sang định dạng datetime chuẩn để tránh lỗi
  df["Service Dt"] = pd.to_datetime(df["Service Dt"])

  # Kiểm tra nhanh thông tin dữ liệu
  print(df.info())
  print(df.head())

  # Đảm bảo thư mục 'data' tồn tại và lưu thành file CSV sạch sẽ
  os.makedirs("data", exist_ok=True)
  output_path = os.path.join("data", "wage_data.csv")
  df.to_csv(output_path, index=False)
  print(f"\nĐã lưu thành công {output_path}!")
else:
  print("Không tìm thấy bảng ('Extract', 'Extract') trong dữ liệu.")
