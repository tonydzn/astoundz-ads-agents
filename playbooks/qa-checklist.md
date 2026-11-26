# QA checklist (A12)

Result format: **PASS**, **PASS WITH NOTES** or **BLOCK**, with ✅/❌ per item and the fix for every ❌.

## All platforms
- [ ] Client and account ID are correct (no cross-client mix-up)
- [ ] Status is paused/draft until approval
- [ ] Naming follows `playbooks/naming-conventions.md`
- [ ] Budget: daily × remaining days + all other live spend ≤ `monthly_cap_usd`
- [ ] Geo, language and schedule match the approved plan
- [ ] Final URLs return 200, load on mobile, and match the ad's promise
- [ ] UTMs and click-ID capture follow `playbooks/utm-and-events.md`
- [ ] Conversion tracking verified by A7 (green) for the optimization event
- [ ] Copy: spelling, character limits, no prohibited claims (guarantees, unverified "#1"), no personal-attribute language
- [ ] Brand voice and "words to avoid" from `context.md` respected
- [ ] Regulated vertical check (legal, health, finance, real estate, employment)

## Google Ads
- [ ] Networks: Search Partners / Display opt-in matches the plan
- [ ] Location option: *Presence* (not *Presence or interest*) for local businesses
- [ ] Bid strategy and target match the plan; only primary conversions used as goals
- [ ] Negatives applied (campaign and shared lists); no negative blocks a core keyword
- [ ] RSAs: at least 1 per ad group, ad strength Good+; sitelinks, callouts and snippets present
- [ ] PMax: brand exclusions, URL expansion decision, asset group themes

## Meta Ads
- [ ] **Special Ad Category** set if housing, employment, credit/financial or social issues/politics
- [ ] **Budget in cents is correct** ($X.XX × 100)
- [ ] Optimization event = the plan's event; attribution setting documented
- [ ] Exclusions (customers, recent converters) applied
- [ ] Instant form: privacy policy URL, qualifying questions, CRM connection tested

## TikTok Ads
- [ ] Budgets at or above the platform minimums
- [ ] 9:16 video, captions, safe zones respected, ad text ≤ 100 characters
- [ ] Spark Ads: authorization on file and not expired
- [ ] Commercial-use music only

## Landing pages (A19)
- [ ] Built from an approved master template; no broken Divi modules
- [ ] **Test form submission reaches the CRM** with UTMs and click IDs
- [ ] Mobile layout reviewed; PageSpeed mobile acceptable (target ≥ 70)
- [ ] Rank Math noindex for paid-only pages
- [ ] Cookie banner present; privacy policy linked
- [ ] Phone number clickable (`tel:`) where relevant

## n8n workflows
- [ ] Credentials stored in the n8n vault, none hard-coded
- [ ] Error handling: failure notifies the manager
- [ ] Workflow exported to `n8n/workflows/` and committed
- [ ] Tested with sample data before going live
