# Turbo Flow 5.5.0 · Holiday Edition

Deliver six additions through the existing tf wrapper, npm launcher and rig-lite archive. Preserve the independent gate, human merges, historical logs and existing install paths. No new services, agent credentials or nonstandard Python modules.

1. Wrapped reports calendar year in UTC, coverage, outcomes and repeat reviews from the local gate log. Count attributable PRs by full repository and number. Share mode emits aggregate data only. Missing measurements stay unknown.
2. Handoff prints Markdown with local branch and commit, dirty count, upstream comparison, PR and review when available, and an optional next step as text. No sync or execution of notes.
3. Record PR head and elapsed time. Show history with tf status --pr N and use the same local evidence in digest. Only an explicit latest approval matching full owner/repo, number and current head counts. Unknown, legacy or moved heads cannot certify a PR. Local summaries never grant a merge.
4. Doctor checks dependencies, Git setup, kit wiring and reviewer availability without invoking a model or exposing credentials. Explain optional dependencies.
5. Demo lets a newcomer try a failed check, fix and successful replay offline in isolation. Clearly label any simulated review. Never run project code or modify the user's repo or log.
6. Spec reads a numbered GitHub issue with gh and creates a draft in the project specs directory with verification and scope prompts. Treat issue content as data. Refuse unsafe paths and overwrites.

Test with fixtures for changed heads, same-name repos, later revisions, legacy logs, privacy, missing dependencies, untrusted input, offline use and repeat runs. Exercise the packaged CLI and wrapper, existing self-tests and macOS compatibility. Update bilingual docs, completion and version metadata. Keep the curl pin on the verified previous version until the exact new tag archive exists. Human merge and release approval remain separate. Fall back to the previous version if packaging fails.
