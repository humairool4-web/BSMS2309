import streamlit as st
import numpy as np
import numpy_financial as npf
import pandas as pd

st.set_page_config(page_title="Electric Bus Investment App", page_icon="🚌", layout="wide")

st.title("Electric Bus Investment Decision App")
st.write(
    "Compare the financial performance of overnight charging (Option A) "
    "and fast charging (Option B). Change the assumptions to see how the results change."
)

# -------------------------
# Helper functions
# -------------------------
def calculate_cash_flows(initial_cost, life, year1_inflow, growth, maintenance, scrap):
    cash_flows = [-initial_cost]
    rows = []
    for year in range(1, int(life) + 1):
        inflow = year1_inflow * ((1 + growth) ** (year - 1))
        net_cash_flow = inflow - maintenance
        if year == life:
            net_cash_flow += scrap
        cash_flows.append(net_cash_flow)
        rows.append({
            "Year": year,
            "Inflow (RM)": inflow,
            "Maintenance (RM)": maintenance,
            "Scrap value (RM)": scrap if year == life else 0,
            "Net cash flow (RM)": net_cash_flow
        })
    return cash_flows, pd.DataFrame(rows)


def calculate_option(data, discount_rate, inflow_factor=1.0):
    cash_flows, schedule = calculate_cash_flows(
        data["cost"], data["life"], data["inflow"] * inflow_factor,
        data["growth"], data["maintenance"], data["scrap"]
    )
    npv = float(npf.npv(discount_rate, cash_flows[1:]) + cash_flows[0])
    irr = float(npf.irr(cash_flows))
    annuity_factor = (1 - (1 + discount_rate) ** (-data["life"])) / discount_rate
    eav = npv / annuity_factor
    pv_of_inflows = sum(
        (data["inflow"] * inflow_factor * (1 + data["growth"]) ** (year - 1))
        / ((1 + discount_rate) ** year)
        for year in range(1, data["life"] + 1)
    )
    break_even = npv / pv_of_inflows if pv_of_inflows else np.nan
    return {
        "cash_flows": cash_flows,
        "schedule": schedule,
        "npv": npv,
        "irr": irr,
        "eav": eav,
        "break_even": break_even
    }


def money(value):
    return f"RM {value:,.2f}"


# -------------------------
# Sidebar inputs
# -------------------------
st.sidebar.header("Investment assumptions")
st.sidebar.caption("You can edit the values below. Default values are from the assignment.")

with st.sidebar.expander("Option A – Overnight charging", expanded=True):
    a_cost = st.number_input("Initial cost A (RM)", min_value=1.0, value=2400000.0, step=50000.0)
    a_life = st.number_input("Useful life A (years)", min_value=1, max_value=40, value=8, step=1)
    a_inflow = st.number_input("Year 1 inflow A (RM)", min_value=0.0, value=620000.0, step=10000.0)
    a_growth = st.number_input("Annual inflow growth A (%)", min_value=-99.0, value=1.5, step=0.1)
    a_maintenance = st.number_input("Annual maintenance A (RM)", min_value=0.0, value=130000.0, step=5000.0)
    a_scrap = st.number_input("Scrap value A (RM)", min_value=0.0, value=200000.0, step=10000.0)

with st.sidebar.expander("Option B – Fast charging", expanded=True):
    b_cost = st.number_input("Initial cost B (RM)", min_value=1.0, value=3300000.0, step=50000.0)
    b_life = st.number_input("Useful life B (years)", min_value=1, max_value=40, value=12, step=1)
    b_inflow = st.number_input("Year 1 inflow B (RM)", min_value=0.0, value=660000.0, step=10000.0)
    b_growth = st.number_input("Annual inflow growth B (%)", min_value=-99.0, value=1.5, step=0.1)
    b_maintenance = st.number_input("Annual maintenance B (RM)", min_value=0.0, value=120000.0, step=5000.0)
    b_scrap = st.number_input("Scrap value B (RM)", min_value=0.0, value=250000.0, step=10000.0)

discount_rate_pct = st.sidebar.number_input(
    "Cost of capital (%)", min_value=0.1, max_value=100.0, value=8.0, step=0.1
)
discount_rate = discount_rate_pct / 100

# -------------------------
# Validation
# -------------------------
errors = []
if a_scrap > a_cost:
    errors.append("Option A: scrap value cannot be greater than the initial cost.")
if b_scrap > b_cost:
    errors.append("Option B: scrap value cannot be greater than the initial cost.")
if a_inflow == 0 and a_scrap == 0:
    errors.append("Option A: year 1 inflow and scrap value cannot both be zero.")
