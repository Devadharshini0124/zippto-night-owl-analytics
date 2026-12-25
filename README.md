# \# 🌙 Zippto Night Owl Analytics

# \### Grocery Delivery Profitability \& Free-Delivery Experiment Analysis

# 

# An end-to-end business analytics project investigating late-night grocery delivery performance, order-level profitability, customer behaviour, and the impact of a free-delivery experiment across four Indian cities.

# 

# \---

# 

# \## 📌 Project Overview

# 

# Zippto Night Owl Analytics evaluates whether late-night grocery deliveries are financially sustainable and whether offering free delivery improves business performance.

# 

# The project combines data cleaning, exploratory data analysis, contribution margin analysis, statistical hypothesis testing, and interactive dashboard development to generate actionable business recommendations.

# 

# \*\*Key focus areas:\*\*

# \- Late-night delivery profitability

# \- City-wise and hour-wise business performance

# \- Customer order behaviour

# \- Free-delivery A/B experiment

# \- Revenue, costs, refunds, and contribution margin

# \- Data-driven business recommendations

# 

# \## 🎯 Business Objectives

# 

# 1\. Identify the most and least profitable late-night delivery periods.

# 2\. Compare profitability across Bengaluru, Mumbai, Gurugram, and Hyderabad.

# 3\. Evaluate the impact of free delivery on customer ordering behaviour.

# 4\. Measure the effect of free delivery on contribution margin.

# 5\. Recommend strategies for improving late-night delivery profitability.

# 

# \## 📊 Dataset Overview

# 

# The analysis uses grocery delivery order data covering four cities and a 16-week period.

# 

# \- Original dataset: approximately 340K order records.

# \- Final cleaned dataset: 335,647 records.

# \- Experiment assignment: 42,000 customers.

# \- Cities: Bengaluru, Mumbai, Gurugram, and Hyderabad.

# \- Analysis period: 28 September – 23 November 2026.

# 

# Data preparation includes duplicate removal, timestamp validation, test-order removal, refund handling, and order-level profitability calculations.

# 

# \## 🧪 Experiment Analysis

# 

# A randomized experiment compared two customer groups:

# 

# | Group | Delivery Fee |

# |---|---:|

# | Control | ₹25 |

# | Free Delivery | ₹0 |

# 

# The experiment evaluates:

# \- Order placement and delivery conversion

# \- Delivered night orders per assigned customer

# \- Average order value

# \- Contribution margin per assigned customer

# \- Statistical significance and confidence intervals

# 

# \## 🔍 Key Findings

# 

# \- Free delivery increased delivered night orders per assigned customer by approximately 0.097 orders.

# \- The increase in delivered conversion was not statistically significant.

# \- Average order value did not show a statistically significant difference.

# \- Contribution margin per assigned customer decreased by approximately ₹19.57 in the free-delivery group.

# \- The increase in order frequency did not compensate for the delivery-fee reduction.

# 

# \*\*Business recommendation:\*\* Avoid a blanket free-delivery rollout. Evaluate targeted offers and profitability before expanding the promotion.

# 

# \## 🛠️ Technology Stack

# 

# \- \*\*Programming:\*\* Python

# \- \*\*Data Analysis:\*\* Pandas, NumPy

# \- \*\*Visualization:\*\* Plotly

# \- \*\*Dashboard:\*\* Streamlit

# \- \*\*Database:\*\* MySQL

# \- \*\*Version Control:\*\* Git and GitHub

# 

# \## 📈 Interactive Dashboard

# 

# The Streamlit dashboard provides:

# 

# \- Business performance KPIs

# \- Revenue and contribution margin overview

# \- City-wise and hour-wise profitability

# \- Free-delivery experiment analysis

# \- Order-level drill-down and filtering

# 

# \### Run the Dashboard Locally

# 

# Clone the repository:

# 

# ```bash

# git clone https://github.com/Devadharshini0124/zippto-night-owl-analytics.git

# cd zippto-night-owl-analytics

# ```

# 

# Create and activate a virtual environment:

# 

# ```bash

# python -m venv .venv

# .venv\\Scripts\\activate

# ```

# 

# Install dependencies:

# 

# ```bash

# pip install -r requirements.txt

# ```

# 

# Launch the dashboard:

# 

# ```bash

# streamlit run dashboard/app.py

# ```

# 

# \## 📁 Project Structure

# 

# ```text

# zippto-night-owl-analytics/

# │

# ├── dashboard/

# │   └── app.py

# │

# ├── data/

# │   ├── raw/

# │   └── processed/

# │

# ├── outputs/

# │

# ├── reports/

# │

# ├── sql/

# │

# ├── src/

# │

# ├── requirements.txt

# └── README.md

# ```

# 

# \## 📄 Project Deliverables

# 

# \- Data cleaning and preprocessing scripts

# \- Order-level profitability analysis

# \- Customer experiment analysis

# \- Statistical testing outputs

# \- Interactive Streamlit dashboard

# \- Final business analysis report

# \- SQL schema and business analysis queries

# 

# \## ⚠️ Methodology \& Limitations

# 

# \- Refund-related margin reversals use an assumption based on the supplied gross-margin rate.

# \- Customer experiment results are evaluated at the assigned-customer level for key outcomes.

# \- Conditional metrics such as average order value are descriptive and should not be interpreted as causal effects.

# \- Fixed-cost allocation and cancellation-related rider costs involve modelling assumptions.

# \- Statistical significance does not automatically imply business profitability.

# 

# \## 👩‍💻 Author

# 

# \*\*Devadharshini G.\*\*

# 

# B.Tech – Artificial Intelligence and Data Science

# 

# GitHub: \[Devadharshini0124](https://github.com/Devadharshini0124)

# 

# LinkedIn: \[Devadharshini G.](https://linkedin.com/in/devadharshini-g-64b8a2344)

# 

# \---

# 

# \*An end-to-end business analytics project focused on turning delivery data into actionable profitability insights.\*

