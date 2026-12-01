# Framewright Release Archive

This directory stores version-numbered Framewright release snapshots and preserved original release bytes.

Current release is [Framewright v5.0.0](framewright-v5.0.0.md). The previous release is [v4.2.7](framewright-v4.2.7.md). Its [full package](https://github.com/jamesltr0701-cell/Framewright/tree/adab6661dbdf991380c81ee8cace2877a3ffe3af) is available for rollback. The archive retains previous snapshots and historical tags, including `v4.2.1`.

The director explicitly requested the opening-anchor correction without changing v4.2.2. `framewright-v4.2.2.md` therefore reflects that correction; `framewright-v4.2.2-initial.md` and the existing `v4.2.2` tag preserve the original release. That correction carries forward into v4.2.3. This was a bounded exception to the normal immutable-snapshot policy, not a tag rewrite.

For every patch or feature release:

1. Preserve the current authoritative specification as its existing versioned snapshot before editing.
2. Increment the YAML `version` in the new authoritative specification.
3. Create a new immutable snapshot named `framewright-vX.Y.Z.md`.
4. Keep the desktop canonical file, desktop release snapshot, repository authoritative reference, and repository release snapshot byte-identical.
5. Update the repository README version, validate the Markdown and version metadata, then commit and push the same version to GitHub.

Outside the explicitly documented same-version correction above, never overwrite or repurpose an existing versioned snapshot. Preserved initial snapshots remain immutable.
