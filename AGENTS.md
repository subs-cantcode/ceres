This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

Releases: pushing a git tag like `v0.3.0` triggers the BloodSugar GitHub Actions
workflow (`.github/workflows/release.yml`), which builds Windows (.exe) and
macOS (Apple Silicon) binaries natively and attaches them to a GitHub Release.
