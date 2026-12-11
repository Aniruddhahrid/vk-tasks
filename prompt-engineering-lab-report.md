## Zero-shot vs few-shot

Task: classify customer feedback about an AI product into POSITIVE, NEGATIVE or NEUTRAL. Three labels, five test inputs, one run each at temperature 0.

Zero-shot system prompt:

```
Classify the sentiment of customer feedback about an AI product.
Respond with exactly one word: POSITIVE, NEGATIVE, or NEUTRAL.
```

Few-shot system prompt, same instruction plus four examples:

```
Classify the sentiment of customer feedback about an AI product.
Respond with exactly one word: POSITIVE, NEGATIVE, or NEUTRAL.

Examples:
Input: "This saved me 3 hours today, absolutely love it"
Output: POSITIVE

Input: "It works sometimes but crashes randomly, very frustrating"
Output: NEGATIVE

Input: "Does what it says, nothing more nothing less"
Output: NEUTRAL

Input: "Tried it for 5 minutes and gave up, complete waste of time"
Output: NEGATIVE
```

| input | expected | zero-shot | few-shot |
|---|---|---|---|
| The agent keeps forgetting context between sessions | NEGATIVE | NEGATIVE | NEGATIVE |
| Exactly what I needed for my workflow | POSITIVE | POSITIVE | POSITIVE |
| It's okay I guess, gets the job done | NEUTRAL | NEUTRAL | NEUTRAL |
| Wow, three weeks and still waiting. Truly world-class support. | NEGATIVE | NEGATIVE | NEGATIVE |
| Does exactly what the docs promise, no surprises | POSITIVE | POSITIVE | NEUTRAL |

Zero-shot scored 5/5. Few-shot scored 4/5.

Adding examples made the model worse, on exactly one input, and the reason is visible in the prompts. The neutral example I wrote is "Does what it says, nothing more nothing less", and the input it got wrong is "Does exactly what the docs promise, no surprises". Both open with "does what", both are flat in tone, and the model matched on wording rather than on sentiment. The phrase "no surprises" reads as mild approval to a person and as a shrug to a pattern matcher. One caveat worth stating: at n=1 per input this is a single observation, not a measured effect, and a five input test set is too small to call few-shot worse in general. What it does show is that examples teach surface patterns as readily as they teach the task, and a badly chosen example can cost you an input you were already getting right.

The other four inputs were unaffected, including the sarcastic one about waiting three weeks, which both prompts labelled NEGATIVE. That one is worth noting because a small local model handling sarcasm correctly with no examples is not something I expected.

## Chain of thought

Three problems with checkable numeric answers. Each was run twice, once with a prompt that demands only the number and once with a prompt that demands working.

Direct:

```
Answer with only the final number, nothing else.
```

Step by step:

```
Think step by step and show every calculation.
End your reply with exactly one line: FINAL: <number>
```

| problem | expected | direct | step by step |
|---|---|---|---|
| 240 mangoes at 35 each, 15% spoil, rest sold at 52, profit | 2208 | 988 | 2184 |
| 195 km, 6:15 to 9:45 with a 15 minute halt, average running speed | 60 | 78 | 60 |
| 50000 grows 12%, falls 10%, grows 20% | 60480 | 57200 | 60480 |

Direct scored 0/3. Step by step scored 2/3.

The three direct replies, complete:

```
988
```

```
78
```

```
57200
```

The mango problem, step by step, complete:

```
Step 1: Calculate the total cost of buying the mangoes.

- Total number of mangoes = 240
- Cost per mango = 35 rupees
Total cost = 240 \* 35 = 8400 rupees

Step 2: Determine how many mangoes are spoiled and thrown away.

- Percentage of spoiled mangoes = 15%
Number of spoiled mangoes = 15% of 240 = (15/100) \* 240 = 36

Step 3: Calculate the number of mangoes left after spoilage.
Number of good mangoes = Total mangoes - Spoiled mangoes
Number of good mangoes = 240 - 36 = 204

Step 4: Calculate the total revenue from selling the remaining mangoes.

- Selling price per mango = 52 rupees
Total revenue = Number of good mangoes \* Selling price per mango
Total revenue = 204 \* 52 = 10584 rupees

Step 5: Calculate the profit by subtracting the total cost from the total revenue.
Profit = Total revenue - Total cost
Profit = 10584 - 8400 = 2184 rupees

FINAL: 2184
```

The train problem, step by step, complete:

```
To find the average running speed of the train, we need to follow these steps:

1. **Calculate the total travel time:**
   - The train leaves at 6:15 AM and arrives at 9:45 AM.
   - From 6:15 AM to 9:45 AM is 3 hours and 30 minutes.
2. **Convert the total travel time into hours:**
   - 3 hours and 30 minutes = 3 + (30/60) = 3.5 hours
3. **Subtract the halt time from the total travel time:**
   - The train has a 15-minute halt at Lonavala.
   - Convert 15 minutes to hours: ( \frac{15}{60} = 0.25 ) hours
   - Subtract the halt time from the total travel time: ( 3.5 - 0.25 = 3.25 ) hours
4. **Calculate the average running speed:**
   - Distance covered is 195 km.
   - Time excluding the halt is 3.25 hours.
   - Average speed = Total distance / Time
   - ( \text{Average speed} = \frac{195 \text{ km}}{3.25 \text{ hours}} )
5. **Perform the division:**
   - ( \frac{195}{3.25} = 60 ) km/h

Therefore, the average running speed of the train is 60 km/h.

FINAL: 60
```

The investment problem, step by step, complete:

```
Let's calculate this step by step.

**Step 1: Calculate the value after Year 1**

- Initial amount = 50,000 rupees
- Growth rate for Year 1 = 12%

\[ \text{Value after Year 1} = 50,000 + (50,000 \times 0.12) = 50,000 + 6,000 = 56,000 \]

**Step 2: Calculate the value after Year 2**

- Value at start of Year 2 = 56,000 rupees
- Decrease rate for Year 2 = 10%

\[ \text{Value after Year 2} = 56,000 - (56,000 \times 0.10) = 56,000 - 5,600 = 50,400 \]

**Step 3: Calculate the value after Year 3**

- Value at start of Year 3 = 50,400 rupees
- Growth rate for Year 3 = 20%

\[ \text{Value after Year 3} = 50,400 + (50,400 \times 0.20) = 50,400 + 10,080 = 60,480 \]

FINAL: 60480
```

This is the clearest result in the lab. The direct prompt got nothing right, and not marginally: 988 against a true answer of 2208, 78 against 60, 57200 against 60480. Asked for one number and nothing else, the model produced a number shaped guess with no working to check, and there was no way to tell a lucky answer from an unlucky one.

Step by step fixed two of three, and the one it missed is the interesting case. Look at the mango chain: every step is correct, the cost is right, 15% of 240 is right, 204 remaining is right, and then step 4 states 204 times 52 equals 10584 when it equals 10608. The reasoning structure was perfect and the arithmetic inside it was wrong, which produced a confident, well formatted, wrong answer. That is the failure mode worth knowing about, because a wrong answer wrapped in five correct looking steps is harder to catch than a wrong answer on its own. Chain of thought buys you structure and intermediate values you can audit, not arithmetic you can trust.

## Structured output

The task: pull a payment record out of messy invoice text and return it as JSON against a fixed schema. Five inputs, temperature 0, two prompts compared.

Naive prompt:

```
Extract the vendor, date, amount and currency from this text as JSON.
```

Schema prompt:

```
Extract a payment record from the text.
Return ONLY valid JSON. No markdown fences, no commentary.

Schema:
{
  "vendor_name": string or null,
  "invoice_date": "YYYY-MM-DD" or null,
  "amount": number or null,
  "currency": "INR" | "USD" | "EUR" | null,
  "payment_status": "paid" | "unpaid" | "partial" | "unknown"
}

Rules:
- Dates are DD/MM/YYYY unless the day cannot be a day
- amount is the final total payable, never the subtotal
- amounts written in words must be converted to digits
- use null, never "N/A" or "not provided"

Example input:
Invoice 88 from Deshmukh Hardware, 14/07/2025, Rs 2,300, fully paid.

Example output:
{"vendor_name": "Deshmukh Hardware", "invoice_date": "2025-07-14", "amount": 2300, "currency": "INR", "payment_status": "paid"}
```

| measure | naive | schema |
|---|---|---|
| replies that parse as JSON | 0/5 | 5/5 |
| replies with the correct five keys | 0/5 | 5/5 |
| values correct | 0/5 | 5/5 |

Naive, all five replies, complete:

````
```json
{
  "vendor": "Sharma Textiles Pvt Ltd",
  "date": "03/04/2025",
  "amount": "1,24,500",
  "currency": "Rs"
}
```
````

