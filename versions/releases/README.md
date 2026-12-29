# Framewright Release Archive

This directory stores version-numbered Framewright release snapshots and preserved original release bytes.

Current release is [Framewright v5.6.1](framewright-v5.6.1/framewright.md). Previous [v5.6.0 archive](framewright-v5.6.0/framewright.md) and [package](https://github.com/jamesltr0701-cell/Framewright/tree/2f708275b0c69a47595294af4359d6277638cd30) remain available. Previous [v5.5.0 archive](framewright-v5.5.0/framewright.md) and [package](https://github.com/jamesltr0701-cell/Framewright/tree/a427031716e8abe1264f8aa536e846f6fc05a899) remain available. The [v5.4.0 archive](framewright-v5.4.0/framewright.md) and [complete v5.4.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/e2e3ff40593ec451a5c21a81b13c246543ee867f) remain available. The [v5.3.0 archive](framewright-v5.3.0/framewright.md) and [complete v5.3.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/1b4333d7e0094bde323e545c3d2b0f211de202c4) remain available. The [v5.2.2 archive](framewright-v5.2.2/framewright.md) and [complete v5.2.2 package](https://github.com/jamesltr0701-cell/Framewright/tree/a25b2c0d4405427868c167dadc3c7d88a89e4a15) remain available. The [v5.2.1 archive](framewright-v5.2.1/framewright.md) and [complete v5.2.1 package](https://github.com/jamesltr0701-cell/Framewright/tree/ee0836334d5e2e28929e2ad84c75c5cf6d16afd5) remain available. The [v5.2.0 archive](framewright-v5.2.0/framewright.md) and [complete v5.2.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/e074bf553aa57661958fdd8d3f51e123e0b0c8ba) remain available. Open the current version folder for working links to the image and review chapters and craft references. The single-file snapshot preserves the main document bytes. The [v5.1.0 specification](framewright-v5.1.0.md) and [complete v5.1.0 package](https://github.com/jamesltr0701-cell/Framewright/tree/a083e9c5ea99a8801f5b0fe8a42e9de1de9778f2) remain available for rollback.

The director explicitly requested the opening-anchor correction without changing v4.2.2. `framewright-v4.2.2.md` therefore reflects that correction; `framewright-v4.2.2-initial.md` and the existing `v4.2.2` tag preserve the original release. That correction carries forward into v4.2.3. This was a bounded exception to the normal immutable-snapshot policy, not a tag rewrite.

The v5.0.0 Profile-style correction was also released under the same version at the director's request. The [initial v5.0.0 Core](framewright-v5.0.0-initial.md) and [complete initial package](https://github.com/jamesltr0701-cell/Framewright/tree/e970bd58678f2bed41c066ea77bee2ee953c1dd3) remain available for rollback. The [corrected v5.0.0 snapshot](framewright-v5.0.0.md) includes the correction.

For a new version, follow these steps.

1. Preserve the current authoritative specification as its existing versioned snapshot before editing.
2. Increment the YAML `version` in the new authoritative specification.
3. Create a new immutable snapshot named `framewright-vX.Y.Z.md`. From v5.2.0 onward, also archive the same main file as `framewright-vX.Y.Z/framewright.md` with its linked chapters and craft directory in both archives.
4. Keep the desktop canonical file, desktop release snapshot, repository authoritative reference, and repository release snapshot byte-identical.
5. Update the repository README version, validate the Markdown and version metadata, then commit and push the same version to GitHub.

Outside the explicitly documented same-version corrections above, never overwrite or repurpose an existing versioned snapshot. Preserved initial snapshots remain immutable.