if b_inflow == 0 and b_scrap == 0:
    errors.append("Option B: year 1 inflow and scrap value cannot both be zero.")

if errors:
    st.error("Please correct the following input(s):\n\n" + "\n".join(f"- {e}" for e in errors))
    st.stop()

option_a = {
    "cost": a_cost, "life": int(a_life), "inflow": a_inflow,
    "growth": a_growth / 100, "maintenance": a_maintenance, "scrap": a_scrap
}
option_b = {
    "cost": b_cost, "life": int(b_life), "inflow": b_inflow,
    "growth": b_growth / 100, "maintenance": b_maintenance, "scrap": b_scrap
}

result_a = calculate_option(option_a, discount_rate)
result_b = calculate_option(option_b, discount_rate)

# -------------------------
# Main results
# -------------------------
st.subheader("1. Financial results")
col1, col2 = st.columns(2)
with col1:
    st.markdown("### Option A – Overnight charging")
    st.metric("Net Present Value (NPV)", money(result_a["npv"]))
    st.metric("Internal Rate of Return (IRR)", f"{result_a['irr']:.2%}")
    st.metric("Equivalent Annual Value (EAV)", money(result_a["eav"]))
    st.metric("Break-even fall in inflows", f"{result_a['break_even']:.2%}")
with col2:
    st.markdown("### Option B – Fast charging")
    st.metric("Net Present Value (NPV)", money(result_b["npv"]))
    st.metric("Internal Rate of Return (IRR)", f"{result_b['irr']:.2%}")
    st.metric("Equivalent Annual Value (EAV)", money(result_b["eav"]))
    st.metric("Break-even fall in inflows", f"{result_b['break_even']:.2%}")

st.info(
    "NPV estimates the value created today. IRR is the estimated return rate. "
    "EAV converts NPV into an equivalent annual amount so options with different useful lives can be compared. "
    "Break-even fall estimates how much annual inflow can fall before NPV reaches zero, assuming other cash-flow items stay unchanged."
)

# Warnings
for name, result in [("Option A", result_a), ("Option B", result_b)]:
    if result["npv"] < 0:
        st.warning(f"{name}: NPV is negative. This option may not recover its investment at the selected cost of capital.")
    elif result["npv"] < 0.05 * (option_a if name == "Option A" else option_b)["cost"]:
        st.warning(f"{name}: NPV is relatively small compared with its initial cost. A small change in assumptions may affect the decision.")

if (result_a["npv"] - result_b["npv"]) * (result_a["eav"] - result_b["eav"]) < 0:
    st.warning("NPV and EAV point to different options. Review the assumptions before making a decision.")

# -------------------------
# Cash flow details
# -------------------------
st.subheader("2. Annual net cash flow schedules")
tab_a, tab_b = st.tabs(["Option A", "Option B"])
with tab_a:
    st.dataframe(result_a["schedule"].style.format({
        "Inflow (RM)": "RM {:,.2f}",
        "Maintenance (RM)": "RM {:,.2f}",
        "Scrap value (RM)": "RM {:,.2f}",
        "Net cash flow (RM)": "RM {:,.2f}"
    }), use_container_width=True)
with tab_b:
    st.dataframe(result_b["schedule"].style.format({
        "Inflow (RM)": "RM {:,.2f}",
        "Maintenance (RM)": "RM {:,.2f}",
        "Scrap value (RM)": "RM {:,.2f}",
        "Net cash flow (RM)": "RM {:,.2f}"
    }), use_container_width=True)

# -------------------------
# Sensitivity analysis
# -------------------------
st.subheader("3. Two-way sensitivity analysis")
st.write("The table below shows NPV at different costs of capital and inflow levels. The 8% lower-inflow scenario represents the news update.")
rate_values = sorted(set([max(0.1, discount_rate_pct - 2), discount_rate_pct - 1, discount_rate_pct, discount_rate_pct + 1, discount_rate_pct + 1.5]))
rate_values = [x for x in rate_values if x > 0]
inflow_scenarios = [("Normal inflow", 1.00), ("8% lower (news)", 0.92), ("10% lower", 0.90), ("15% lower", 0.85), ("20% lower", 0.80)]

sensitivity_rows = []
for rate_pct in rate_values:
    row = {"Cost of capital": f"{rate_pct:.1f}%"}
    for label, factor in inflow_scenarios:
        ra = calculate_option(option_a, rate_pct / 100, factor)
        rb = calculate_option(option_b, rate_pct / 100, factor)
        row[f"A NPV – {label}"] = ra["npv"]
        row[f"B NPV – {label}"] = rb["npv"]
    sensitivity_rows.append(row)

