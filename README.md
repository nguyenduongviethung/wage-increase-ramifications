# Mô phỏng kịch bản tăng lương

Dashboard Streamlit để khám phá tác động của mức lương giờ đề xuất và thâm
niên tối thiểu lên lương nhân viên và chi phí lương hằng năm. Ứng dụng dùng dữ
liệu trong `data/wage_data.csv` với giao diện tương tác được thiết kế riêng.

## Chạy ứng dụng

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Điều chỉnh mức lương giờ, số năm thâm niên tối thiểu và số giờ làm có lương
mỗi năm ở thanh bên. Chi phí lương tăng được ước tính bằng phần tăng lương
theo giờ nhân với số giờ làm mỗi năm; con số này chưa bao gồm phúc lợi, thuế
hoặc tiền làm thêm giờ.