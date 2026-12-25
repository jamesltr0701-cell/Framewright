# Framewright Release Archive

This directory stores version-numbered Framewright release snapshots and preserved original release bytes.

Current release is [Framewright v5.5.0](framewright-v5.5.0/framewright.md). The [v5.4.0 archive](framewright-v5.4.0/framewright.md) and [complete v5.4.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/3bee4a5e5edb36738743139810a66413f6551890) remain available. The [v5.3.0 archive](framewright-v5.3.0/framewright.md) and [complete v5.3.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/3df28bd411f0b85e86ea0ae08d7816182758daa1) remain available. The [v5.2.2 archive](framewright-v5.2.2/framewright.md) and [complete v5.2.2 package](https://github.com/jamesltr0701-cell/Framewright/tree/dc93024fa1513fbf441dd9095138f63c47104f71) remain available. The [v5.2.1 archive](framewright-v5.2.1/framewright.md) and [complete v5.2.1 package](https://github.com/jamesltr0701-cell/Framewright/tree/83ad51d116f96541470d34675d881f183d71ff3e) remain available. The [v5.2.0 archive](framewright-v5.2.0/framewright.md) and [complete v5.2.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/871a996e1ed4f6ddec1d0c4fab03d5a412247fca) remain available. Open the current version folder for working links to the image and review chapters and craft references. The single-file snapshot preserves the main document bytes. The [v5.1.0 specification](framewright-v5.1.0.md) and [complete v5.1.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/8709294265c33a3e11e5e67a05f042b2f4c02ea3) remain available for rollback.

The director explicitly requested the opening-anchor correction without changing v4.2.2. `framewright-v4.2.2.md` therefore reflects that correction; `framewright-v4.2.2-initial.md` and the existing `v4.2.2` tag preserve the original release. That correction carries forward into v4.2.3. This was a bounded exception to the normal immutable-snapshot policy, not a tag rewrite.

The v5.0.0 Profile-style correction was also released under the same version at the director's request. The [initial v5.0.0 Core](framewright-v5.0.0-initial.md) and [complete initial package](https://github.com/jamesltr0701-cell/Framewright/tree/ec6a4e97638c050f9e88d2af92f69f1bce683816) remain available for rollback. The [corrected v5.0.0 snapshot](framewright-v5.0.0.md) includes the correction.

For a new version, follow these steps.

1. Preserve the current authoritative specification as its existing versioned snapshot before editing.
2. Increment the YAML `version` in the new authoritative specification.
3. Create a new immutable snapshot named `framewright-vX.Y.Z.md`. From v5.2.0 onward, also archive the same main file as `framewright-vX.Y.Z/framewright.md` with its linked chapters and craft directory in both archives.
4. Keep the desktop canonical file, desktop release snapshot, repository authoritative reference, and repository release snapshot byte-identical.
5. Update the repository README version, validate the Markdown and version metadata, then commit and push the same version to GitHub.

Outside the explicitly documented same-version corrections above, never overwrite or repurpose an existing versioned snapshot. Preserved initial snapshots remain immutable.
