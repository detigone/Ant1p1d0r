# ER:LC Russia Discord moderation profile

## Status and source scope

This profile is a conservative first calibration for the ER:LC Russia Discord community. The supplied Discord-rules wiki URL is the intended primary rulebook:

https://wiki.erlcrussia.com/ru/server-rules/general-rules/discord-rules

The wiki page could not be retrieved by the documentation fetcher during this implementation. Therefore this profile does **not** claim a verified one-to-one mapping to every numbered clause on that page.

The publicly indexed ER:LC Russia Terms of Use independently identify prohibited conduct including insulting members, discrimination, doxxing, impersonation, and violations of Discord/Roblox terms. The project's March 29, 2026 changelog also confirms that its Discord rules and unwanted-mention protection were updated. These sources support broad detector categories, but do not specify numeric moderation thresholds:

- https://erlcrussia.com/ru/terms
- https://erlcrussia.com/en/changelog/v0.2.1

The exact thresholds below are engineering starting values, not punishments prescribed by ER:LC Russia. Confirm the inaccessible Discord-rules page and server-specific channel exceptions with the client before enforcement.

## Calibration principles

1. **Review before enforcement.** The default profile does not automatically delete or timeout messages.
2. **Threats receive a lower review threshold** than ordinary spam because the potential impact is higher.
3. **Insults and toxicity are review signals, not automatic verdicts.** Quoting, joking, RP dialogue, and moderation discussion can produce false positives.
4. **Invites and external links are contextual.** A link may be allowed in a designated channel; the detector cannot infer channel permission without an explicit allowlist.
5. **Mass mentions are reviewed.** A single `@everyone` or `@here` is surfaced for a moderator; it is not automatically deleted.
6. **Message length alone is weak evidence.** A long explanation, report, or RP scene should not be treated as spam by itself.
7. **Repeated messages and burst activity need context.** The defaults avoid flagging a second identical message or a normal short burst.

## Default thresholds

| Category | Review threshold | Rationale |
|---|---:|---|
| Threat | 0.45 | Prioritize moderator review |
| Toxicity / insult | 0.56 | Review likely direct hostility; context still matters |
| Scam | 0.58 | Surface credential/payment manipulation |
| Advertisement / invite | 0.68 | Check channel and promotion permissions |
| Spam | 0.70 | Require stronger evidence than message length |
| Flood | 0.70 | Combine repeated content and rate evidence |
| Mention flood | 0.70 | Include mass mentions as a review signal |
| Caps spam | 0.72 | Avoid flagging ordinary emphasis |
| Suspicious link | 0.78 | Blocklist match is stronger than an arbitrary URL |

Global routing thresholds are log 0.25, review 0.58, and delete 0.99. Automatic deletion remains disabled by default and still requires a hard rule, explicit opt-in, enforce mode, and the delete threshold.

## Rule-engine limits

- More than 2 URLs: signal 0.66; more than 4: signal 0.82.
- More than 4 mentions: signal 0.68; more than 8: signal 0.90.
- `@everyone` or `@here`: signal 0.88 and moderator review.
- Messages longer than 1,950 characters: low-confidence log signal only.
- 20+ repeated identical characters: context-dependent flood signal.
- Discord invite: review context, do not assume all invite links are prohibited.
- Repeated-message window: 15 seconds; the third identical message starts a duplicate signal.
- Burst window: 10 seconds; the eighth message starts a rate signal.

These values are intentionally conservative. They are not extracted from the rulebook as numeric limits.

## Rollout

1. Keep `MODERATION_MODE=review`.
2. Run for at least several representative days, including peak chat periods and RP events.
3. Review all detections and label them confirmed or dismissed.
4. Measure dismissal rate by category, not only globally.
5. Add permitted invite domains and channel exceptions explicitly.
6. Adjust category thresholds using reviewed cases.
7. Do not enable automatic deletion until the client approves the exact rule mapping and false-positive rate is acceptably low.

## Not automated in this profile

The current text pipeline cannot reliably adjudicate impersonation, doxxing, discrimination, off-platform harassment, voice-channel noise, or channel-purpose violations. These require account/profile metadata, image/audio moderation, staff reports, or human context. They are intentionally not guessed from message text.
