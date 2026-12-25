# Labelling worklist

There are 19 outcomes to label. Read `outcome_rules.md` first. Then use `outcome_evidence.md`, which lists filing passages and page numbers for each outcome and says what is still missing. The listing dates are from NSE's list of listed securities, except for the end dates, which are 24 months later. Every window has closed.

| Company id | Listed | Window ends | Financial years ending in the window | Risks to label |
|---|---|---|---|---|
| rossari | 23 Jul 2020 | 23 Jul 2022 | 2020-21, 2021-22 | customers, plant |
| chemcon | 1 Oct 2020 | 1 Oct 2022 | 2020-21, 2021-22 | customers, plant, imports |
| anupam | 24 Mar 2021 | 24 Mar 2023 | 2020-21, 2021-22 | customers, imports |
| laxmi | 25 Mar 2021 | 25 Mar 2023 | 2020-21, 2021-22 | plant, imports |
| clean_science | 19 Jul 2021 | 19 Jul 2023 | 2021-22, 2022-23 | customers, plant, imports |
| ami | 14 Sep 2021 | 14 Sep 2023 | 2021-22, 2022-23 | customers, imports |
| aether | 3 Jun 2022 | 3 Jun 2024 | 2022-23, 2023-24 | customers, plant, imports |
| archean | 21 Nov 2022 | 21 Nov 2024 | 2022-23, 2023-24 | customers, plant |

In `outcomes.csv`, write the risk types as `few_customers`, `one_plant` and `imported_materials`.

## Starting shares for the customer rule

These come from the last full financial year in each RHP. The page is the PDF page.

| Company id | Customer group | Share of revenue | Year | Page |
|---|---|---|---|---|
| rossari | top 10 | 53.72% | 2019-20 | 29 |
| chemcon | top 5 | 59.35% | 2019-20 | 29 |
| anupam | top 10 | 86.65% | 2019-20 | 38 |
| clean_science | top 10 | 47.90% | 2020-21 | 25 |
| ami | top 5 | 44.43% | 2020-21 | 32 |
| aether | top 20 | 73.50% | 2020-21 | 30 |
| archean | top 10 | 61.99% | 2021-22 | 32 |

## Where to look

On NSE and BSE, read the announcements between the two dates, the annual reports for the years in the table, and the transcripts of investor calls. Ami Organics now trades as Acutaas Chemicals, with the NSE symbol ACUTAAS.

These annual reports were opened and match the year shown.

- [Rossari 2020-21](https://www.bseindia.com/bseplus/AnnualReport/543213/69796543213.pdf)
- [Anupam 2020-21](https://www.bseindia.com/bseplus/AnnualReport/543275/72073543275.pdf)
- [Anupam 2021-22](https://nsearchives.nseindia.com/corporate/ANURAS_16082022200903_ARILSLDSTX20220816045IntimationofAnnualReport.pdf)
- [Clean Science 2021-22](https://www.bseindia.com/bseplus/AnnualReport/543318/73640543318.pdf)
- [Clean Science 2022-23](https://www.bseindia.com/xml-data/corpfiling/AttachHis/41343db6-32af-4659-bec8-bc413ebfadd5.pdf)
- [Ami 2021-22](https://www.bseindia.com/bseplus/AnnualReport/543349/73777543349.pdf)
- [Laxmi 2020-21](https://www.bseindia.com/xml-data/corpfiling/Attachhis/4c0e58a0-e9b3-462c-bf63-d0251e632432.pdf)
- [Laxmi 2021-22](https://bseindia.com/xml-data/corpfiling/AttachHis/d6e7003a-7f5b-4453-b4ba-4052b81d0a2b.pdf)
- [Rossari 2021-22](https://www.rossari.com/wp-content/uploads/2022/06/Annual-Report-2021-22.pdf)
- [Chemcon 2020-21](https://cscpl.com/wp-content/uploads/investors-relations/financial-informations/Annual-Report-2020-21.pdf)
- [Archean 2023-24](https://www.archeanchemicals.com/investor-relations/admin/assets/products/Archean%20Chemical%20AR%202023-24.pdf)

These links came from a web search and have not been opened.

- [Chemcon annual reports page](https://www.cscpl.com/annual-report.php)
- [Aether investor page](https://aether.co.in/investor-relations/)
- [Archean annual reports page](https://www.archeanchemicals.com/investor-relations/annual-report/)

No direct links were found for Chemcon 2021-22, Ami 2022-23, Aether 2022-23 and 2023-24, or Archean 2022-23.

Read this call transcript too, because it could not be downloaded by a script.

- [Chemcon, 30 May 2022](https://nsearchives.nseindia.com/corporate/CHEMCON_03062022185901_Transcript300522uploaded030622.pdf)

## Second person

After the 19 labels are done, run `python -m risktwin sample --size 8`. Send the second person only the file it writes, along with the rules, this worklist and `outcome_evidence.md`. When they have filled in `outcome` and `labeller`, run `python -m risktwin agreement second_labels.csv`. Discuss each disagreement and correct the row in `outcomes.csv` if the first label was wrong.

## Test RHPs for scoring Claude

Choose two specialty chemicals RHPs that are not in `data/readings`. Do not use Tatva Chintan or Chemplast Sanmar, because they were read while the risk types were being chosen. Neogen Chemicals (April 2019) and J.G. Chemicals (February 2024) are two options on SEBI's website.

One person reads the Risk Factors section and lists every risk of the three types in `data/gold/neogen.csv`, with the columns `number`, `start_page` and `risk_type`. `start_page` is the PDF page where the risk begins. Finish this file before looking at Claude's answer. Then run `python -m risktwin read neogen.pdf --company neogen`, do the same for the other RHP, and run `python -m risktwin evaluate`.
