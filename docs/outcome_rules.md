# Outcome rules

Agree these rules before anyone labels an outcome. If you change a number, change it in `risktwin/rules.py` too. After labelling starts, do not change the rules without labelling every company again.

## The 24 months

An event counts if it happened between the listing date and the same date two years later. Use the date of the event. For a figure in an annual report, use the last day of that financial year.

## The three answers

"Came true" means that a filing shows the event below. "Did not" means that a filing shows it did not happen. "Not found" means that the filings you read do not settle the question. If filings are only silent, the answer is "not found".

Use company filings on NSE or BSE and the company's own annual reports. A news article can help you find a filing, but it cannot be the source.

## Few large customers

This came true if either of these happened.

- A filing says that the company lost one of its top customers.
- The revenue share of the customer group named in the RHP fell by 10 percentage points or more, and sales to that group also fell in rupees.

Compare the same group on both sides, such as top 10 with top 10. Start from the last full financial year in the RHP. End with a financial year that closed between listing and the end of the 24 months. If more than one such year qualifies, check each, and record the first one that meets the rule.

The 10-point limit is a proposal for the team to accept or change. The rupee condition is there because a share can fall when other customers grow. For example, if a group's share falls from 60% to 45% while revenue doubles from ₹100 crore to ₹200 crore, sales to the group rise from ₹60 crore to ₹90 crore. That company has not lost its customers.

The answer is "did not" if the shares are published and the rule is not met. If a later filing does not publish the share, the answer is "not found".

## Dependence on one plant

This came true if a filing reports a shutdown, a fire or a regulatory closure that stopped production at the plant. If the RHP describes several plants in one town, a stoppage at any of them counts. Planned maintenance does not count. A general COVID-19 lockdown does not count either, because it affected every company.

The answer is "did not" only if a filing says that production ran without such an interruption.

## Imported raw materials

This came true if a filing says that a shortage, delay, restriction or price rise in imported materials, or in shipping them, cut the company's production, sales or margins. The filing must connect the import problem with the effect on the company. A fall in margins with no stated cause does not count.

Freight costs and material prices rose for much of the industry in 2021 and 2022. Many companies may therefore get "came true" for the same reason, and the report says that shared events can affect many companies at once.

The answer is "did not" only if a filing says that imports arrived normally or that import costs did not hurt the company.

## Columns in outcomes.csv

Each company and risk type gets one row. `outcome` is `came_true`, `did_not` or `not_found`. `labeller` is the name of the person who decided.

For `came_true`, fill in `event_date`, `source_title`, `source_url`, `source_page` and `source_quote`. For `did_not`, fill in the same source columns. If you used the customer share rule, fill in `share_before`, `share_after`, `revenue_before` and `revenue_after` in place of the quote. Write shares as percentages and revenue in ₹ crore, where 1 crore is 10 million. For `not_found`, use `note` to say which filings you read.

`python -m risktwin status` reports any row that breaks these rules.
