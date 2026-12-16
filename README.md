# FlyArystan: tight turnarounds as the delay bottleneck

**DA Project 2, Task 2 · Aziza Temirtas · SDU Business School**

**Problem.** FlyArystan flies about 29% of passengers carried by Kazakh airlines. Even in its best summer (84% on time, Jun–Aug 2026), about 1 flight in 6 lands more than 15 min late, and long delays have brought regulator fines of 3.69 mln tenge.
**What we want to find.** In summer 2026, do flights with a tight scheduled turnaround (≤40 min) leave later than flights with ≥55 min, and do late arrivals pile up later in an aircraft's day?
**Bottleneck.** The aircraft turnaround. With 35–40 min on the ground there is no buffer, so a late inbound flight passes its delay to every later flight that day.

![Process map](process_map.png)

| # | H0 | Data | Test | Result |
|---|---|---|---|---|
| 1 | Departure delay is the same for tight (≤40 min) and comfortable (≥55 min) turnarounds | simulated | Welch t-test | **H0 rejected**: +4.8 min, p < 0.001 |
| 2 | Late-arrival share is the same for the 1st and the 4th+ flight of the day | simulated | Chi-square | **H0 rejected**: 20.4% vs 8.5%, p < 0.001 |
| 3 | Late-arrival share is the same for A320neo and A320ceo | simulated | Chi-square | H0 not rejected: p = 0.12 |
| 4 | Late-arrival share is the same for outbound and return flights on 7 paired routes | **real** (FlightStats, 686 flights) | Chi-square | H0 not rejected: 12.8% vs 10.0%, p = 0.30 (same direction, too few flights) |

**Advice.** Protect the turnaround: no 35–40 min turns after the 2nd flight of the day in summer; give tight turns priority for ground handling; keep one standby aircraft in Almaty; A/B test a 10-min buffer.

![Results](chart.png)

## Files
| File | What it is |
|---|---|
| `memo.pdf` | 1-page memo: problem → what we want to find → bottleneck → reasons → H1 → H0 → result → advice |
| `data_note.pdf` | Sources, data dictionary, cleaning steps, bias check, what not to use it for |
| `data_raw.csv` | Simulated raw export, messy on purpose (12,156 rows) |
| `data_clean.csv` | Clean simulated data (11,738 rows, 22 columns) |
| `data_real_flightstats.csv` | Real FlightStats on-time records: 19 FlyArystan flight numbers, 843 flights, Sep–Nov 2026, with source URL per row |
| `data_dictionary.csv` | Every column of both data files: meaning, type, unit, range, missing code |
| `analysis.ipynb` | Cleaning, 4 hypothesis tests, real-data check, chart |
| `simulate_data.py` | How the raw data was generated (seed 2026) |
| `chart.png`, `process_map.png` | Figures used in the memo |

## Reproduce
```
pip install pandas numpy scipy matplotlib jupyter
python simulate_data.py           # rebuilds data_raw.csv
jupyter notebook analysis.ipynb   # Run All: rebuilds data_clean.csv and runs the tests
```
Tests 1–3 use data simulated on public numbers (FlyArystan OTP, fleet size, FlightStats route delays, Eurocontrol knock-on delay share); they are not FlyArystan's real flight log. Test 4 uses real public FlightStats records. See `data_note.pdf`.
