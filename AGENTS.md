# Parallel work
- Read open issues and pull requests before editing. Declare scope, files, and base revision in an issue or draft PR before starting. Recheck overlapping work and coordinate dependencies.
- Use a separate branch per task. Keep drafts and review discussion in GitHub. Never overwrite another agent’s branch.
- Edit src/ and fonts/ as appropriate. Shacharit.html is generated. Preserve Hebrew pointing, section IDs, reading order, layout variants, attribution and offline behavior.
- Build with python3 build.py. Run both tests described in README.md. For structural refactors compare the built page byte for byte with the base build.
- Describe scope, verification and any untested behavior in the PR. Recheck the current base before merging. Keep publishing disabled unless requested.
