"""Who governed, what they did, and who won each election. Every fact has a source."""

from dataclasses import dataclass, field

WIKI = "https://en.wikipedia.org/wiki/"
L, C = "Liberal", "Conservative"


@dataclass
class Term:
    name: str
    short: str
    party: str
    start: str  # first day in office; the term ends when the next one starts
    policies: list = field(default_factory=list)  # (what happened, source page)


# Conservative includes the Progressive Conservatives, who governed until 1993.
TERMS = [
    Term("Pierre Trudeau, first time", "P. Trudeau", L, "1968-04-20", [
        ("Limited wage and price increases to fight inflation, 1975", "Anti-Inflation_Act"),
        ("Created Petro-Canada as a public oil company, 1975", "Petro-Canada")]),
    Term("Joe Clark", "Clark", C, "1979-06-04", [
        ("Proposed a gas tax. Parliament voted down the budget and the government fell, 1979", "Joe_Clark")]),
    Term("Pierre Trudeau, second time", "P. Trudeau", L, "1980-03-03", [
        ("Brought in the National Energy Program, 1980", "National_Energy_Program"),
        ("Passed the Canada Health Act, 1984", "Canada_Health_Act")]),
    Term("John Turner", "Turner", L, "1984-06-30", [
        ("Called an election nine days after taking office, 1984", "John_Turner")]),
    Term("Brian Mulroney", "Mulroney", C, "1984-09-17", [
        ("Signed free trade with the United States, 1988", "Canada–United_States_Free_Trade_Agreement"),
        ("Introduced the GST at 7%, 1991", "Goods_and_services_tax_(Canada)")]),
    Term("Kim Campbell", "Campbell", C, "1993-06-25", [
        ("Governed for about four months before losing the 1993 election", "1993_Canadian_federal_election")]),
    Term("Jean Chrétien", "Chrétien", L, "1993-11-04", [
        ("NAFTA took effect, 1994", "North_American_Free_Trade_Agreement"),
        ("Made large spending cuts in the 1995 budget", "1995_Canadian_federal_budget"),
        ("Recorded the first surplus in nearly three decades, 1997", "Jean_Chrétien")]),
    Term("Paul Martin", "Martin", L, "2003-12-12", [
        ("Signed a 10-year, $41 billion health accord with the provinces, 2004", "Paul_Martin")]),
    Term("Stephen Harper", "Harper", C, "2006-02-06", [
        ("Cut the GST to 6% in 2006 and 5% in 2008", "Goods_and_services_tax_(Canada)"),
        ("Launched the Tax-Free Savings Account, 2009", "Tax-free_savings_account"),]),
    Term("Justin Trudeau", "J. Trudeau", L, "2015-11-04", [
        ("Started the Canada Child Benefit, 2016", "Canada_Child_Benefit"),
        ("Paid the CERB to people who lost work during COVID-19, 2020",
         "Federal_aid_during_the_COVID-19_pandemic_in_Canada")]),
    Term("Mark Carney", "Carney", L, "2025-03-14", [
        ("Ended the consumer carbon tax, April 2025", "Carbon_pricing_in_Canada"),
        ("Passed the One Canadian Economy Act, June 2025", "One_Canadian_Economy_Act")]),
]

# date, winner, party, share of the vote (%), did a different party take over?
ELECTIONS = [
    ("1968-06-25", "Pierre Trudeau", L, 45.37, False),
    ("1972-10-30", "Pierre Trudeau", L, 38.42, False),
    ("1974-07-08", "Pierre Trudeau", L, 43.15, False),
    ("1979-05-22", "Joe Clark", C, 35.89, True),
    ("1980-02-18", "Pierre Trudeau", L, 44.34, True),
    ("1984-09-04", "Brian Mulroney", C, 50.03, True),
    ("1988-11-21", "Brian Mulroney", C, 43.02, False),
    ("1993-10-25", "Jean Chrétien", L, 41.24, True),
    ("1997-06-02", "Jean Chrétien", L, 38.46, False),
    ("2000-11-27", "Jean Chrétien", L, 40.85, False),
    ("2004-06-28", "Paul Martin", L, 36.73, False),
    ("2006-01-23", "Stephen Harper", C, 36.27, True),
    ("2008-10-14", "Stephen Harper", C, 37.65, False),
    ("2011-05-02", "Stephen Harper", C, 39.62, False),
    ("2015-10-19", "Justin Trudeau", L, 39.47, True),
    ("2019-10-21", "Justin Trudeau", L, 33.12, False),
    ("2021-09-20", "Justin Trudeau", L, 32.62, False),
    ("2025-04-28", "Mark Carney", L, 43.76, False),
]

EVENTS = [
    ("1973-10-01", "Oil shock"),
    ("1991-01-01", "GST"),
    ("2008-09-01", "2008 crisis"),
    ("2020-03-01", "COVID"),
]
