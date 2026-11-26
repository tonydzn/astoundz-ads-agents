# Server-side tracking setup (M4)

Owner: A7 `tracking-measurement`. Standard: `playbooks/utm-and-events.md`.

## Architecture
```
Browser (web GTM + consent banner)
   └── sends events with event_id ──► Server GTM container (https://data.client.com)
                                          ├── GA4
                                          ├── Google Ads conversions + Enhanced Conversions
                                          ├── Meta Conversions API (dedup with the pixel via event_id)
                                          └── TikTok Events API (dedup with the pixel via event_id)
CRM (qualified / won) ──► n8n workflow 6 ──► offline conversions to Google, Meta and TikTok
```

## Steps per client
1. Create a server container in GTM; host it on **Google Cloud Run** or a managed host (e.g. Stape).
2. Map a first-party subdomain (`data.<client-domain>`) to the server container.
3. Web container: GA4 config sends to the server URL; every conversion event gets a unique `event_id`.
4. Server container tags: GA4, Google Ads conversion + Enhanced Conversions (hashed email/phone), Meta CAPI, TikTok Events API.
5. Consent: respect the banner state (CookieYes on astoundz.com). No marketing tags without consent where required.
6. Offline conversions: configure Google offline conversion import (by gclid/enhanced leads), Meta CAPI offline events, TikTok offline events.

## Validation checklist
- [ ] GTM preview shows web → server events with `event_id`
- [ ] GA4 DebugView receives the events
- [ ] Google Ads conversion action status "Recording conversions"; Enhanced Conversions diagnostics OK
- [ ] Meta Events Manager: browser + server events **deduplicated**; Event Match Quality ≥ 6
- [ ] TikTok Events Manager: browser + server events deduplicated
- [ ] A test lead appears in the CRM with UTMs and click IDs
- [ ] `context.md` → `tracking_status` updated
