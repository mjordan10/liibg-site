# LIIBG blog: publishing rules

Three new posts a day, each on an unused topic from content/topics.md.

1. Pull, then read content/topics.md and content/published.tsv.
2. Stop if published.tsv already has 3 rows dated today.
3. Take the next unused topic ids. If fewer than 3 are left, add 20 new topics in the
   same sections first, none overlapping a used title.
4. Write each draft to content/drafts/<slug>.json (slug, title, description, summary,
   topic_id, body_html) and run: python3 -I tools/publish_post.py content/drafts/<slug>.json
   It refuses duplicates, rule hits, short bodies and pages without the analytics tag.
   Fix the draft, never the script.
5. Commit and push to main. After the deploy, check each new URL loads and carries
   the analytics tag, then submit the URLs to IndexNow.

Posts are educational: 450 to 900 words for people who plan small-cap IPO roadshows.
No specific company, offering, ticker or price; no forecasts; no recommendations;
no results or testimonials; no phone numbers.
