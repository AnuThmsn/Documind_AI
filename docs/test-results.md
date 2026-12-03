# Assignment Test Results

Test PDFs:

- `Kuroshio_Test_Energy_Report_Q3_2026.pdf`
- `Kuroshio_Test_Maintenance_Log_2026.pdf`

Both PDFs were uploaded together and both completed processing.

| # | Question | Expected answerability | Expected evidence | Gemini result | Pass/fail |
|---|---|---|---|---|---|
| 1 | What was the total energy consumption of the building in Q3 2026? | Answerable | 1,248,600 kWh; Energy Report, Page 1 | Not verified: `GEMINI_API_KEY` was not configured at capture time; API returned HTTP 503 with a clear configuration error | BLOCKED |
| 2 | Which system used the most energy, and what was its share? | Answerable | HVAC; 58% / 724,188 kWh; Energy Report, Page 2 | Not verified: missing key | BLOCKED |
| 3 | When was Chiller 2 serviced? | Answerable | 22 August 2026; Maintenance Log, Page 1 | Not verified: missing key | BLOCKED |
| 4 | What is the capacity of the building's solar panels? | Not answerable | No solar-panel capacity is present in either PDF | Not verified: missing key | BLOCKED |
| 5 | What was the total energy cost for Q4 2026? | Not answerable | No Q4 2026 cost is present in either PDF | Not verified: missing key | BLOCKED |

The app also satisfies the no-fabrication configuration requirement: chat requests without a key return a useful 503 error rather than an answer or fabricated citations.
