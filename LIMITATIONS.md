# Known limitations

- Verified on one physical Windows 10 x64 22H2 computer. Windows 11, an independent clean host, multiple monitors and additional hardware configurations remain unverified.
- Standard-user access and storage controllers can limit readings. A Windows disk status cannot substitute for SMART. Disk temperature requires a supported counter. CPU and GPU temperatures are unavailable.
- System log searches consider up to 300 selected events in 30 days. Two-minute grouping is approximate. A stop code describes a class of failures. Driver attribution needs further evidence.
- Device and driver results are capped at 1,500 rows per query. Startup results are capped at 200. Registration and publisher metadata do not establish startup cost or trust.
- Throughput graphs combine directions. A busy application may temporarily raise monitoring readings. Session caching resets at exit.
- Reports disclose scan time and selected numerical findings. Screen contents may identify devices or paths. Review exports before sharing.
- The executable is unsigned. Third-party attribution, source provision and redistribution review remain incomplete. No public binary is offered.
