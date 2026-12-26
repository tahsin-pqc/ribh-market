# Price batches

**Read this before you run a price batch, not after you have broken one.** A batch is: read
product pages, write the parsed prices into `data/*.json`, rebuild, run the checks, commit.

## Rules a batch must not break

1. **The price comes from the buy box, never from the top of the page.** Noon's ad-landing pages
   print the advertised item's price above the breadcrumb, and that number belongs to a different
   product. The tracked product's price is the one in the buy box after the `إعلان` label, beside
   the seller line. If the buy box does not parse, the page stays unverified: an unread page is a
   gap we can come back to, a guessed price is a lie on a live page.
2. **One history file per day**, `data/history/YYYY-MM-DD.json`, written from the prices published
   that day. After applying a batch:
   `SNAPSHOT_DATE=$(date -u +%F) python3 .github/scripts/snapshot.py`
3. **Never sync "the newest file in `data/history`".** It targets the wrong day the moment a day is
   missing, and check rule 6 then goes green on the mistake instead of catching it.
4. **Never delete a day's file to make a check pass.**
5. **A day with no batch stays absent.** An absent day is honest; a borrowed day is not.

6. **Clear a price only after two separate readings agree.** A page that comes back without a buy
   box is not evidence that the product is gone: it is evidence that we could not read it. Reading
   N53386811A on 19 December returned an empty body on the fast wait and a full page with 84 prices
   on a full load, from the same browser. So a listing is marked unavailable only when two readings
   taken in different batches both show the merchant saying it is unavailable and neither shows a
   buy box. Until then the old price stays, with its old date, which the freshness line already
   states plainly.

   The two directions are not equal, and the rule follows the asymmetry: keeping a stale price for
   a few hours costs a reader a moment of confusion, and wrongly clearing a live price costs a sale.
   When the two readings disagree, the conservative reading wins: keep the price.

7. **A past day is closed.** `snapshot.py` refuses to write a file whose date is not today unless
   `SNAPSHOT_ALLOW_PAST=1` is set for a deliberate repair. Rewriting yesterday would let a deploy
   change what a reader was told yesterday, and every claim on the site rests on those dates being
   real. Within today the file is rewritten as each batch lands, because today is not closed yet.

8. **A day before 21 December 2026 is a published price, not a reading.** The files written on 16
   to 20 December recorded the whole catalogue every day, so their dates say when a price was
   published, not when that product was read. The pages must say so instead of calling those rows
   readings: `static.py` holds `REAL_READINGS_FROM = "2026-12-21"`, labels every earlier row
   «سعر منشور» in the history table, and states the difference in the history caption. Those files
   are never deleted and never rewritten, because what was actually read on those days cannot be
   reconstructed and a cleaner-looking history would be the same lie as the stamp. From 21 December
   the file only ever holds readings, which rule 7 enforces.

9. **The daily job records the catalogue, the fires record the readings.** `state.py` writes
   `data/state/YYYY-MM-DD.json.gz` (about 270 KB, a third of the plain size): every product the site publishes, the price it showed, and the day
   that price was last read. `snapshot.py` writes `data/history/YYYY-MM-DD.json`: only the products
   read that day. The two counts are not comparable and must never be read as one. The history file
   held 8,808 Egypt rows on 20 December because it was a stamp; on 22 December it holds a handful
   because a handful were read. Nothing collapsed: the stamp stopped. The files are gzipped; a
   reader must accept both shapes because the plain ones written before the switch are still on
   disk. `state.load_state()` does that and is the way to open them.
10. **A short file fails loudly.** `state.py` refuses to write a state file under 90% of the previous
   day's count, and `snapshot.py` refuses a history file with no readings or under half of the last
   reading day, exiting non-zero without writing. A mid-day batch says `SNAPSHOT_PARTIAL=1` because
   it is partial by design; the nightly job never does. A file that looks valid is worse than a
   failed run.

