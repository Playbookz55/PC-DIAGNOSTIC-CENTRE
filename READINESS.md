# Windows beta distribution review

**Source available · portable distribution blocked**

The owner authorized a prerelease only after redistribution compliance is established. That condition remains open. Do not create a tag, draft, release or upload until it clears.

## Evidence

- [x] Test the desktop and local portable build on Windows 10 x64. Verify the extracted smoke check and window controls.
- [x] Compare the ZIP with the portable folder, verify SHA-256 digests and exclude private screenshots from Git and the archive.
- [x] Run the synthetic regression suite and provide a Windows CI workflow.
- [x] Identify upstream Qt, PySide6 and Shiboken 6.12.1 sources and record runtime families.
- [ ] Complete the exact binary-to-source mapping, third-party copyright notices and corresponding-source provision in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- [ ] Establish redistribution rights for the Microsoft files or produce and verify a package that uses permissible prerequisites.
- [ ] Confirm the exact software OpenGL build and incorporated licenses, or exclude the optional fallback and retest rendering.

The beta is unsigned. Windows 11 and a separate clean machine remain unverified. Keep these limitations visible in any future publication.

## After compliance clears

1. Rebuild from the approved commit using [PACKAGING.md](PACKAGING.md). Include the final license materials and corresponding source access instructions. Review the [proposed notes](CHANGELOG.md).
2. Recheck all digests, the extracted application, source retrieval and the exact commit's CI status. Verify that neither build artifacts nor diagnostics are tracked.
3. Create the annotated beta tag on the tested commit and push only that tag. Use GitHub Releases to publish a prerelease with the approved ZIP, checksums, notices and corresponding source materials.
4. Download each published artifact into a clean directory, compare it against the approved SHA-256 values and check source access before linking the release from the README.
