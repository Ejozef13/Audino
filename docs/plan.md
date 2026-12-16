# Audino 3 implementation order

1. Preserve 96fd861 (local audino-2-baseline tag), verify the 36 tests and the saved quality tables. Audit cohorts, eligibility and validation. Build shared serving, registry and CLI with regression tests.
2. Compare a broader ListenBrainz slice, collect CPU and live HTTP measurements and package reports. Verify the Docker build and continuous integration.
3. Exercise practical workflows and prepare portable ROCm tests. Defer optional new architectures until the existing comparisons are reproducible.
4. Review the publication diff, push only the development branch and inspect Actions. Keep release and pull request text separate from a default-branch merge.