11. **A price older than 120 days is not printed.** `PRICE_MAX_AGE_DAYS` in `static.py` sends
   any product whose last read is older than 120 days to «السعر عند المتجر» with the link out, instead
   of a number nobody has checked in a fortnight. 120 days is the display line, chosen because the 160-a-day rotation takes 119 days and can hold it; the three-day line in
   `~/rebh-queue-rules.md` governs promotion, and the two answer different questions. The state file
   records each product as `priced` or `store` rather than leaving the number missing, so the counts
   can be reported: on 22 December, 18,968 priced and 13 already at the store.

12. **`ops/refresh-queue.txt` is how another pipeline asks for one product now.** One SKU per line,
   written by whatever is about to render a clip, a post or a pin that links to that product. The next
   price fire reads every SKU in the file before anything else, then deletes the lines it read. It is a
   request for a re-read, not a price: the fire still reads the buy box, still applies the guards, and
   still parks a product that has no readable price. On 24 December a 17:00 video was held because the
   page it linked to, `/p/eg/N70012463V/`, still carried 495 from an 18 December reading while noon had
   435; the noon batch had that product in its rotation but had not reached it, and the file exists so
   the pipeline can pull one product forward instead of waiting its turn.

13. **`ops/refresh-status.json` says when a price was last actually re-read.** The sweep writes it
   at the end of every fire: the date and hour it ran, how many products it verified that day, and
   `status` (`ok` or `failed` with a note). A reader that finds a `date` that is not today knows no
   refresh has run today yet, and a `status` of `failed` says the refresh broke rather than that the
   catalogue is calm. It is the marker the publishing slots and the health check read, so a slot can
   skip for the right reason instead of quietly. The daily `static.yml` rebuild runs at 07:40 Cairo,
   after the first sweep and before the 09:00 posts; the freshness guard treats "nothing verified
   today" as the clock, not a fault, until 09:00 Cairo and as a broken process after it.

14. **A refresh request can arrive as a GitHub issue.** The content lane can read this repository and
   open issues but cannot write files here, so `ops/refresh-queue.txt` is only half the channel. An open
   issue whose title starts with `refresh:` and names SKUs (title or body, one per line or separated)
   is a request to verify exactly those products before the next post. The sweep reads them with
   `.github/scripts/refresh_issues.py list`, reads the products in the browser, then answers with
   `... done --issue N --verified YYYY-MM-DD --url <live page>`, which comments the date and closes the
   issue. An issue is closed only when its SKU carries that day's check on the live page; a SKU that
   cannot be read keeps its issue open and is named in the fire report.

## Order of operations

```sh
# 1. apply the parsed prices into data/eg.json and data/ae.json
# 2. record the day these prices belong to
SNAPSHOT_DATE=$(date -u +%F) python3 .github/scripts/snapshot.py
# 3. rebuild and check
python3 .github/scripts/static.py
python3 .github/scripts/chunks.py
python3 .github/scripts/build.py
python3 .github/scripts/check_prices.py
python3 .github/scripts/guard_prices.py
```

## When a rule changes

A new rule applies from the moment it exists. Past data is not rewritten to match it. If an earlier
decision would have gone differently under the new rule, the fix is a fresh reading, not a
retroactive edit: read the page again and let the new reading move the price and its date forward.

On 19 December the two-reading rule arrived after five listings had already been cleared on a single
reading. Restoring their old prices would have moved their verification dates backwards, and the
freshness guard refused the build, correctly. They stayed as read, and the next batch re-reads them:
a buy box brings the price back with that day's date, and no buy box confirms the clear on two
readings. That is also what keeps the price history worth trusting, since a history that gets edited
whenever a rule changes cannot tell anyone what was true on a given day.

## Why these rules exist

On 19 December the daily snapshot job wrote `data/history/2026-12-19.json` at 02:20 UTC and a later
batch deleted it. The batch after that synced "the newest file", which was the 18th, so the 18th
carried 19 December prices for the rest of the day, and check rule 6 stayed green because it compares
the published price with that same file. The file was rebuilt the same day. Rules 2 to 5 above remove
the mechanism rather than the symptom.

Rule 1 came from the same morning: eight prices were briefly written from the top of the page, one of
them turning a 4,750-pound Magic Mouse into 1,149 pounds, which was the HP mouse in the ad block
above it. Nothing wrong reached a live page, because the buy-box values were checked before the
commit.
