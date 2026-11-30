import pandas as pd
import numpy as np
import sqlite3

# ==============================================================================
# المرحلة 1: توليد البيانات الخام (تحتوي على قيم شاذة وفراغات)
# ==============================================================================
# 1. جدول المبيعات (مسجل بالدقيقة، يحتوي على قيمة شاذة 50000)
raw_sales = pd.DataFrame({
    'timestamp': [
        '2026-06-01 09:15:00',
        '2026-06-01 10:10:00',
        '2026-06-01 10:45:00',
        '2026-06-01 11:20:00',
        '2026-06-01 12:05:00',
        '2026-06-01 12:50:00'
    ],
    'sales_amount': [120.0, 150.0, 50000.0, 180.0, 210.0, 195.0]
})

# 2. جدول الرصد الجوي (مسجل كل ساعة، يحتوي على قيم مفقودة NaN)
raw_weather = pd.DataFrame({
    'timestamp': [
        '2026-06-01 09:00:00',
        '2026-06-01 10:00:00',
        '2026-06-01 11:00:00',
        '2026-06-01 12:00:00'
    ],
    'temperature': [26.0, np.nan, 31.0, 34.0],
    'humidity': [65.0, 60.0, np.nan, 48.0]
})

# ==============================================================================
# المرحلة 2: التنظيف والتطهير (Data Cleaning & Imputation)
# ==============================================================================
# أ) تنظيف المبيعات: إزالة القيم الشاذة عبر IQR
Q1 = raw_sales['sales_amount'].quantile(0.25)
Q3 = raw_sales['sales_amount'].quantile(0.75)
IQR = Q3 - Q1
lower_bound = Q1 - 1.5 * IQR
upper_bound = Q3 + 1.5 * IQR

clean_sales = raw_sales[
    (raw_sales['sales_amount'] >= lower_bound) & 
    (raw_sales['sales_amount'] <= upper_bound)
].copy()

# توحيد صيغة التاريخ كـ ISO String لضمان دقة الترتيب في SQLite
clean_sales['timestamp'] = pd.to_datetime(clean_sales['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')

# ب) تنظيف الطقس: توثيق الفراغات (Flagging) ثم تعويضها بذكاء زمني
clean_weather = raw_weather.copy()
clean_weather['timestamp'] = pd.to_datetime(clean_weather['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
clean_weather['is_weather_imputed'] = (clean_weather['temperature'].isna() | clean_weather['humidity'].isna()).astype(int)

# تعويض الحرارة بالاستيفاء الخطي، والرطوبة بالسحب الأمامي
clean_weather['temperature'] = clean_weather['temperature'].interpolate(method='linear')
clean_weather['humidity'] = clean_weather['humidity'].ffill()

# ==============================================================================
# المرحلة 3: التخزين في SQLite والربط الزمني + النوافذ المتحركة عبر SQL
# ==============================================================================
conn = sqlite3.connect(":memory:")
clean_sales.to_sql('clean_sales', conn, if_exists='replace', index=False)
clean_weather.to_sql('clean_weather', conn, if_exists='replace', index=False)

# استخدام CTE للربط الزمني (As-Of Join) ثم تطبيق Rolling Window على النتيجة المدمجة
pipeline_query = """
WITH merged_data AS (
    SELECT 
        s.timestamp AS sale_time,
        s.sales_amount,
        (
            SELECT w.temperature 
            FROM clean_weather w 
            WHERE w.timestamp <= s.timestamp 
            ORDER BY w.timestamp DESC LIMIT 1
        ) AS temp_at_sale,
        (
            SELECT w.humidity 
            FROM clean_weather w 
            WHERE w.timestamp <= s.timestamp 
            ORDER BY w.timestamp DESC LIMIT 1
        ) AS humidity_at_sale,
        (
            SELECT w.is_weather_imputed 
            FROM clean_weather w 
            WHERE w.timestamp <= s.timestamp 
            ORDER BY w.timestamp DESC LIMIT 1
        ) AS is_weather_imputed
    FROM clean_sales s
)
SELECT 
    sale_time,
    sales_amount,
    temp_at_sale,
    humidity_at_sale,
    is_weather_imputed,
    -- حساب المتوسط المتحرك لآخر 3 عمليات بيع
    ROUND(AVG(sales_amount) OVER (
        ORDER BY sale_time 
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_avg_sales_3,
    -- حساب المتوسط المتحرك لدرجة الحرارة المرافقة لآخر 3 عمليات
    ROUND(AVG(temp_at_sale) OVER (
        ORDER BY sale_time 
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_avg_temp_3
FROM merged_data
ORDER BY sale_time;
"""

df_final = pd.read_sql_query(pipeline_query, conn)
print("--- النتيجة النهائية لخط معالجة البيانات المتكامل ---")
print(df_final.to_string(index=False))

conn.close()
