"""The official series the dashboard uses, and where each one comes from."""

# Statistics Canada vectors (Web Data Service). name: (vector, table, description)
STATCAN = {
    "real_gdp": (62305752, "36-10-0104-01", "Real GDP, chained 2017 dollars, seasonally adjusted annual rate"),
    "cpi": (41690973, "18-10-0004-01", "Consumer Price Index, all items, not seasonally adjusted"),
    "unemployment": (2062815, "14-10-0287-01", "Unemployment rate, 15 years and over, seasonally adjusted"),
    "new_home_prices": (111955442, "18-10-0205-01", "New housing price index, house and land"),
    "household_debt": (1038036698, "38-10-0238-01", "Household credit market debt to disposable income, seasonally adjusted"),
    "gini": (96439638, "11-10-0134-01", "Gini coefficient of adjusted after-tax income"),
    "hourly_wage": (2196615, "14-10-0064-01", "Average hourly wage, all employees"),
}

# Bank of Canada series (Valet API). name: (series, description)
BANK_OF_CANADA = {
    "bank_rate": ("V122530", "Bank Rate, monthly"),
}

# Federal debt (accumulated deficit, % of GDP) is copied from the Department of Finance
# Fiscal Reference Tables, November 2026, Table 2. Each value is for the fiscal year ending March 31.
FEDERAL_DEBT_CSV = "data/federal_debt.csv"
