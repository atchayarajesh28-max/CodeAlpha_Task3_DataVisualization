# CodeAlpha Data Analytics Internship — Task 3: Data Visualization

## Project Title
**E-Commerce Sales Data Visualization Dashboard**

## Overview
This project is completed as part of **Task 3 (Data Visualization)** for the **CodeAlpha Data Analytics Internship**. Built with **Python, Streamlit, Pandas, and Plotly**, it transforms the `Sample_Superstore.csv` e-commerce dataset into an interactive dark-themed analytics dashboard with dynamic KPIs, 10 interactive visualizations, calculated business insights, and a downloadable filtered data explorer.

## Key Features
- **Polished Dark Theme:** Configured natively via `.streamlit/config.toml` and `plotly_dark` templates with accessible colors.
- **Data Validation Pipeline:** Inspects all 10,800 raw rows, safely removes 806 appended non-transaction metadata rows, validates required columns, parses dates/numerics, and reports cleaning metrics in the UI.
- **5 Dynamic KPI Cards:** Total Sales, Total Profit (with margin), Total Orders (unique `Order ID` count), Total Quantity Sold, and Average Order Value.
- **10 Interactive Visualizations:**
  1. Monthly Sales Trend (Line chart with peak annotation)
  2. Monthly Profit Trend (Line chart distinguishing profit vs loss months)
  3. Category-wise Sales (Sorted bar chart)
  4. Category-wise Profit (Color-coded bar chart with break-even line)
  5. Sub-Category Performance (Horizontal bar chart with Sales/Profit toggle)
  6. Regional Sales Comparison (Bar chart across West, East, Central, South)
  7. Sales vs Profit (Interactive scatter plot by Category)
  8. Discount vs Profit (Scatter plot with break-even reference line)
  9. Segment-wise Sales (Donut chart across Consumer, Corporate, Home Office)
  10. Sales by Region and Category (Toggleable Grouped Bar Chart and Heatmap)
- **Interactive Sidebar Filters:** Filter by Order Date Range, Region, Product Category, and Customer Segment, with a one-click Reset button.
- **Calculated Business Insights & CSV Export:** Real-time insights computed from active filters and a CSV download button for filtered records.

## Project Structure
```text
CodeAlpha_DataVisualization/
├── .streamlit/
│   └── config.toml                        # Streamlit dark theme configuration
├── screenshots/                           # Folder for dashboard screenshots
├── task3_data_visualization.py            # Complete Streamlit dashboard application
├── Sample_Superstore.csv                    # E-commerce dataset (9,994 valid transactions)
├── requirements.txt                       # Python dependencies
├── Task3_Data_Visualization_Report.pdf    # Formal internship project report
├── Run_Dashboard.bat                      # One-click Windows launcher
└── README.md                              # Project documentation
```

## Installation & Execution

1. **Navigate to the project folder:**
   ```bash
   cd D:\CodeAlpha_DataVisualization
   ```
2. **Install required packages:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the Streamlit dashboard:**
   ```bash
   streamlit run task3_data_visualization.py
   ```
   *(On Windows, you can also double-click `Run_Dashboard.bat`.)*

## Capturing Screenshots
1. Run `streamlit run task3_data_visualization.py` and open `http://localhost:8501` in your browser.
2. Capture full-page or section screenshots (KPIs, Monthly Trends, Category/Sub-Category charts, Scatter plots, and Filtered Data Explorer).
3. Save the PNG images inside the `screenshots/` folder (e.g., `screenshots/01_kpis_and_trends.png`).

## GitHub Submission Instructions
1. Create a public GitHub repository named **`CodeAlpha_DataVisualization`**.
2. Upload `task3_data_visualization.py`, `requirements.txt`, `README.md`, `Task3_Data_Visualization_Report.pdf`, `.streamlit/config.toml`, `screenshots/`, and `Sample_Superstore.csv` (if redistribution is permitted for your coursework).
3. Copy your repository URL (`https://github.com/<your-username>/CodeAlpha_DataVisualization`) and submit it in the official CodeAlpha submission form shared in your WhatsApp group.
