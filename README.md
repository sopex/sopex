Networking, firewalls, and security infrastructure on FreeBSD/Linux (OPNsense, Suricata, Unbound, NetBird/WireGuard).

> **os-netbird** maintainer ([OPNsense plugin](https://github.com/opnsense/plugins/tree/master/security/netbird)): tag `@sopex` in [issues](https://github.com/opnsense/plugins/issues) or email [scoon405@gmail.com](mailto:scoon405@gmail.com).

### Security advisories

- [`CVE-2026-53581`](https://github.com/opnsense/core/security/advisories/GHSA-872g-g543-j37m) (`9.0 Critical`) `opnsense/core`: NTP write path traversal
- [`CVE-2026-44194`](https://github.com/opnsense/core/security/advisories/GHSA-f59w-m967-9rf6) (`9.1 Critical`) `opnsense/core`: RCE in user management
- [`CVE-2026-44195`](https://github.com/opnsense/core/security/advisories/GHSA-h3vx-4q27-rc42) (`5.3 Medium`) `opnsense/core`: authentication lockout bypass

### Selected work

- **Vectorscan `SIGILL` crash on baseline x86-64** (`VectorCamp/vectorscan` [`#436`](https://redirect.github.com/VectorCamp/vectorscan/pull/436), [`#437`](https://redirect.github.com/VectorCamp/vectorscan/pull/437)): Debugged `SIGILL` crashes on non-SSE4.2 CPUs in `FAT_RUNTIME` + SIMDe builds (triggered during Suricata MPM disk caching). Traced four SSE4.2 leaks (`ARCH_C_FLAGS` leaking `-msse4.2`, missing `SIMDE_FLAGS` on shared targets, unconditional inline-asm `crc32b`/`crc32q` in `src/crc32.c`, and `<x86intrin.h>` collisions with SIMDe). Verified 0 post-SSE2 instructions across baseline/SIMDe objects and 4,152/4,152 unit tests passing; also gated `-gdwarf-4` on FreeBSD/NetBSD release builds to drop 300 MB+ of debug info.
- **Suricata IDS memory & reload pipeline** (`opnsense/core` [`#11320`](https://redirect.github.com/opnsense/core/pull/11320), [`#11503`](https://redirect.github.com/opnsense/core/pull/11503)): Benchmarked Vectorscan (AVX2 & SIMDe) vs Aho-Corasick across 2k–150k rules, enabled MPM disk caching, and made Vectorscan the default matcher: **-54% peak RSS** at 50k rules (-1.0 GiB) and **-80% peak RSS** at 150k rules (5.86 GiB to 1.18 GiB, up to **1.69x faster** packet scan). Followed up by streaming `installRules.py` atomically and batching `RuleCache` SQLite inserts: **-95.4% peak RSS** on cache rebuilds (544 MB to 25.2 MB, **2.0x faster**) and **-96.9%** on unchanged runs (544 MB to 17.0 MB, **5.5x faster**), with byte-for-byte identical rule output.
- **DNS & VPN security hardening** (`NLnetLabs/unbound` [`#1557`](https://redirect.github.com/NLnetLabs/unbound/pull/1557), `opnsense/plugins` [`#6044`](https://redirect.github.com/opnsense/plugins/pull/6044), [`#6043`](https://redirect.github.com/opnsense/plugins/pull/6043), `opnsense/core` [`#11294`](https://redirect.github.com/opnsense/core/pull/11294)): Upstream C fix in `unbound-checkconf` for `python`/`dynlib` wildcard modules; added post-quantum ML-KEM support and hardened setup-key/config sync in `os-netbird`; added IPv4-mapped IPv6 (`::ffff:0:0/96`) to OPNsense Unbound default DNS rebind protection.

### Upstream contributions

<!-- PROUD-MOMENTS:START -->
`98 merged PRs across 9 repos (last 2026-12-28)`

<details>
<summary>Full breakdown by repository</summary>

```text
$ prs --author sopex --merged --external
opnsense/core                         | 59 ++++++++++++++++++++++++++++++
opnsense/plugins                      | 20 ++++++++++
opnsense/docs                         |  8 ++++
VectorCamp/vectorscan                 |  3 ++
opnsense/rules                        |  3 ++
NginxProxyManager/nginx-proxy-manager |  2 +
NLnetLabs/unbound                     |  1 +
opnsense/tools                        |  1 +
opnsense/hostwatch                    |  1 +
-------------------------------------------------------------------------
98 merged, 9 repos, last 2026-12-28
```

<details>
<summary><code>opnsense/core</code> (59)</summary>

- `2026-12-28` [`#11510`](https://redirect.github.com/opnsense/core/pull/11510) ids: improve ruleset validation and unify apply button functionality
- `2026-12-27` [`#11511`](https://redirect.github.com/opnsense/core/pull/11511) ids: Increase rule update timeout and improve error messages
- `2026-12-23` [`#11505`](https://redirect.github.com/opnsense/core/pull/11505) ids: improve ruleset property validation and update feedback
- `2026-12-22` [`#11503`](https://redirect.github.com/opnsense/core/pull/11503) suricata: reduce memory usage and avoid unnecessary rule cache rebuilds
- `2026-12-16` [`#11320`](https://redirect.github.com/opnsense/core/pull/11320) suricata: enable mpm-caching and make vectorscan default mpm
- `2026-12-16` [`#11294`](https://redirect.github.com/opnsense/core/pull/11294) unbound: add ::ffff:0:0/96 to default rebind protection networks
- `2026-12-07` [`#11417`](https://redirect.github.com/opnsense/core/pull/11417) interfaces: improve status icon logic for network interfaces
- `2026-12-07` [`#11345`](https://redirect.github.com/opnsense/core/pull/11345) console: replace chop() with read_fp() for central input
- `2026-12-07` [`#11374`](https://redirect.github.com/opnsense/core/pull/11374) system: add kern.boot_id to sysctl values and output v2
- `2026-12-01` [`#11279`](https://redirect.github.com/opnsense/core/pull/11279) system: add kern.boot_id to sysctl values and output
- `2026-11-26` [`#11277`](https://redirect.github.com/opnsense/core/pull/11277) dashboard: round swap widget values to integer MB
- `2026-11-24` [`#11286`](https://redirect.github.com/opnsense/core/pull/11286) interfaces: assigments: restore device status colors in the Assignments dropdown
- `2026-11-23` [`#11285`](https://redirect.github.com/opnsense/core/pull/11285) monit: fix 6.1 incompatibilities and substitute depreciations
- `2026-11-22` [`#11281`](https://redirect.github.com/opnsense/core/pull/11281) monit: allow DHCP interfaces in service settings
- `2026-11-22` [`#11267`](https://redirect.github.com/opnsense/core/pull/11267) diag_backup: small instructions fix
- `2026-11-22` [`#11275`](https://redirect.github.com/opnsense/core/pull/11275) wireguard: restart cron without instance parameter
- `2026-11-18` [`#10914`](https://redirect.github.com/opnsense/core/pull/10914) unbound: safesearch: seperate provider selection
- `2026-11-14` [`#11212`](https://redirect.github.com/opnsense/core/pull/11212) unbound: remove deprecated blocklist entries
- `2026-10-27` [`#11101`](https://redirect.github.com/opnsense/core/pull/11101) suricata: add config locking during ruleset and rule updates
- `2026-10-27` [`#11096`](https://redirect.github.com/opnsense/core/pull/11096) interfaces: fix track6 assoc_pd comparison logic
- `2026-10-27` [`#11097`](https://redirect.github.com/opnsense/core/pull/11097) suricata: fix wildcard searches on rules
- `2026-10-13` [`#11013`](https://redirect.github.com/opnsense/core/pull/11013) snapshots: notes: small fix
- `2026-10-07` [`#10925`](https://redirect.github.com/opnsense/core/pull/10925) VPN: IPsec: Deprecate IKEv1
- `2026-09-24` [`#10375`](https://redirect.github.com/opnsense/core/pull/10375) MVC: blank UI space
- `2026-09-07` [`#10849`](https://redirect.github.com/opnsense/core/pull/10849) widget: disk: fix loading issues
- `2026-09-06` [`#10848`](https://redirect.github.com/opnsense/core/pull/10848) suricata: rulesets: description fix
- `2026-09-03` [`#10837`](https://redirect.github.com/opnsense/core/pull/10837) ux: widget bottom gap
- `2026-09-02` [`#10306`](https://redirect.github.com/opnsense/core/pull/10306) acl: add missing/ fix some issues
- `2026-08-31` [`#10817`](https://redirect.github.com/opnsense/core/pull/10817) widget: Services: more structured layout
- `2026-08-18` [`#10731`](https://redirect.github.com/opnsense/core/pull/10731) add dnsmasq --expand-hosts
- `2026-07-16` [`#10523`](https://redirect.github.com/opnsense/core/pull/10523) memory stats: update cache
- `2026-07-11` [`#10520`](https://redirect.github.com/opnsense/core/pull/10520) statistics: interfaces disabled
- `2026-06-27` [`#10466`](https://redirect.github.com/opnsense/core/pull/10466) suricata: rule package rename and migration
- `2026-06-12` [`#10409`](https://redirect.github.com/opnsense/core/pull/10409) apply: excessive padding
- `2026-06-11` [`#10407`](https://redirect.github.com/opnsense/core/pull/10407) ipsec: connections small ui improvment
- `2026-06-01` [`#10367`](https://redirect.github.com/opnsense/core/pull/10367) themes: move forward auto-theme
- `2026-05-21` [`#10149`](https://redirect.github.com/opnsense/core/pull/10149) unbound: blocklist improvements
- `2026-05-19` [`#10331`](https://redirect.github.com/opnsense/core/pull/10331) ui: apply button on multiple tab pages
- `2026-05-19` [`#10283`](https://redirect.github.com/opnsense/core/pull/10283) unbound: blocklists apply button
- `2026-05-12` [`#10280`](https://redirect.github.com/opnsense/core/pull/10280) ntp: fix acl
- `2026-05-09` [`#10278`](https://redirect.github.com/opnsense/core/pull/10278) unbound: acl rename
- `2026-05-05` [`#10239`](https://redirect.github.com/opnsense/core/pull/10239) landing page redirect
- `2026-04-17` [`#9608`](https://redirect.github.com/opnsense/core/pull/9608) dashboard: ui improvements of the Services widget
- `2026-04-06` [`#10092`](https://redirect.github.com/opnsense/core/pull/10092) SECURITY: touchup
- `2026-04-03` [`#10085`](https://redirect.github.com/opnsense/core/pull/10085) Security Policy: formating
- `2026-04-03` [`#10083`](https://redirect.github.com/opnsense/core/pull/10083) Issue template: typos
- `2026-04-02` [`#10079`](https://redirect.github.com/opnsense/core/pull/10079) typo: fetching changelog message
- `2026-03-31` [`#10067`](https://redirect.github.com/opnsense/core/pull/10067) unbound: add Harden Below NXDOMAIN
- `2026-03-31` [`#10063`](https://redirect.github.com/opnsense/core/pull/10063) dashboard:gauge improvements
- `2026-03-31` [`#9936`](https://redirect.github.com/opnsense/core/pull/9936) dashboard: add Notepad widget
- `2026-03-12` [`#9934`](https://redirect.github.com/opnsense/core/pull/9934) fix neighbor assignments volt
- `2026-03-12` [`#9915`](https://redirect.github.com/opnsense/core/pull/9915) Add no-ping on dnsmasq
- `2026-03-10` [`#9862`](https://redirect.github.com/opnsense/core/pull/9862) Small NTP fix
- `2026-03-09` [`#9913`](https://redirect.github.com/opnsense/core/pull/9913) Fix snapshot name validation
- `2025-09-12` [`#9120`](https://redirect.github.com/opnsense/core/pull/9120) Kea: expose lease expiration settings to the gui
- `2025-09-03` [`#9091`](https://redirect.github.com/opnsense/core/pull/9091) gui: keyboard shortcuts for advanced and help
- `2025-08-11` [`#9057`](https://redirect.github.com/opnsense/core/pull/9057) unbound: improve reporting
- `2025-08-06` [`#9052`](https://redirect.github.com/opnsense/core/pull/9052) ui: fix language selection for low vertical resolution screens
- `2025-07-25` [`#8943`](https://redirect.github.com/opnsense/core/pull/8943) ui: Improve the picture widget on the dashboard

</details>
<details>
<summary><code>opnsense/plugins</code> (20)</summary>

- `2026-12-15` [`#6045`](https://redirect.github.com/opnsense/plugins/pull/6045) security/netbird: update maintainer/ changelog/ makefile
- `2026-12-15` [`#6043`](https://redirect.github.com/opnsense/plugins/pull/6043) security/netbird: harden setup key handling
- `2026-12-15` [`#6044`](https://redirect.github.com/opnsense/plugins/pull/6044) security/netbird: add ML-KEM support, harden config sync, and expose more daemon settings
- `2026-12-15` [`#6041`](https://redirect.github.com/opnsense/plugins/pull/6041) security/netbird: revamp status page and drop unused Status model
- `2026-12-15` [`#6042`](https://redirect.github.com/opnsense/plugins/pull/6042) security/netbird: refine ACL patterns and reorder menu
- `2026-12-15` [`#6040`](https://redirect.github.com/opnsense/plugins/pull/6040) security/netbird: add dashboard widget
- `2026-06-09` [`#5491`](https://redirect.github.com/opnsense/plugins/pull/5491) security/netbird: small fix
- `2026-06-03` [`#5476`](https://redirect.github.com/opnsense/plugins/pull/5476) dns/ddclient: add some ACL
- `2026-05-15` [`#5447`](https://redirect.github.com/opnsense/plugins/pull/5447) tinc: evaluate if hosts are enabled
- `2026-04-28` [`#5404`](https://redirect.github.com/opnsense/plugins/pull/5404) netbird: add option/ auth banner
- `2026-04-13` [`#5403`](https://redirect.github.com/opnsense/plugins/pull/5403) remove Zabbix 7.2 EOL
- `2026-03-26` [`#5352`](https://redirect.github.com/opnsense/plugins/pull/5352) plugins: use Konstantinos' real name in historic mentions
- `2026-03-26` [`#5351`](https://redirect.github.com/opnsense/plugins/pull/5351) Contributing: typo
- `2026-03-24` [`#5309`](https://redirect.github.com/opnsense/plugins/pull/5309) security/acme-client: add deploy hook truenas_ws
- `2025-09-12` [`#4904`](https://redirect.github.com/opnsense/plugins/pull/4904) chrony: fixes entity rendering (small fix)
- `2025-08-16` [`#4899`](https://redirect.github.com/opnsense/plugins/pull/4899) siproxd: add commonly used username characters
- `2025-08-06` [`#4876`](https://redirect.github.com/opnsense/plugins/pull/4876) telegraf: fix internet speed tests saving mode
- `2025-08-05` [`#4873`](https://redirect.github.com/opnsense/plugins/pull/4873) Clamav: fix DetectBrokenExecutables option
- `2025-08-05` [`#4874`](https://redirect.github.com/opnsense/plugins/pull/4874) wazuh: check if directory exists before creating it
- `2025-08-05` [`#4872`](https://redirect.github.com/opnsense/plugins/pull/4872) nginx: fix PHP 8.2+ deprecation warnings

</details>
<details>
<summary><code>opnsense/docs</code> (8)</summary>

- `2026-12-15` [`#952`](https://redirect.github.com/opnsense/docs/pull/952) netbird: Update docs to reflect changes throughout the year
- `2026-12-11` [`#951`](https://redirect.github.com/opnsense/docs/pull/951) etpro_telemetry: Fix typos and enhance clarity
- `2026-12-08` [`#949`](https://redirect.github.com/opnsense/docs/pull/949) docs: add note on purchasing commercial ET Pro ruleset
- `2026-12-08` [`#950`](https://redirect.github.com/opnsense/docs/pull/950) docs: fix a few outdated/broken links and update copyright year
- `2026-11-18` [`#938`](https://redirect.github.com/opnsense/docs/pull/938) Fix Suricata rule link in ips.rst
- `2026-09-06` [`#908`](https://redirect.github.com/opnsense/docs/pull/908) Add info_link for static text as clickable links
- `2026-08-19` [`#901`](https://redirect.github.com/opnsense/docs/pull/901) Add 'Expand hosts' option to dnsmasq documentation
- `2026-04-15` [`#868`](https://redirect.github.com/opnsense/docs/pull/868) thefork: fix links

</details>
<details>
<summary><code>VectorCamp/vectorscan</code> (3)</summary>

- `2026-12-10` [`#436`](https://redirect.github.com/VectorCamp/vectorscan/pull/436) fix(cmake,simde): prevent SSE4.2 instruction leaks into FAT_RUNTIME SIMDe and common targets
- `2026-12-10` [`#440`](https://redirect.github.com/VectorCamp/vectorscan/pull/440) fix(build): simplify symbol cleanup and filtering in build scripts
- `2026-12-07` [`#437`](https://redirect.github.com/VectorCamp/vectorscan/pull/437) fix(cmake): only force -gdwarf-4 on FreeBSD/NetBSD in non-release builds

</details>
<details>
<summary><code>opnsense/rules</code> (3)</summary>

- `2026-11-24` [`#28`](https://redirect.github.com/opnsense/rules/pull/28) small revert of previous
- `2026-09-05` [`#27`](https://redirect.github.com/opnsense/rules/pull/27) 2026v2
- `2026-07-07` [`#25`](https://redirect.github.com/opnsense/rules/pull/25) 2026 update

</details>
<details>
<summary><code>NginxProxyManager/nginx-proxy-manager</code> (2)</summary>

- `2025-11-13` [`#4906`](https://redirect.github.com/NginxProxyManager/nginx-proxy-manager/pull/4906) Available upgrade notification
- `2025-10-26` [`#4801`](https://redirect.github.com/NginxProxyManager/nginx-proxy-manager/pull/4801) QoL: Link to dashboard 2.13

</details>
<details>
<summary><code>NLnetLabs/unbound</code> (1)</summary>

- `2026-11-25` [`#1557`](https://redirect.github.com/NLnetLabs/unbound/pull/1557) Close #1373: allow python and dynlib as wildcard modules in unbound-checkconf

</details>
<details>
<summary><code>opnsense/tools</code> (1)</summary>

- `2026-04-13` [`#505`](https://redirect.github.com/opnsense/tools/pull/505) remove zabbix 7.2 EOL

</details>
<details>
<summary><code>opnsense/hostwatch</code> (1)</summary>

- `2026-01-19` [`#18`](https://redirect.github.com/opnsense/hostwatch/pull/18) fix order of ARP/NDP movement log

</details>

</details>
<!-- PROUD-MOMENTS:END -->
