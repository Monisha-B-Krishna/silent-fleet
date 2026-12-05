# The Silent Fleet: Suryavolt Power Systems

InferWorks Hackathon 2026 · Monisha

Twelve months of readings (May 2025 – Apr 2026) from 54 connected home inverters in Bengaluru, turned into three decisions for the COO: **who to call, where to sell, and what to recommend.**

**Live app:** https://suryavolt-silent-fleet-monishabk.streamlit.app/

## What is in the app

| Tab | Answers | What it does |
|---|---|---|
| Field guide | Part 1: Learn the machine | The three product families, every reading with its unit, why it is recorded, and what healthy and worrying look like |
| Who to call | Part 2: Before they call us | Ranked call sheet with what to say, the offer and the evidence. Assign an owner, track status, download the sheet |
| Where to sell | Part 3: Selling with the lights off | Verdict on whether Bengaluru is one market, where to invest, what to sell to whom, and why |
| What to buy | Part 4: So what should I buy? | Six plain questions, then every option in rupees and months, including buying nothing |

## Key findings

- **12 of 54 homes were invisible.** First-generation gateways report °F, UTC time and a reversed current sign, and the platform's combined file left them out. They were converted and merged before any analysis.
- **A battery too small for its solar panels wears out about 3× faster** (median 7.7% health lost a year vs 2–3% normal). The same homes drive both customer complaints and warranty claims.
- **Bengaluru is three markets.** Hours without power differ 58× between areas (Peenya 14.5 h a month, Indiranagar 0.25 h), so the sales budget should follow the outages.
- **The honest answer is often the cheapest.** For one home, a ₹600 settings fix pays back in a month; a ₹3.4 lakh hybrid takes 8 years.

## How to run

```
pip install -r requirements.txt
streamlit run app/app.py
```

## Repository layout

```
app/app.py              Streamlit app (4 tabs)
notebooks/01_load_clean  Merge old and new data formats, remove impossible values
notebooks/02_call_list   Points-based risk checklist -> call list
notebooks/03_areas       Outage profile per area, right-sized products, solar yield
notebooks/04_charts      Charts for the slides
outputs/                 Call list, area ranking, household profiles used by the app
data_clean/daily.parquet Daily summary per home
assumptions.md           Every assumption, written down
walkthrough.md           Step-by-step reasoning
```

Raw telemetry is not included (size). Notebook 01 rebuilds everything from the original export.

## Sources for Part 4

- PM Surya Ghar subsidy: ₹30,000/kW for the first 2 kW, ₹18,000 for the 3rd kW, max ₹78,000; paid after installation
- KERC rooftop solar export rate: ₹3.89/unit (Aug 2026)
- BESCOM domestic tariff, plus the 56 paise/unit true-up from May 2026; ₹8/unit all-in used as an adjustable input
- Solar yield 4.12 kWh per kW per day, measured from Suryavolt's own grid-tie units
- Product prices: Suryavolt catalogue

## Limits

Lead-acid batteries report no health reading, so they are likely under-detected. Fault codes 17 and 33 are undocumented and were not interpreted. Four homes with replaced batteries were excluded from the ageing comparison. No machine learning: 54 homes is too few to train or test honestly.
