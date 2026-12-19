# MFAPI Scheme Code Investigation

**Project:** Bluestock Mutual Fund Data Analysis  
**Date:** 19 December 2026  
**Category:** Data Acquisition / Data Quality Investigation

## 1. Background

As part of Day 1 data ingestion, the assignment required fetching historical NAV data for HDFC Top 100 Direct Plan using the following API endpoint:

`https://api.mfapi.in/mf/125497`

The objective was to retrieve historical NAV records, parse the JSON response and save the extracted data as a raw CSV file.

## 2. Initial API Response

The API request was executed successfully.

HTTP Status Code: 200

However, inspection of the response metadata revealed the following:

| Field             | Returned Value                            |
| ----------------- | ----------------------------------------- |
| Fund House        | SBI Mutual Fund                           |
| Scheme Name       | SBI SMALL CAP FUND - Direct Plan - Growth |
| Scheme Code       | 125497                                    |
| Total NAV Records | 3,230                                     |

The returned scheme did not correspond to the HDFC Top 100 scheme specified in the assignment.

This established a discrepancy between the assignment's scheme identification and the actual API response.

## 3. Investigation Process

Several approaches were explored to identify the correct scheme.

### 3.1 API Search Endpoint

The MFAPI search endpoint was tested using:

- `q=HDFC`
- `q=HDFC top 100`

The returned results were not sufficiently reliable for identifying the exact required scheme.

### 3.2 Pagination Investigation

The main scheme catalogue endpoint was subsequently tested:

`https://api.mfapi.in/mf`

Pagination was implemented using:

- Limit: 1,000 records
- Offset: Incremented by 1,000

Different offsets returned different scheme records, indicating that the API was returning different batches.

However, at offset 6,000, the API returned:

`rate limit exceeded`

The API reported a limit of 300 requests per minute per IP.

Consequently, the catalogue search was interrupted before completion.

### 3.3 Findings

The investigation established:

1. The MFAPI service was accessible.
2. The scheme catalogue returned valid list-based JSON responses.
3. Different pagination offsets returned different records.
4. The search was interrupted by API rate limiting.
5. The original scheme code returned a valid NAV history, but for the wrong mutual fund.

## 4. Identified Discrepancy

The assignment associated scheme code `125497` with HDFC Top 100 Direct.

However, the actual API metadata identified it as SBI Small Cap Fund - Direct Plan - Growth.

The HDFC Top 100 Direct Plan - Growth scheme was identified separately for verification under scheme code `119018`.

Note: The replacement code must be verified against the live API metadata before being used in the final ingestion pipeline.

## 5. Impact on Data Ingestion

Using the original scheme code without validating its metadata would have resulted in SBI Small Cap NAV data being incorrectly labelled as HDFC Top 100 NAV data.

This could introduce incorrect information into subsequent analysis and visualisations.

To prevent this, scheme metadata should be validated before historical NAV records are accepted into the raw dataset.

## 6. Corrective Action

The following measures are proposed:

1. Verify the correct HDFC scheme code using the API response metadata.
2. Update the ingestion script only after verification.
3. Preserve the actual scheme name and code in the downloaded dataset.
4. Document the discrepancy between the assignment and the API response.
5. Implement metadata validation before accepting NAV records.

## 7. Conclusion

The investigation demonstrated that a successful HTTP response does not necessarily guarantee that the retrieved data corresponds to the intended financial instrument.

Validating scheme identity before storing financial data is therefore an important data quality requirement.

The discrepancy was identified before proceeding with the remaining NAV ingestion tasks.

## 8. Complete AMFI Code Audit (All Prompt Codes)

Subsequent verification of the remaining Day 1 scheme codes against `https://api.mfapi.in/mf/{code}` revealed that 5 of the 6 codes in the original prompt mapped to different fund houses/schemes:

| Prompt Label | Code | Actual `mfapi.in` Fund House & Scheme Name |
| --- | --- | --- |
| HDFC Top 100 Direct | `125497` | `SBI Mutual Fund` — `SBI SMALL CAP FUND - Direct Plan - Growth` |
| SBI Bluechip | `119551` | `Aditya Birla Sun Life Mutual Fund` — `Aditya Birla Sun Life Banking & PSU Debt Fund - Direct Plan - IDCW-Re-investment` |
| ICICI Bluechip | `120503` | `Axis Mutual Fund` — `Axis ELSS- Tax Saver Fund - Direct Plan - Growth Option` |
| Axis Bluechip | `119092` | `HDFC Mutual Fund` — `HDFC Money Market Fund - Direct Plan - Growth Option` |
| Kotak Bluechip | `120841` | `quant Mutual Fund` — `Quant Mid Cap Fund - Direct Plan - Growth Option` |

- `118632` (**Nippon Large Cap**) matched `Nippon India Mutual Fund` — `Nippon India Large Cap Fund - Direct Plan - Growth Option`.
- `119018` was added and verified as `HDFC Mutual Fund` — `HDFC Large Cap Fund - Direct Plan - Growth Option` (the HDFC Top 100 Direct candidate).
- All fetched CSVs are saved in `data/raw/` using filenames that reflect the actual `mfapi.in` schemes rather than the mislabeled prompt names.
