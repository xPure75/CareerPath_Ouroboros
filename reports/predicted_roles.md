# Predicted roles

- Postings: **123849**
- Role from the title mapping: **56311** (45.5%)
- Role predicted from title and description: **24545** (19.8%)
- Postings with a role in all: **80856 (65.3%)**, target of 90%: **not met**
- Postings with no role: 42993

## How good is the model

Tested on 10308 postings whose titles were hidden from training.

- Right on 73.0% of them with no cutoff
- Cutoff for keeping a prediction: -0.21 (right at least 85% of the time on the test)
- Roles the model can predict: 494

These tests use titles that already map, which are easier than the titles that do not. The real accuracy is lower. Mark `ok` in `predicted_sample.csv` for 100 rows to measure it.
