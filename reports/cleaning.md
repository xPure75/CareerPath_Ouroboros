# Cleaning report

Raw: `data/linkedin_job_postings_2023-2024.csv` (not modified)  
Clean: `data/clean_postings.csv`

| Step | Rows removed | Rows left |
|---|---:|---:|
| Raw file | | 123,849 |
| Blank descriptions | 7 | 123,842 |
| Duplicates (title + company + description) | 12,788 | 111,054 |

Columns: 31 -> 33 (2 dropped, 4 salary columns added)

Duplicates before cleaning: 12,650. After: 0

Standardized: HTML entities and tags removed, whitespace tidied, blanks and N/A treated as missing, zip_code and fips padded to 5 digits.

## Dropped columns (95%+ empty)

| Column | % empty |
|---|---:|
| `closed_time` | 99.1 |
| `skills_desc` | 98.1 |

Kept: `normalized_salary` (69.2% empty). Just under the cutoff and kept: `med_salary` (94.7%).

## Annual salary

- Postings with a salary: 34,172
- Usable annual salary: 33,684
- Blanked, non-USD: 14
- Blanked, outside $15k to $1M: 474
