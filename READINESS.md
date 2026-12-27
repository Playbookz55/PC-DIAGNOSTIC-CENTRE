# Release gate

**NOT RELEASE READY**. No publication or tag is authorized.

- [x] Verify source and portable window behavior, synthetic tests and Windows 10 execution.
- [ ] Clear third-party source and notice obligations in THIRD_PARTY_NOTICES.md.
- [ ] Verify independent clean-machine execution, Windows 11 and representative display configurations.
- [ ] Review unsigned-build policy, complete signing if selected and recheck the exact final bytes.
- [ ] Obtain explicit owner authorization for tagging, binary distribution and publication.

## Future procedure after all gates clear

1. From the approved clean main commit, run the full local suite and confirm the exact GitHub Actions SHA passed. Review version, notes, support policy and source artifacts.
2. Follow PACKAGING.md in a fresh local folder. Sign before hashing if applicable. Verify the extracted application, manifest and checksums. Prepare the matching third-party source and notices.
3. After explicit authorization, create an annotated version tag pointing at the tested SHA and push only that tag. In GitHub Releases select the verified tag, mark beta builds as prereleases and paste the reviewed CHANGELOG entry.
4. Attach only the approved ZIP, SHA-256 list and required source materials. Verify filenames, privacy, signatures, hashes and working source access before publishing. Recheck published downloads against the approved digest.
