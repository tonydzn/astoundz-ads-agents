# Learning library (M1)

What worked (and what clearly didn't) across **all** clients, anonymized, so every new campaign starts from evidence.

- **Owner:** A16 `experiments-learnings`. **Contributors:** A8, A9, A14, A17. **Readers:** A1, A2, A4, A18.
- **Storage:** Supabase table `learnings` (see `supabase/schema.sql`). Before Supabase is connected, use markdown cards in `learnings/cards/`.
- **Anonymized:** no client name, no revenue figures, no PII. Describe the industry and the context instead.
- **Freshness:** archive cards older than 12 months, or ones a newer test has contradicted.

Template: `learning-card-template.md`.
