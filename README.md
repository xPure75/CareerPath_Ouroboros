# CareerPath

## Overview

Career Trends Analyzer is a data analytics project developed for CareerPath Solutions, a career development platform dedicated to helping job seekers make informed career decisions. The application analyzes job posting data to identify the most in-demand skills, tools, and technologies across different career fields.

By transforming raw job descriptions into meaningful insights, the system helps users understand current hiring trends, compare career paths, and identify valuable skills to develop for future opportunities.

## Project Purpose

The purpose of this project is to provide a data-driven view of the job market through text analysis and visualization of job postings. The application supports career planning by highlighting:

Frequently requested technical and professional skills
Popular tools and technologies used in various industries
Differences in skill requirements between job roles
Emerging trends in employment markets

The project aligns with CareerPath Solutions' mission of empowering professionals through accessible career intelligence and informed decision-making.

## Dataset Setup

This project uses the **LinkedIn Job Postings (2023–2024)** dataset from Kaggle.

- **Source:** [Kaggle — `arshkon/linkedin-job-postings`](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)
- **License:** CC BY-SA 4.0
- **Size:** 123,849 postings (31 columns, ~517 MB)
- **Download date:** 2026-11-11

1. Download the dataset from Kaggle using the link above.
2. Unzip `postings.csv`, rename it, and save it to:
   ```text
   data/raw/linkedin_job_postings_2023-2024.csv
   ```