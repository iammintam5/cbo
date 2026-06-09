# Cost-Based Optimizer for Distributed Social Media Data

## Giới thiệu

Dự án mô phỏng **Cost-Based Optimizer (CBO)** trong hệ cơ sở dữ liệu phân tán. Hệ thống đánh giá nhiều kế hoạch thực thi truy vấn và lựa chọn phương án tối ưu dựa trên mô hình chi phí.

---

## Yêu cầu

- Python 3.10 trở lên

Kiểm tra phiên bản Python:

```bash
python --version
```

## Cấu trúc dự án

```text
src/
├── main.py
├── metadata.py
├── cost_model.py
├── plans.py
├── optimizer.py
└── simulator.py
```

## Cách chạy chương trình

Từ thư mục gốc của dự án:

```bash
python src/main.py
```

Chương trình sẽ:

- Hiển thị metadata của hệ thống
- Sinh các execution plans
- Tính toán chi phí cho từng plan
- Lựa chọn kế hoạch tối ưu
- So sánh Total Cost và Response Time

## Truy vấn mô phỏng

```sql
SELECT *
FROM Users U
JOIN Posts P
ON U.user_id = P.user_id
WHERE U.country = 'VN';
```

## Thay đổi tham số thử nghiệm

Mở file:

```text
src/main.py
```

Điều chỉnh giá trị:

```python
SELECTIVITY = 0.10
```

Ví dụ:

```python
SELECTIVITY = 0.10
SELECTIVITY = 0.50
SELECTIVITY = 0.90
```

Sau đó chạy lại chương trình để quan sát sự thay đổi trong việc lựa chọn execution plan.

## Kết quả đầu ra

Chương trình sẽ hiển thị:

```text
Best Plan by Total Cost
Best Plan by Response Time
```

Ví dụ:

```text
Best Plan by Total Cost    : Semi Join
Best Plan by Response Time : Parallel Semi Join
```

