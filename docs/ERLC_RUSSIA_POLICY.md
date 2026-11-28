# ER:LC Russia / Moscow RolePlay Discord moderation profile

## Source of truth and calibration status

This profile is now mapped against the supplied text of the official **Discord Rules** page. The source covers all text and voice channels on the main server and servers managed by Moscow RolePlay, including faction servers (A-1, C-2).

This is an engineering implementation profile, not a replacement for moderator judgment or the punishment schedule. The numeric detector scores below are internal routing values; they are not the rulebook's punishment durations.

## Decision model

- `LOG`: retain a low-confidence signal for analysis.
- `REVIEW`: create a case for a human moderator.
- `DELETE`: currently disabled by default. It requires a separately enabled policy, enforce mode, a hard rule, and the 0.99 delete threshold.
- No model score directly issues a warning, mute, kick, or ban. Those are staff decisions and the rulebook's punishment ranges are not translated into automatic actions.

Global thresholds: log 0.25, review 0.58, delete 0.99. Category review thresholds:

| Category | Threshold | Main clauses |
|---|---:|---|
| Threat | 0.45 | B-2, B-18 |
| Toxicity / insult | 0.56 | B-2, B-4, B-5, B-17, B-19 |
| Scam | 0.58 | B-11 |
| Advertisement | 0.68 | B-9 |
| Spam | 0.70 | B-8 |
| Flood | 0.70 | B-8, B-18 |
| Mention flood | 0.70 | B-3 |
| Caps spam | 0.72 | B-8 |
| Suspicious link | 0.78 | B-10 |

## Clause-to-capability mapping

| Clause | Rule meaning | Current automation | Limit / required human context |
|---|---|---|---|
| A-1 | Rules apply to all text/voice channels and managed servers | Scope/configuration | Install/configure the bot on each managed server. The bot cannot enforce rules on servers where it is not installed. |
| A-2 | Members are responsible for knowing rules | None | Not machine-detectable. |
| A-3 | Staff instructions and discretion | None | Staff authority and proportional penalty changes must remain human-controlled. |
| A-4 | Appeals only through tickets | None | Ticket workflow integration is not implemented. |
| A-5 | DMs and unrelated servers generally outside scope | Scope boundary | Current bot only inspects messages in guild channels; it does not read DMs. Serious exceptions remain staff-led. |
| A-6 | Encouraging or supporting violations | Contextual classifier | Can surface explicit encouragement if learned by the local model; indirect intent and conversation context require review. |
| B-1 | Russian is the only official language | Not implemented | Language identification is not reliable enough in the current pipeline. Names, game terms, abbreviations, code and quotations create false positives. Do not treat Latin characters as proof of a violation. |
| B-2 | Insults, threats, discrimination, toxicity, trolling, provocation, deception, harassment and defamation | Partial: toxicity/threat/scam signals | Text classifier is a triage signal only. Discrimination must be judged from the targeted statement and context, never inferred from a member's identity or protected traits. |
| B-3 | Unjustified staff pings; management: 3 pings, leadership: 2 pings; role exceptions | Partial: mass mention and mention-flood detection | Exact counters require configured staff role IDs, separate management/leadership tiers, and exception lists. Current generic mention limits do not implement the clause's exact 3/2 counters. |
| B-4 | Neutral profanity allowed; profanity as insult/provocation prohibited | Partial: toxicity signal | Profanity alone must not trigger a case. Context and target determine whether it is an insult. |
| B-5 | Insults targeting protected characteristics prohibited | Partial: toxicity signal | No identity profiling. The classifier cannot reliably decide whether a statement targets a protected characteristic; moderator review is mandatory. |
| B-6 | NSFW content, including sexual or graphic material, prohibited | Not implemented for attachments | Text-only classification is insufficient for images, video, stickers, embeds and voice. Requires attachment moderation and human review. |
| B-7 | Extremist/racist symbolism and propaganda; war-related conflict; Z/V symbols; promotion of violence/weapons/drugs/illegal acts | Partial: text classifier only | Symbol/image recognition and context are absent. A blanket single-letter Z/V detector would produce substantial false positives, so this clause is not automatically enforced. |
| B-8 | Repetitive/burdensome messages, images, emoji, reactions, copypasta | Partial: duplicate, burst, URL/mention flood, repeated-character signals | Current counters are generic engineering defaults (15-second duplicate window; third duplicate; 8 messages/10 seconds). Images/reactions are not yet included. |
| B-9 | Advertising or directing members to external resources not associated with the project | Implemented as review-only URL signal | Any detected external URL is reviewed unless its domain is explicitly allowlisted. Promotion intent and channel exceptions still need a moderator. Configure project domains via `allowed_domains`. |
| B-10 | Malware, IP grabbers and suspicious/irrelevant links | Partial: configured domain blocklist | A blocklist match is strong evidence; arbitrary URLs are not automatically declared malicious. No live threat-intelligence lookup or file scanning. |
| B-11 | Personal information, doxxing, de-anonymization, swatting, fraud | Partial: scam classifier / blocked links | No reliable PII detector is implemented. Do not infer identity or automatically sanction based on possible phone/address patterns; human review and secure evidence handling required. |
| B-12 | Channel-purpose restrictions | Configuration only | Ignored/monitored channel settings exist, but semantic channel-purpose enforcement is not implemented. |
| B-13 | Voice etiquette, noise/music only with consent, user-owned voice chats | Not implemented | Requires voice-state/audio signals and channel-owner/consent context. |
| B-14 | Offensive/provocative nicknames, avatars, statuses; fake accounts | Not implemented | Requires member profile events plus image/text review. Message content alone cannot establish impersonation. |
| B-15 | Unauthorized bots, scripts, cheats, exploits | Not implemented | Requires evidence outside ordinary chat text; discussing a tool is not proof of use. |
| B-16 | Hacking, IP grabbing, impersonation | Partial: scam/threat/link signals | Intent, authorization and impersonation require context/account metadata. No automatic ban. |
| B-17 | Public insults/discrediting of project or staff; respectful constructive criticism through tickets is exempt | Partial: toxicity signal | A classifier cannot distinguish insult, sarcasm, defamation and criticism reliably. Public criticism must be routed to human review; ticket context/permissions are not integrated. |
| B-18 | Provocation, gaslighting, instigating and open conflict | Partial: toxicity/threat/context signals | Multi-message conversation context and intent remain human decisions. |
| B-19 | Negative references to relatives/close people | Partial: toxicity signal | Relationship references and negative context are not reliably detected as a separate rule. |
| B-20 | Political/religious discussions and criticism of staff; respectful discussion is permitted | Not implemented as an automatic topic ban | The clause contains a context exception. Do not flag keywords or a person's religion/political identity; only a specific disruptive statement can be reviewed by staff. |
| C-1 | Use the moderation help command and attach message link | None | Reporting/ticket integration is not implemented. |
| C-2 | Managed servers and main server share rule coverage | Scope/configuration | Install on each managed server and coordinate case escalation manually. |
| C-3 | Rules are mandatory | None | Not machine-detectable. |
| C-4 | Discord Terms and general conduct | Partial | Discord-policy violations require context and may need platform reporting; no claim of complete coverage. |

