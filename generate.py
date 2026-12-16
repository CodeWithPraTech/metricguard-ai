"""Build a synthetic KPI-routing benchmark. Every split has different question frames."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRAMES = {
    "relative_change": [
        "What is the percentage growth in {m}?",
        "Compute the relative change in total {m} since last month.",
        "How much did {m} rise or fall as a percent of the original figure?",
        "Measure growth in {m} relative to the earlier value.",
        "Check the month-over-month percentage change in {m}.",
        "By what percent has the total for {m} changed since the prior period?",
        "Audit the growth rate of the {m} count.",
        "Find the percent increase or decrease in overall {m}.",
        "How fast did total {m} grow in percentage terms?",
        "Express the shift in {m} as a percentage of the starting amount.",
        "Compare current {m} with the old figure and report percentage growth.",
        "What was the relative lift in the volume of {m}?",
    ],
    "point_change": [
        "How many percentage points did the {m} rate move?",
        "Calculate the point change between the old and new {m} percentages.",
        "What is the absolute gap in percentage points for the {m} rate, keeping the sign?",
        "Subtract the previous {m} rate from the latest one in points.",
        "Measure the percentage-point shift in the rate of {m}.",
        "Show the signed difference in {m} rates, in points.",
        "Audit the {m} rate movement in pp.",
        "How many points separate the two {m} percentages, new minus old?",
        "State the point difference for the {m} rate.",
        "Report the {m} rate change in units of percentage points.",
        "How far up or down did the share of {m} move in points?",
        "Express the latest {m} rate minus the old rate in pp.",
    ],
    "pooled_rate": [
        "Find the overall {m} rate across both segments.",
        "Combine the two groups to calculate a pooled {m} percentage.",
        "What is the weighted average rate of {m} across branches?",
        "Merge both groups before calculating the {m} rate.",
        "Calculate one {m} rate for the whole population.",
        "Weight the {m} rates by each group's sample size.",
        "What percentage of all observations across both cohorts are {m}?",
        "Report the combined {m} conversion rate.",
        "Compute the aggregate {m} rate for the two sites together.",
        "Give me a single pooled rate for {m} in both regions.",
        "Treat the two samples as one and find the overall share of {m}.",
        "How high is the {m} rate after combining both customer groups?",
    ],
    "rate_growth": [
        "Calculate relative growth in the {m} rate.",
        "How much did the {m} conversion rate increase in relative terms?",
        "Find the percentage change in the {m} rate compared with its previous level.",
        "Check the relative lift in the rate of {m}.",
        "Measure growth of the {m} rate relative to the original rate.",
        "What percent higher or lower is the new {m} rate than the old rate?",
        "Calculate the proportional change in the share of {m}.",
        "Show percentage growth of the {m} conversion rate.",
        "Compare {m} rates as a relative percent change.",
        "What is the relative improvement in the percentage of {m}?",
        "By what percentage did our {m} rate grow versus the initial rate?",
        "Report the lift in the {m} rate as a fraction of its baseline, in percent.",
    ],
    "share": [
        "What percentage of the total are {m}?",
        "Report the share of {m} within this sample.",
        "Calculate {m} as a proportion of the full count.",
        "Find the percentage represented by {m} in this cohort.",
        "What fraction of the entire population consists of {m}, in percent?",
        "Compute the part-to-whole percentage for {m}.",
        "Show the contribution of {m} to the total as a percent.",
        "What percent of all records are {m}?",
        "Measure the proportion of {m} among all cases.",
        "What share of this batch comes from {m}?",
        "Express the number of {m} as a percentage of all observations.",
        "How large a fraction of this group is accounted for by {m}?",
    ],
    "margin": [
        "Calculate gross margin on {m}.",
        "What percentage of sales for {m} is gross profit?",
        "Find the profit margin for {m} using revenue as the denominator.",
        "How much revenue from {m} remains after direct costs, as a percent of sales?",
        "Report gross profit divided by selling price for {m}.",
        "Audit the gross margin percentage of {m}.",
        "Show earnings from {m} as a fraction of revenue after direct costs.",
        "What share of the sale price for {m} remains as gross profit?",
        "Measure profitability of {m} as gross profit over revenue.",
        "Compute the sales margin for {m}.",
        "For every dollar of revenue on {m}, what percentage is gross profit?",
        "Check the margin earned on {m} as a percentage of the price charged.",
    ],
    "markup": [
        "Calculate the markup on {m}.",
        "What is the profit on {m} as a percentage of cost?",
        "How far above cost is the selling price of {m}, in percent?",
        "Find the percentage premium over purchase cost on {m}.",
        "Compute gross profit divided by direct cost for {m}.",
        "Audit the price markup for {m} against its cost base.",
        "What percent was added to the cost of {m} to get the sale price?",
        "Show earnings on {m} relative to the acquisition cost.",
        "Calculate the mark-up percentage for {m}.",
        "What is the uplift over the cost price of {m} in percent?",
        "For every dollar spent acquiring {m}, what is gross profit as a percentage of that cost?",
        "Check the markup applied to the purchase price of {m}.",
    ]
}
METRICS = ['orders','renewals','conversions','bookings','returns','purchases','signups','leads',
           'cancellations','subscriptions','visits','referrals','invoices','deliveries','tickets',
           'clicks','upgrades','refunds','applications','payments','transactions','enrolments',
           'complaints','shipments','appointments','registrations','claims','activations',
           'trials','downloads','redemptions','reservations','sales','enquiries','sessions','reorders']
PREFIXES = ['','For the board report, answer this. ', 'Finance wants a check. ', 'For our dashboard, ',
            'Before the review, ', 'Please verify this KPI. ', 'For the monthly update, ']
PROMPT = "Choose one formula. Return only its name from " + ", ".join(FRAMES) + ". Request: "

def build():
    rng = random.Random(1642)
    folder = ROOT / 'data'
    folder.mkdir(exist_ok=True)
    seen = set()
    for split, ids in [('train',range(8)),('validation',range(8,10)),('test',range(10,12))]:
        rows = []
        for label, frames in FRAMES.items():
            for frame in ids:
                for metric in METRICS:
                    question = rng.choice(PREFIXES) + frames[frame].format(m=metric)
                    assert question not in seen
                    seen.add(question)
                    rows.append([PROMPT+question,label])
        rng.shuffle(rows)
        with (folder / (split+'.csv')).open('w', newline='',encoding='utf-8') as f:
            writer = csv.writer(f,lineterminator='\n')
            writer.writerow(['instruction','response'])
            writer.writerows(rows)
        print(split,len(rows))
    (folder/'schema.json').write_text(json.dumps({'prefix':PROMPT,'labels':list(FRAMES)},indent=2))

if __name__ == '__main__':
    build()
