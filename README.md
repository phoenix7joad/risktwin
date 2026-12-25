# RiskTwin

RiskTwin takes the Red Herring Prospectus (RHP) of a new specialty chemicals IPO and writes a short report on what happened to earlier companies that disclosed the same risks. It covers three risk types, which are few large customers, dependence on one plant, and imported raw materials. The report shows precedents. It does not give probabilities, price predictions or advice.

![A sample RiskTwin report. For each risk in a new prospectus it lists earlier companies with the same risk and what happened to them.](docs/images/sample_report.png)

The companies in this sample report are invented.

## What is done and what is left

The code runs from the PDF to the report, and its 37 tests pass on Windows and Linux. The step that calls Claude has only been run against a stand-in server, never with a real key, so Claude's accuracy has not been measured.

`data/` holds the Risk Factors sections of eight past RHPs and one new RHP (Supreet Chemicals, filed on 16 December 2026). Claude picked 22 sentences from them in a Claude Code session, and the program found all 22 on the stated pages. Nobody has checked the sorting by hand.

`data/outcomes.csv` is empty. The project plan says that people decide outcomes, so the 19 labels are left for the team. `docs/outcome_evidence.md` lists 36 passages and chart readings from company filings to work from, with links and page numbers. Claude collected them, and they do not settle every outcome. Until then the report on Supreet Chemicals shows "not labelled yet" for every past company.

The team still has to do these things.

1. Interview three club members, using `docs/interviews_and_testing.md`.
2. Agree the rules in `docs/outcome_rules.md`.
3. Label two unseen RHPs by hand and score Claude on them.
4. Label the 19 outcomes, using `docs/labelling_worklist.md` and `docs/outcome_evidence.md`, and have a second person check a sample.
5. Test the finished report with five members.

## Set up

You need Python 3.10 or later.

```
pip install -r requirements.txt
python -m pytest
python demo/make_demo.py
```

The last command writes `demo/sample_report.html` from invented companies. It needs no API key. You can use it in the week 1 interviews.

Reading a new RHP needs a Claude API key from https://platform.claude.com, set as `ANTHROPIC_API_KEY`. A Risk Factors section is roughly 130,000 to 200,000 characters. At about 4 characters per token and $4 per million input tokens, the input costs about 13 to 20 US cents. Output costs $20 per million tokens and is extra. The number of tokens used is saved with each reading. The model needs 30-day data retention on the API account.

## Write a report

```
python -m risktwin report path/to/new_rhp.pdf --name "Company Limited" --id company
```

The report is saved as `reports/company.html`. Open it in a browser to share it as a web page, or print it to PDF. If a saved reading exists for that id, the command uses it and does not call Claude again. Add `--again` to make a new reading.

This command rebuilds the report on Supreet Chemicals from the saved reading.

```
python -m risktwin report supreet.pdf --name "Supreet Chemicals Limited" --id supreet
```

## Other commands

`python -m risktwin status` checks the data files and lists the outcomes that are still to be labelled.

`python -m risktwin read rhp.pdf --company rossari --again` replaces the saved reading of a past company with one made through the API. If the program cannot find the Risk Factors section, add its PDF page numbers, for example `--pages 27-55`.

`python -m risktwin evaluate` scores Claude on every RHP that has a hand-labelled file in `data/gold`.

`python -m risktwin sample` writes a blank sheet for the second labeller, without the first person's answers. `python -m risktwin agreement second_labels.csv` compares the two people's labels.

## How it works

1. `pdf.py` finds the Risk Factors section and saves its text page by page.
2. `reader.py` asks Claude to put each risk into one of the three types or "other", and to copy one sentence with its page number.
3. `quotes.py` looks for each sentence on the stated page. It ignores spaces, line breaks, hyphens between letters and quote mark styles. A sentence that is found on one other page gets the correct page number. A sentence that is not found is left out, and the report says so.
4. `store.py` checks the labels against the outcome rules and builds the SQLite database from the files in `data/`.
5. `report.py` finds past companies with the same risk type and counts their outcomes.

`data/companies.csv` lists the past companies. `data/pages` holds the extracted text, `data/readings` holds the risks and sentences, and `data/outcomes.csv` holds the labels. The database can be deleted at any time because every command that needs it builds it again.

## Changes to the project plan

Negative operating cash flow was replaced with imported raw materials. The plan allowed this switch if few companies disclosed the first risk. Of ten past RHPs that were read, only Anupam Rasayan and Laxmi Organic disclosed it, and Supreet Chemicals did not.

The eight companies were chosen from those ten by how many of the three risks they disclosed, before looking at any outcome. Tatva Chintan and Chemplast Sanmar were left out because each disclosed only one. This gives seven past companies for few large customers, six for one plant and six for imported raw materials.

"One plant" also covers several plants in the same town. Read strictly, only Rossari, Chemcon and Archean had a single plant, and Supreet has three plants in Vapi.

A fall in customer share counts only if sales to those customers also fell in rupees. The reason is in `docs/outcome_rules.md`.
