# Changelog

## v10.0 — Finalisation pass

- Preserved the latest NEXORA enterprise UI as the base; no simplified redesign.
- Added a branded animated loading state and clear database retry experience.
- Standardised primary, secondary, sidebar, popover, and download button styling.
- Added deployment secret support for local `.env` and Streamlit Cloud `st.secrets`.
- Added PostgreSQL connection timeout and kept database access read-only.
- Corrected missing-value filter handling and undated-row date-range behaviour.
- Corrected win-rate and average-deal handling when no closed deals or no recorded won value exist.
- Added reusable, tested analytics helpers; monthly series fill missing months with zero.
- Aligned revenue sparklines to close dates and conversion calculations to closed close-month records.
- Added scope-aware AI report display to avoid showing a report generated for different filters.
- Added data-quality coverage indicators, valid sales-cycle record count, and small-sample caution.
- Added local setup, deployment, Docker, read-only SQL validation, and automated test assets.

## Protected project state

The existing Neon database, imported records, table schema, and Gemini integration are preserved. This project package contains no database migration or data reimport operation.

## v11.0 — UX and reliability upgrade (development branch)

- Corrected unchanged KPI comparisons: zero movement now displays as neutral rather than positive.
- Improved narrow-screen spacing and KPI sizing; added reduced-motion support and clearer metric surfaces.
- Standardised missing-value labels in opportunity detail views.
- Replaced raw database and Gemini exception text in the interface with safer diagnostics that direct maintainers to Streamlit logs.
- Added a regression test for neutral percentage and percentage-point comparisons.
- Kept the existing Neon schema, historical CRM records, read-only query, and Gemini integration unchanged.

This release is under validation on `nexora-ux-upgrade-v11`; it is not merged into the live `main` branch.
