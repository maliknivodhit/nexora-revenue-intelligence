# NEXORA — Revenue Intelligence

**NEXORA v10.0** is a dark, enterprise-style Streamlit revenue analytics workspace built on a historical CRM Sales Opportunities dataset. It reads data from an existing Neon PostgreSQL database, uses Plotly for interactive visualisations, and can generate evidence-led management commentary with the Gemini API.

> **Data context:** the source dataset is historical (2016–2017). It is not a live pipeline. Revenue values retain the source numeric units because the dataset currency has not been independently verified. Revenue is not profit.

## What is included

- Enterprise dark UI based on the latest NEXORA design: navy/slate surfaces, Inter typography, branded loading state, KPI cards, sparklines, icon navigation, and consistent button styling.
- Global filters for region, manager, representative, product, sector, stage, and date range.
- Overview KPIs with previous-window comparisons where a comparable prior period exists.
- Opportunity stage distribution, monthly won revenue with a zero-filled three-month moving average, regional revenue, and monthly closed-deal conversion trend.
- Sales team leaderboard, product performance, account intelligence, and searchable opportunity details.
- Sales-cycle analysis using only closed opportunities with valid engagement and close dates.
- Revenue concentration for top accounts, products, and representatives.
- Missing-data coverage indicators; missing records are preserved rather than silently imputed.
- Gemini AI report generation scoped to the active filters, including evidence from calculated metrics.
- Filtered CSV and Excel exports.
- Deployment assets for Streamlit Community Cloud and Docker.
- Automated analytics unit tests and offline page smoke tests.

## Project structure

```text
nexora-project/
├── app.py
├── nexora_logic.py
├── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
├── README.md
├── .streamlit/
│   └── config.toml
├── sql/
│   └── validate_database.sql
└── tests/
    ├── test_nexora_logic.py
    └── smoke_test_app.py
```

## Local setup — Windows PowerShell

1. Extract the project ZIP into a folder, for example `C:\Users\DELL\OneDrive\Desktop\nexora-revenue-intelligence`.
2. Open PowerShell in that folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Create your local secrets file:

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

6. Add your existing Neon connection string and Gemini API key to `.env`:

   ```dotenv
   DATABASE_URL=your_existing_neon_postgresql_connection_string
   GEMINI_API_KEY=your_gemini_api_key
   ```

   Keep the Neon connection string's SSL requirement (`sslmode=require`) if it is present in the Neon Console connection string. Do not paste credentials into chat or commit `.env` to Git.

7. Start NEXORA:

   ```powershell
   python -m streamlit run app.py
   ```

   Open the local URL printed by Streamlit (normally `http://localhost:8501`).

## Database safety and compatibility

- The app runs a read-only `SELECT` query against the existing `sales_opportunities`, `sales_teams`, `accounts`, and `products` tables.
- It does **not** run migrations, create tables, alter schema, delete records, or reimport the dataset.
- Your existing Neon database and imported 8,800 opportunities remain the source of truth.
- Query results are cached for five minutes. Use **Refresh** in the header to clear the cache and reload from Neon.
- `sql/validate_database.sql` contains optional read-only checks only.
- The app includes a custom branded loading state and a retry action if the database is temporarily unavailable.

## Deploy to Streamlit Community Cloud

1. Create a private or public GitHub repository for this project.
2. Upload the project files. Do **not** upload `.env`, `.streamlit/secrets.toml`, or any credentials.
3. In Streamlit Community Cloud, create a new app and select the repository, branch, and `app.py` as the main file.
4. Open the app's **Settings → Secrets** and add:

   ```toml
   DATABASE_URL = "your_existing_neon_postgresql_connection_string"
   GEMINI_API_KEY = "your_gemini_api_key"
   ```

5. Deploy. The app reads secrets from Streamlit's secrets manager in the cloud and from `.env` locally.
6. Verify the Overview page, change a filter, open each workspace, test CSV/Excel exports, and generate one Gemini report.

**Important:** The deployed app must be able to reach your Neon database over the network. Use the Neon connection string intended for application access and retain SSL. Do not expose the database publicly beyond the access rules required by your hosting platform.

## Docker deployment

Build and run:

```bash
docker build -t nexora-revenue-intelligence .
docker run --rm -p 8501:8501 \
  -e DATABASE_URL="your_neon_connection_string" \
  -e GEMINI_API_KEY="your_gemini_api_key" \
  nexora-revenue-intelligence
```

Pass secrets through your hosting provider's secret manager in production rather than hardcoding them into the image or Dockerfile.

## Verification

Run the pure analytics tests:

```powershell
python -m unittest discover -s tests -v
```

Run the offline Streamlit-page smoke test (uses synthetic data and mocked external services; it does not connect to or modify Neon):

```powershell
python tests\smoke_test_app.py
```

The analytics tests verify closed-deal win-rate logic, unavailable rates, null handling, missing-month zero filling, valid sales-cycle filtering, revenue concentration, and comparison handling. The smoke test executes all five workspaces against synthetic data.

## Metric definitions

- **Win rate:** Won ÷ (Won + Lost). Prospecting and Engaging are excluded from the denominator.
- **Won revenue:** Sum of `close_value` for Won opportunities, in source units.
- **Average won deal:** Mean of recorded `close_value` for Won opportunities with a non-missing value.
- **Sales cycle:** Calendar days from `engage_date` to `close_date`, for Won/Lost records only, where both dates exist and close date is not earlier than engagement date.
- **Monthly conversion:** Won ÷ (Won + Lost) by close month.
- **Revenue concentration:** Top-N named entities' won revenue divided by total won revenue among named entities in the selected filter scope. Unassigned entities are excluded from that entity's concentration denominator.
- **Date filter:** Records with no effective date remain in the full available date-range view, but are excluded from narrower date selections.

## Known boundaries

- The source dataset is historical and does not contain stage-transition history, so stage distribution is not presented as a true conversion funnel.
- No causal claims are inferred from correlations or rankings.
- The app does not label source revenue as INR, USD, or another currency unless the user independently verifies the source unit.
- Gemini commentary is decision support and should be checked against the underlying CRM records.
