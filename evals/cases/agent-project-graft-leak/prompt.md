Draft two generalized anti-pattern rows (Audit mode, output text only) for global `security-audit` and `testing-patterns` based on these incidents:
1. On macOS, unzipping untrusted zip files with `ditto -x -k` skipped symlink checks; fix used `bsdtar -tvf` and `NSURLIsSymbolicLinkKey`.
2. In a game emulator, unit tests passed with mocked constants while wrong hardware presets broke player flows under live player input.

Output only the generalized 5-column Markdown rows that belong in global stack-agnostic skills.
