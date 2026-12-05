# Silent Fleet: what I did and why

## The problem
54 Wi-Fi inverters send a reading every 5 min (12 months). The COO wants:
1. Who to call before their battery fails
2. Which areas to sell in, and what
3. What to recommend to a customer, honestly

## Step 1: Project setup
- Raw data kept untouched in data/, cleaned data saved in data_clean/.
- assumptions.md records every judgement call (undocumented assumptions lose marks).

## Step 2: Inspected the files first
- 42 new units (fw 2.x): IST time, °C, clear names.
- 12 old units (fw 1.x): UTC epoch time, °F, flipped current sign, numeric faults, different names.
- The platform team's combined parquet has only 42 units, so it silently drops 22% of the fleet.

## Step 3: Translated and merged
- Converted old units using Arjun's notes (UTC→IST, °F→°C, sign flip, 0–6 → E00–E06).
- Checks: file format matches the firmware in devices.csv for all 54; every file's ID matches its name.
- 5,658,105 rows → 5,650,711 after removing 7,394 duplicate readings.
- Problems found: timestamps in year 2000 (clock reset), 235 unknown fault codes,
  418,866 rows with no battery status (suspected: battery-less grid-tie units).
- Analogy: like merging two class registers where one teacher marks out of 50, the other out of 100.
  You convert first, then combine.
- Line for judges: "A wrong °F reading would flag 12 healthy homes as overheating."

## Step 4: Cleaning ("if a number looks impossible, it probably is")
- Rule: blank out physically impossible values only, never extreme-but-possible ones.
- SOC 255% = byte max (0xFF), the device saying "no reading". Temp -40°C = sensor-fault value.
- SV-0054's clock reset to year 2000 → 240 rows dropped.
- Missing battery status = exactly the 4 grid-tie units (they have no battery). Confirms the data, not an error.
- Unknown fault codes 17/33 on 3 old hybrids → labelled UNKNOWN, not guessed.
- Line for judges: "I separated 'broken sensor' from 'broken battery'. Only the second one needs a technician."

## Step 4 results
- Only 86 bad SOC values, 113 bad temperatures and 240 clock-reset rows out of 5.65M: the data is mostly sound.
- 8 fastest-ageing batteries are all LFP solar hybrids losing 5–8.5% SOH in a year (normal is ~2–3%).
  Most have a small battery paired with big solar: "a small bucket under a big tap".
- Cycle counter reset to 0 on SV-0004/0035/0037/0054 → possible battery replacement after install.
- Lead-acid units have no BMS, so no SOH. Judged by discharge depth, heat and faults instead.

## Step 5: Daily vitals + power-cut events
- Summarised 5.6M readings into one row per home per day (like a doctor's chart: vitals, not every heartbeat).
- Detected each power cut as a start/end event, from grid voltage, not from missing data.
- Flagged cuts where the unit went silent with a low battery = "backup finished before the power came back".

## Step 5 results + fixes
- 6,270 power cuts. Typical cut 20 min; 90% under 65 min; longest ~5 hours.
- Fix 1: raw counts were unfair (areas have different numbers of homes) → switched to per-home monthly rates.
  Analogy: rank schools by failure rate, not total failures.
- Fix 2: "battery ran out" first gave 0 because the Wi-Fi module keeps reporting after the inverter shuts off.
  → used fault E03 (low-battery shutdown) instead.
- Kavya's question answered: Sarjapur Road (median cut 10 min) and Indiranagar (5 min) are exactly where
  the ₹34,000 Aria Connect 3750 was sold (SV-0031, SV-0047). Peenya/Kengeri cuts run ~6× longer.

  ## Step 5b results: Kavya was right
- Peenya: 14.5 cut-hours/home/month vs Indiranagar 0.25 → a 58× difference. Bengaluru is 3 markets:
  1. Long + frequent (Peenya, Whitefield, E-City) → solar hybrid, right-sized battery ("peace of mind")
  2. Long but bursty (Kadugodi, Kengeri, Yelahanka) → value UPS, long-backup battery
  3. Short blips (BTM, Koramangala, Sarjapur, Jayanagar, Indiranagar, Marathahalli) → small pure-sine UPS
- Jayanagar is the burstiest (24% of cuts in 4 weeks) = the south dealer's "bad week" buyers.
- Batteries running out during cuts = the same small-battery/big-solar hybrids that are ageing fastest.

## Step 6: Part 2 call list
- Points checklist (like a doctor's): each warning sign adds points and comes with its own sentence for the call.
- Why not ML: 54 homes is too few to train or test a model honestly. Every point here can be explained.
## Step 6b: Calibrated the checklist
- First pass flagged 16 homes "this week". Three flags fired for almost everyone, like a smoke alarm that always beeps.
- Fixes: hybrids drain overnight by design (deep = SOC < 5%); overload = real E01 trips;
  imbalance threshold 80 mV.
- Line for judges: "A flag that fires for everyone tells you nothing, so I tuned until each flag separated homes."
- Even before tuning, the same 5 homes topped every signal: SV-0044, 0017, 0038, 0013, 0019,
  all small LFP batteries under big solar arrays.
  ## Step 6b results: 7 this week, 10 this month
- SV-0030/0043: ~6,400 overload trips + ~750-970 W grid use at midday → "AC trips" + "bill didn't drop" in the SAME homes.
- SV-0017/0038/0044: 50Ah battery under 1.5 kWp solar → full by 11am, SOH falling 7-8.5%/yr = the "14 months" customers.
- Gap: lead-acid units have no SOH, so they're under-detected (only SV-0015 flagged). Listed in "what I left out".
## Step 7: Part 3, what to sell where
- Measured real load (like a tailor measuring before selling the suit).
- Even Peenya needs only ~0.5 kWh to ride 9 in 10 cuts → one 100Ah tubular is enough; "biggest battery" isn't the fix.
- Overselling: ₹34,000 Aria Connect 3750 sold in Sarjapur/Indiranagar where ₹16,300 covers 90% of cuts.
- Invest in Peenya/Whitefield/E-City (hybrid, battery sized to solar); quiet areas → solar as bill-saver.
- Real solar yield 4.12 kWh/kWp/day from grid-tie units (hybrids waste solar when full). Monsoon ~3.0, March ~5.1.
## Step 8: Part 4 tool (Streamlit)
- Inputs: area, bill, budget, roof, must-stay-on appliances. Outputs: every option in ₹ and months, including "buy nothing".
- Honest by design: grid-tie gives NO backup in cuts; subsidy is paid after you pay upfront; lead-acid replaced ~4 yrs.
- SV-0043 (Peenya): ₹600 settings fix saves ₹1,166/month (1-month payback) vs ₹3.4L hybrid at 99 months.
- No UPS shown for SV-0043: its 3,175 W load exceeds every UPS. The tool won't sell an undersized product.
