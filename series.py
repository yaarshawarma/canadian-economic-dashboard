"""The official series the dashboard uses, and where each one comes from."""

# Statistics Canada vectors (Web Data Service). name: (vector, table, description)
STATCAN = {
    "real_gdp": (62305752, "36-10-0104-01", "Real GDP, chained 2017 dollars, seasonally adjusted annual rate"),
    "cpi": (41690973, "18-10-0004-01", "Consumer Price Index, all items, not seasonally adjusted"),
    "unemployment": (2062815, "14-10-0287-01", "Unemployment rate, 15 years and over, seasonally adjusted"),
    "new_home_prices": (111955442, "18-10-0205-01", "New housing price index, house and land"),
    "housing_starts": (52300157, "34-10-0158-01", "Housing starts, seasonally adjusted annual rate"),
    "household_debt": (1038036698, "38-10-0238-01", "Household credit market debt to disposable income, seasonally adjusted"),
    "long_bond_yield": (122487, "10-10-0122-01", "Government of Canada marketable bonds, average yield, over 10 years"),
}

# Bank of Canada series (Valet API). name: (series, description)
BANK_OF_CANADA = {
    "bank_rate": ("V122530", "Bank Rate, monthly"),
}
