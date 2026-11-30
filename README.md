# Sales & Weather Correlation Pipeline

A data cleaning and time-aligned analytical pipeline built with **Python**, **Pandas**, **NumPy**, and **SQLite** to merge minute-level sales logs with hourly weather readings (`temperature` and `humidity`) for rolling trend analysis.

---

## Overview
Real-world analytical datasets often come from separate sources with different recording frequencies and quality issues. Sales records can contain extreme entry spikes, while weather logs can have missing timestamps or sensor gaps.

This pipeline handles those challenges by:
1. Removing extreme outliers from sales data using the **IQR** method.
2. Flagging missing weather readings (`is_weather_imputed`) before filling gaps using linear interpolation (`temperature`) and forward fill (`humidity`).
3. Loading the cleaned tables into **SQLite** and performing an as-of timestamp match via a **CTE** so each sale links to the latest prior weather reading.
4. Computing 3-record rolling averages for both sales and temperature using **SQL Window Functions**.

---

## Tech Stack
* **Python** (`pandas`, `numpy`, `sqlite3`)
* **SQL** (`CTE`, correlated latest-timestamp lookup, `AVG() OVER (...)`)
* **Git & GitHub**

---

## How to Run

1. Clone the repository:
   ```bash
   git clone [https://github.com/areej-shelli/Sales-Weather-Correlation-Pipeline.git](https://github.com/areej-shelli/Sales-Weather-Correlation-Pipeline.git)
   cd Sales-Weather-Correlation-Pipeline
