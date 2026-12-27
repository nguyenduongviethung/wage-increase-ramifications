# Mô phỏng kịch bản tăng lương

Dashboard Streamlit để khám phá tác động của mức lương giờ đề xuất và thâm
niên tối thiểu lên lương nhân viên và chi phí lương hằng năm. Ứng dụng dùng dữ
liệu trong `data/wage_data.csv` với giao diện tương tác được thiết kế riêng.

## Chạy ứng dụng

Tạo và kích hoạt môi trường Conda `wir`, sau đó cài đặt các thư viện cần thiết
và chạy ứng dụng:

```powershell
conda create -n wir python=3.12 -y
conda activate wir
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Điều chỉnh mức lương giờ, số năm thâm niên tối thiểu và số giờ làm có lương
mỗi năm ở thanh bên. Chi phí lương tăng được ước tính bằng phần tăng lương
theo giờ nhân với số giờ làm mỗi năm; con số này chưa bao gồm phúc lợi, thuế
hoặc tiền làm thêm giờ.

Chọn một phòng ban ở bộ lọc để so sánh tỷ lệ nhân viên được tăng lương với
toàn công ty. Các biểu đồ nhân viên và phân phối lương tiếp tục hiển thị toàn
bộ dữ liệu, dùng màu đậm cho phòng ban được chọn và màu nhạt cho các phòng ban
còn lại. KPI chi phí và số nhân viên được tăng lương hiển thị số liệu của
phòng ban đang chọn.