sensitivity_df = pd.DataFrame(sensitivity_rows)
st.dataframe(sensitivity_df.style.format({
    col: "RM {:,.0f}" for col in sensitivity_df.columns if col != "Cost of capital"
}), use_container_width=True)

news_a = calculate_option(option_a, 0.095, 0.92)
news_b = calculate_option(option_b, 0.095, 0.92)
st.caption(
    f"Assignment news update (9.5% cost of capital and 8% lower inflows): "
    f"Option A NPV = {money(news_a['npv'])}; Option B NPV = {money(news_b['npv'])}."
)

# -------------------------
# Financing comparison
# -------------------------
st.subheader("4. Financing comparison")
st.write("Illustrative comparison for RM1,800,000 financing over 8 years.")

principal = 1800000.0
years = 8
months = years * 12
nominal_rate = 0.052
monthly_rate = nominal_rate / 12
conventional_payment = -npf.pmt(monthly_rate, months, principal)
conventional_ear = (1 + monthly_rate) ** 12 - 1

flat_profit_rate = 0.03
murabahah_total_profit = principal * flat_profit_rate * years
murabahah_monthly = (principal + murabahah_total_profit) / months
murabahah_cashflows = [principal] + [-murabahah_monthly] * months
murabahah_monthly_irr = npf.irr(murabahah_cashflows)
murabahah_ear = (1 + murabahah_monthly_irr) ** 12 - 1

sinking_rate = 0.03
annual_deposit = principal * sinking_rate / ((1 + sinking_rate) ** years - 1)
annual_interest = principal * 0.052
annual_combined_payment = annual_interest + annual_deposit
sinking_cashflows = [principal] + [-annual_combined_payment] * years
sinking_ear = npf.irr(sinking_cashflows)

finance_df = pd.DataFrame([
    {
        "Financing method": "Conventional loan",
        "Payment": f"{money(conventional_payment)} per month",
        "Annual effective rate": conventional_ear
    },
    {
        "Financing method": "Murabahah (flat 3%)",
        "Payment": f"{money(murabahah_monthly)} per month",
        "Annual effective rate": murabahah_ear
    },
    {
        "Financing method": "Conventional + sinking fund",
        "Payment": f"{money(annual_combined_payment)} per year",
        "Annual effective rate": sinking_ear
    }
])
st.dataframe(finance_df.style.format({"Annual effective rate": "{:.4%}"}), use_container_width=True)

st.markdown(
    "**Shariah note:** Murabahah may be Shariah-compliant when it is structured as a genuine sale "
    "with clear cost and profit and all required conditions are met. A flat profit rate by itself "
    "does not prove compliance; the actual contract and provider's Shariah approval should be checked. "
    "A conventional interest-based loan is generally not Shariah-compliant."
)

# -------------------------
# Recommendation
# -------------------------
st.subheader("5. Automatic financial indication")
if result_b["npv"] > result_a["npv"] and result_b["eav"] > result_a["eav"]:
    st.success(
        "Based on the current inputs, Option B is financially stronger because it has the higher NPV and EAV. "
        "It also has a higher break-even fall in inflows, meaning it can tolerate a larger reduction in inflows "
        "before its NPV reaches zero."
    )
elif result_a["npv"] > result_b["npv"] and result_a["eav"] > result_b["eav"]:
    st.success("Based on the current inputs, Option A is financially stronger because it has the higher NPV and EAV.")
else:
    st.warning("The financial indicators are mixed. Compare NPV, EAV, IRR, break-even risk and practical constraints before deciding.")

st.write(
    "**Non-financial factors to consider:** (1) environmental benefits, including lower local air pollution "
    "and potentially lower greenhouse-gas emissions than diesel buses; (2) operational readiness, because "
    "fast charging requires suitable charging stations, grid capacity and reliable maintenance; and "
    "(3) passenger service reliability, because charging downtime can affect bus schedules."
)

with st.expander("Assumptions and limitations"):
    st.write(
        "- Cash flows occur at the end of each year, except the initial investment at time 0.\n"
        "- Scrap value is received at the end of the final year.\n"
        "- Tax is ignored.\n"
        "- Annual inflow growth is compounded.\n"
        "- The break-even calculation reduces inflows proportionally while keeping maintenance and scrap value unchanged.\n"
        "- Financing calculations use the repayment assumptions stated in the assignment. Actual fees, legal costs, insurance and contract terms are not included.\n"
        "- This app supports decision-making; it does not replace human judgement or a review of actual financing contracts."
    )

if st.button("Reset inputs to assignment defaults"):
    st.rerun()

st.caption("Prepared for BSMS 2386 – Introduction to Financial Mathematics.")