## Current implemented thresholds and deterministic limits

- Threat: 0.45 review threshold.
- Toxicity/insult: 0.56.
- Scam: 0.58.
- Advertisement/external URL: 0.68; a detected non-allowlisted URL emits 0.70 and therefore enters review.
- Spam/flood: 0.70.
- Mention flood: 0.70; `@everyone` and `@here` emit 0.88 for review.
- Caps spam: 0.72.
- Suspicious-link blocklist match: 0.78.
- More than 2 URLs: spam signal 0.66; more than 4: 0.82.
- More than 4 mentions: 0.68; more than 8: 0.90.
- Messages longer than 1,950 characters: 0.30 log-only signal.
- 20+ repeated identical characters: 0.52 context-dependent signal.
- Duplicate detection: third identical message within 15 seconds.
- Burst detection: eighth message within 10 seconds.

The message-shape values are configurable engineering safeguards, not values prescribed by the source rules.

## Required server configuration before pilot

1. Populate `allowed_domains` with official project-owned domains and explicitly permitted destinations. Leave unrelated external destinations unapproved.
2. Populate `blocked_domains` with confirmed malicious domains only; do not treat all external links as malware.
3. Configure ignored channels and trusted staff roles only after the client confirms their IDs and intended exemptions.
4. Keep `MODERATION_MODE=review` and `auto_delete=false`.
5. Do not represent B-1, B-3 exact role counters, B-6, B-7 symbols/images, B-11, B-12, B-13, B-14, B-15, B-17 ticket exception or B-20 as fully automated.

## Pilot and acceptance criteria

Run in review-only mode across ordinary chat, peak activity and RP events. For every category, track confirmed/dismissed cases and calculate the dismissal rate. Tune only against moderator-reviewed examples. Before any enforcement mode, the client must approve the allowlist, role tiers, channel exceptions and exact automation scope. Automatic deletion remains off; mutes, kicks and bans remain moderator actions.