````
```json
{
  "vendor": "Brightline Electricals",
  "date": "18 Feb 2026",
  "amount": "10148",
  "currency": "USD"  // Assuming USD as the currency since it's not specified in the text
}
```
````

````
```json
{
  "vendor": "Nandini Rao",
  "date": "2026-01-07",
  "amount": 1250,
  "currency": "USD"
}
```
````

````
```json
{
  "vendor": "",
  "date": "January",
  "amount": "Seventy Two Thousand",
  "currency": "Rupees"
}
```
````

````
```json
{
  "vendor": "Kiran Traders",
  "date": "31/12/2025",
  "amount": 45000,
  "currency": "INR"
}
```
````

Schema, all five replies, complete:

```
{"vendor_name": "Sharma Textiles Pvt Ltd", "invoice_date": "2025-04-03", "amount": 124500, "currency": "INR", "payment_status": "paid"}
{"vendor_name": "Brightline Electricals", "invoice_date": "2026-02-18", "amount": 10148, "currency": "INR", "payment_status": "unpaid"}
{"vendor_name": "Nandini Rao", "invoice_date": "2026-01-07", "amount": 1250, "currency": "USD", "payment_status": "paid"}
{"vendor_name": null, "invoice_date": null, "amount": 72000, "currency": "INR", "payment_status": "unpaid"}
{"vendor_name": "Kiran Traders", "invoice_date": "2025-12-31", "amount": 45000, "currency": "INR", "payment_status": "partial"}
```

The naive prompt produced zero parseable replies, and every one of the five failed the same way, wrapped in a json fence. That alone would be fatal in any pipeline, since `json.loads` throws before you get to look at the content.

The failures underneath the fences were worse. The naive prompt returned four keys instead of five, so `payment_status` was simply absent. It guessed `"currency": "USD"` for an invoice carrying the GSTIN 27AABCS1429P1ZV, which is an Indian GST number and cannot belong to a dollar invoice. It wrote a comment into the JSON body explaining the guess, which no parser accepts. On the fourth input it returned the literal string `"Seventy Two Thousand"` where a number belonged, and `"January"` as a date.

The schema prompt fixed all of it, and it is worth being precise about why. The date 03/04/2025 became 2025-04-03 because the prompt stated the DD/MM convention. The amount 10148 was chosen over the subtotal 8,600 because the prompt said never the subtotal. "Seventy Two Thousand" became 72000 because the prompt said convert words to digits. `payment_status` came back `partial` on the Kiran Traders input because the text said partially paid with 20,000 pending. None of that is the model being cleverer, it is the model being told. The one example I supplied also did real work, since it shows the exact shape including `null` placement.

The honest caveat: five inputs is a small set, and every schema reply being correct means I have no error left to study. If I ran twenty inputs I would expect the subtotal rule to be the one that breaks first, because it depends on the model distinguishing two numbers that both look like totals.

## Two other things that showed up

The system prompt comparison was the most dramatic result of the day, though it is qualitative rather than scored. With "You are a helpful assistant." the model wrote roughly 250 words of hedged explanation, four numbered points, a bulleted sublist and a summary paragraph. With a system prompt specifying the role, three constraints, a verdict vocabulary and an output format, the same question got two lines:

```
VERDICT: INCORRECT
EXPLANATION: An AI agent can perform various tasks beyond chatting, whereas a chatbot specifically handles text-based conversations.
```

Same model, same question, same temperature. The difference was entirely in the instructions.

Format compliance is not free though. The production code review prompt specified exactly four fields, SUMMARY, ISSUES, SEVERITY and RECOMMENDATION, and the model produced all four correctly and then appended an unrequested "Example of improved code:" block with a rewritten function. Useful output, wrong format, and a downstream parser expecting four fields would have choked on it. Few-shot examples of the exact format hold better than a description of the format.

The XML delimiter test was the mildest. Without delimiters the model still summarised the function correctly and caught the missing error handling. With `<code>` and `<instructions>` tags it caught the string concatenation injection risk instead, which is the more serious bug of the two. Both were usable. The tags changed which bug it noticed, not whether it noticed one.

## Limitations

Five test inputs per task, one run each at temperature 0, so there is no measurement of run to run consistency and the few-shot regression rests on a single case. A 7B parameter local model is small, and the chain of thought arithmetic slip is the kind of error a larger model would likely not make, so the 0/3 direct score should not be read as a property of chain of thought in general. The structured output result is the one I would expect to hold up, because it depends on rules stated in the prompt rather than on model scale.
