"""
CampusLend - Peer-to-peer micro-lending for university students (Pakistan).

Assignment 4 prototype | Financial Innovation and Technology
Fintech model: Peer-to-Peer (P2P) lending.

EDUCATIONAL PROTOTYPE ONLY. All data is simulated. Not financial advice and
not a licensed lending service.

Run with:  streamlit run app.py
"""

import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------------
# 1. CONSTANTS AND ASSUMPTIONS
# ----------------------------------------------------------------------------
PLATFORM_NAME = "CampusLend"
TAGLINE = "Students lending to students, built on trust."

# Risk grades: minimum Trust Score, interest premium (% p.a.), probability of
# default (PD) and maximum loan size (PKR). These are assumed values.
GRADES = {
    "A": {"min_score": 80, "premium": 2.0, "pd": 0.02, "max_loan": 50_000},
    "B": {"min_score": 65, "premium": 4.0, "pd": 0.04, "max_loan": 35_000},
    "C": {"min_score": 50, "premium": 7.0, "pd": 0.07, "max_loan": 20_000},
    "D": {"min_score": 35, "premium": 10.0, "pd": 0.12, "max_loan": 10_000},
    "E": {"min_score": 0, "premium": None, "pd": 0.25, "max_loan": 0},  # declined
}
LOSS_GIVEN_DEFAULT = 0.60  # share of principal a lender loses if a loan defaults
BASE_RATE = 14.0           # assumed base interest rate, % p.a.
MIN_LOAN = 5_000
ORIGINATION_FEE = 0.03     # paid by borrower, share of principal
SERVICE_FEE = 0.01         # paid by lender, share of repayments
LATE_FEE = 200             # PKR per late loan
LATE_RATE = 0.10           # share of loans paying late
COST_PER_LOAN = 150        # verification and payment cost, PKR
FIXED_COST = 150_000       # monthly fixed cost, PKR


# ----------------------------------------------------------------------------
# 2. CALCULATIONS
# ----------------------------------------------------------------------------
def trust_score(cgpa, attendance, fees_on_time, income, expenses,
                repaid, defaults, endorsements):
    """Alternative credit score from 0 to 100."""
    surplus = max(income - expenses, 0) / income if income > 0 else 0
    score = (25 * cgpa / 4
             + 15 * attendance / 100
             + 25 * fees_on_time / 100
             + 15 * min(surplus / 0.3, 1)
             + 10 * min(repaid / 3, 1)
             + 10 * min(endorsements / 3, 1)
             - 25 * defaults)
    return round(float(np.clip(score, 0, 100)), 1)


def grade_for(score):
    return next(g for g, info in GRADES.items() if score >= info["min_score"])


def schedule(principal, annual_rate, months):
    """Equal monthly instalments on a reducing balance."""
    i = annual_rate / 100 / 12
    payment = principal * i / (1 - (1 + i) ** -months)
    balance, rows = principal, []
    for month in range(1, months + 1):
        interest = balance * i
        repaid = payment - interest
        balance -= repaid
        rows.append({"Month": month, "Instalment": payment, "Interest": interest,
                     "Principal": repaid, "Balance": max(balance, 0)})
    return pd.DataFrame(rows)


def good_loan_return(grade, months):
    """Lender's net return on a repaid loan, as a share of principal."""
    rate = BASE_RATE + GRADES[grade]["premium"]
    paid = schedule(1, rate, months)["Instalment"].sum()
    return paid * (1 - SERVICE_FEE) - 1


def simulate(grade, months, n_loans, runs=10_000):
    """Portfolio returns, assuming equal loan sizes and independent defaults."""
    rng = np.random.default_rng(42)
    d = rng.binomial(n_loans, GRADES[grade]["pd"], runs)
    return ((n_loans - d) * good_loan_return(grade, months)
            - d * LOSS_GIVEN_DEFAULT) / n_loans


def revenue_per_loan(amount, months, rate):
    repayments = schedule(amount, rate, months)["Instalment"].sum()
    return {"Origination fee": amount * ORIGINATION_FEE,
            "Lender service fee": repayments * SERVICE_FEE,
            "Expected late fee": LATE_FEE * LATE_RATE}


