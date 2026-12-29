# Parallel work
- Read open issues before editing. Declare scope, files, and base revision in an issue before starting. Recheck overlapping work and coordinate dependencies.
- Push directly to main. Pull requests are not used. Fetch and integrate the current main before pushing, and never force-push or overwrite another agent’s work.
- Edit src/ and fonts/ as appropriate. Shacharit.html is generated. Preserve Hebrew pointing, section IDs, reading order, layout variants, attribution and offline behavior.
- Build with python3 build.py. Run all tests described in README.md. For structural refactors compare the built page byte for byte with the base build.
- Describe scope, verification and any untested behavior in the commit message or issue. Keep publishing disabled unless requested.