@st.cache_data
def sample_loans(n=200):
    rng = np.random.default_rng(42)
    rows = []
    for k in range(n):
        income = int(rng.integers(15, 61)) * 1000
        score = trust_score(
            rng.uniform(2.0, 4.0), rng.uniform(60, 100), rng.uniform(50, 100),
            income, income * rng.uniform(0.6, 1.05), int(rng.integers(0, 4)),
            int(rng.random() < 0.06), int(rng.integers(0, 4)))
        g = grade_for(score)
        info = GRADES[g]
        approved = info["max_loan"] >= MIN_LOAN
        amount = int(rng.integers(5, info["max_loan"] // 1000 + 1)) * 1000 if approved else 0
        if not approved:
            status = "Declined"
        else:
            status = "Defaulted" if rng.random() < info["pd"] else "Repaid or current"
        rows.append({
            "Loan ID": f"CL-{k + 1:04d}",
            "University": str(rng.choice(["University A", "University B", "University C"])),
            "Trust Score": score, "Grade": g, "Amount (PKR)": amount,
            "Term (months)": int(rng.integers(1, 7)) if approved else 0,
            "Rate (% p.a.)": BASE_RATE + info["premium"] if approved else None,
            "Status": status})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# 3. APP SECTIONS
# ----------------------------------------------------------------------------
st.set_page_config(page_title=PLATFORM_NAME, page_icon="🎓", layout="wide")
st.title(f"🎓 {PLATFORM_NAME}")
st.caption(f"{TAGLINE}  Educational prototype, not financial advice. All data is simulated.")

about, borrower, lender, revenue, data = st.tabs(
    ["About", "Borrower", "Lender", "Platform Revenue", "Sample Data"])

with about:
    st.subheader("What CampusLend does")
    st.write("Students and alumni lend small, short-term loans (PKR 5,000–50,000) "
             "to verified students. A Campus Trust Score stands in for a "
             "traditional credit history.")
    st.markdown("""
- **Borrower:** enter your details to see your score, grade, rate and repayments.
- **Lender:** compare one large loan with many small ones.
- **Platform Revenue:** see fees per loan, break-even volume and a 12-month projection.
- **Sample Data:** filter, chart and download a simulated loan book.
""")
    st.dataframe(pd.DataFrame(GRADES).T, width="stretch")
    st.caption(f"Base rate {BASE_RATE}% p.a.; loss given default {LOSS_GIVEN_DEFAULT:.0%}. "
               "PD is applied per loan. All are assumptions.")

with borrower:
    left, right = st.columns(2)
    with left:
        verified = st.checkbox("Student ID verified (simulated)", value=True)
        cgpa = st.slider("CGPA", 0.0, 4.0, 3.0, 0.05)
        attendance = st.slider("Attendance (%)", 0, 100, 85)
        fees = st.slider("Fees paid on time (%)", 0, 100, 90)
        endorsements = st.slider("Peer endorsements", 0, 5, 2)
    with right:
        income = st.number_input("Monthly income or allowance (PKR)", 0, 500_000, 30_000, 1_000)
        expenses = st.number_input("Monthly expenses (PKR)", 0, 500_000, 22_000, 1_000)
        repaid = st.number_input("Earlier loans repaid", 0, 20, 1)
        defaults = st.number_input("Earlier defaults", 0, 10, 0)

    score = trust_score(cgpa, attendance, fees, income, expenses,
                        repaid, defaults, endorsements)
    grade = grade_for(score)
    info = GRADES[grade]
    c1, c2, c3 = st.columns(3)
    c1.metric("Trust Score", f"{score}/100")
    c2.metric("Risk grade", grade)
    c3.metric("Maximum loan", f"PKR {info['max_loan']:,}")

    if not verified:
        st.error("Verify your student ID to apply.")
    elif info["max_loan"] < MIN_LOAN:
        st.error("Application declined. A score of at least 35 is needed.")
    else:
        rate = BASE_RATE + info["premium"]
        amount = st.slider("Loan amount (PKR)", MIN_LOAN, info["max_loan"], MIN_LOAN, 1_000)
        term = st.slider("Term (months)", 1, 6, 3)
        plan = schedule(amount, rate, term)
        instalment = plan["Instalment"].iloc[0]
        st.write(f"Interest rate **{rate:.1f}% p.a.** | Monthly instalment "
                 f"**PKR {instalment:,.0f}** | Total interest **PKR {plan['Interest'].sum():,.0f}**")
        st.write(f"A one-time origination fee of PKR {amount * ORIGINATION_FEE:,.0f} also applies.")
        if instalment > 0.4 * max(income - expenses, 0):
            st.warning("The instalment is more than 40% of your monthly surplus. "
                       "Choose a smaller amount or a longer term.")
        st.dataframe(plan.round(0), hide_index=True, width="stretch")

with lender:
    capital = st.number_input("Amount to lend (PKR)", 5_000, 1_000_000, 100_000, 5_000)
    g = st.selectbox("Borrower grade", ["A", "B", "C", "D"], index=2)
    m = st.slider("Loan term (months)", 1, 6, 6)
    n = st.slider("Number of borrowers", 1, 100, 20)
    one, many = simulate(g, m, 1), simulate(g, m, n)

    def summary(r, label):
        return {"Portfolio": label, "Average return": f"{r.mean():.2%}",
                "Standard deviation": f"{r.std():.2%}",
                "Chance of losing money": f"{(r < 0).mean():.1%}",
                "Worst 5% outcome (PKR)": f"{np.percentile(r, 5) * capital:,.0f}"}

    st.dataframe(pd.DataFrame([summary(one, "1 borrower"), summary(many, f"{n} borrowers")]),
                 hide_index=True, width="stretch")
    fig, ax = plt.subplots(figsize=(9, 3.5))
    bins = np.linspace(min(one.min(), many.min()), max(one.max(), many.max()), 60)
    ax.hist(one * capital, bins=bins * capital, alpha=0.5, label="1 borrower")
    ax.hist(many * capital, bins=bins * capital, alpha=0.7, label=f"{n} borrowers")
    ax.set_yscale("log")
    ax.set_xlabel("Profit or loss over the term (PKR)")
    ax.set_ylabel("Simulations (log scale)")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)
    expected = ((1 - GRADES[g]["pd"]) * good_loan_return(g, m)
                - GRADES[g]["pd"] * LOSS_GIVEN_DEFAULT)
    if expected < 0:
        st.warning(f"Expected return is {expected:.2%}: the interest does not cover "
                   "expected losses. Diversifying will not fix this.")
    st.info("Diversification narrows the spread of outcomes but does not raise the expected "
            "return. Real defaults can happen together (for example at exam or fee time), "
            "so actual risk is likely higher than this model shows.")

with revenue:
    c1, c2 = st.columns(2)
    avg = c1.slider("Average loan (PKR)", 5_000, 50_000, 20_000, 1_000)
    avg_term = c1.slider("Average term (months)", 1, 6, 3)
    start = c2.number_input("Loans in month 1", 10, 10_000, 100, 10)
    growth = c2.slider("Monthly growth in loans (%)", 0, 30, 10)

    fees_earned = revenue_per_loan(avg, avg_term, BASE_RATE + GRADES["B"]["premium"])
    per_loan = sum(fees_earned.values())
    margin = per_loan - COST_PER_LOAN
    st.table(pd.DataFrame({"PKR per loan": fees_earned}).round(0))
    c1, c2 = st.columns(2)
    c1.metric("Revenue per loan", f"PKR {per_loan:,.0f}")
    c2.metric("Break-even loans per month", f"{int(np.ceil(FIXED_COST / margin)):,}")

    months = np.arange(1, 13)
    volume = np.round(start * (1 + growth / 100) ** (months - 1))
    proj = pd.DataFrame({"Month": months, "Loans": volume,
                         "Revenue": volume * per_loan,
                         "Costs": FIXED_COST + volume * COST_PER_LOAN})
    proj["Profit"] = proj["Revenue"] - proj["Costs"]
    st.line_chart(proj, x="Month", y=["Revenue", "Costs", "Profit"])
    st.dataframe(proj.round(0), hide_index=True, width="stretch")
    st.caption(f"Assumes grade B pricing, fixed costs of PKR {FIXED_COST:,} a month "
               f"and PKR {COST_PER_LOAN} variable cost per loan.")

with data:
    book = sample_loans()
    picked = st.multiselect("Grades", list(GRADES), default=list(GRADES))
    unis = sorted(book["University"].unique())
    where = st.multiselect("Universities", unis, default=unis)
    view = book[book["Grade"].isin(picked) & book["University"].isin(where)]
    if view.empty:
        st.info("No loans match. Select at least one grade and university.")
    else:
        st.bar_chart(view["Grade"].value_counts().sort_index())
        st.dataframe(view, hide_index=True, width="stretch")
        st.download_button("Download CSV", view.to_csv(index=False),
                           "campuslend_loans.csv", "text/csv")
