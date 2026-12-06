# First-Party Remote Rule Sets

## What is active

The importable profile references five rule sources from this public repository in `[filter_remote]`. They are authored and maintained here; no third-party filter feed is loaded.

| Source | Forced policy | Scope |
|---|---|---|
| [`lan.list`](../rulesets/lan.list) | `direct` | Explicit IPv4 private, shared, link-local, and loopback ranges plus IPv6 unique-local, link-local, and loopback ranges. |
| [`cn-media.list`](../rulesets/cn-media.list) | `proxy` | The five user-specified Douyin host suffixes listed below; not all China domains or complete app/CDN allowlists. |
| [`school.list`](../rulesets/school.list) | `proxy` | School portals (JJC, Lane CC), school email and account sign-in (Google, Microsoft, Mimecast), Duo Security two-factor, and Okta single sign-on domains. |
| [`proxy-services.list`](../rulesets/proxy-services.list) | `proxy` | Selected developer, AI, and global content-service domains. |
| [`direct-cn.list`](../rulesets/direct-cn.list) | `direct` | Existing selected mainland China service domains, followed by the China GeoIP fallback. |

Quantumult X's `force-policy` parameter makes each remote resource use its configured policy. The profile defines no custom policy groups in `[policy]`; every rule resolves to a built-in policy. The optional [`privacy-reject.optional.list`](../rulesets/privacy-reject.optional.list) is not loaded and has no effect unless you deliberately configure it. Its Facebook entries cover only peripheral ad/tracker domains (Audience Network, web pixels); sponsored posts in the Facebook app feed are delivered from the same first-party `graph.facebook.com` API as regular content and cannot be filtered by domain rules without breaking the app.

`lan.list` explicitly covers RFC 1918 IPv4, carrier-grade NAT (`100.64.0.0/10`), IPv4 link-local and loopback, IPv6 unique-local (`fc00::/7`), IPv6 link-local (`fe80::/10`), and IPv6 loopback. The same ranges are mirrored in `[filter_local]` and `excluded_routes` is preserved, so basic LAN routing does not depend on the remote list being fetched. (An earlier version used a local `geoip, lan, direct` rule; Quantumult X's GeoIP lookup uses country codes and has no `lan` code, so that rule could never match and was replaced with the explicit CIDRs.)

## CN media (Douyin) domain scope

The active cn-media set contains exactly five host suffixes, all specified by the user for Douyin routing via the `Proxy` policy. The former `BackCN` policy group has been removed from the profile entirely.

| Rule suffix | Scope |
|---|---|
| `live.douyin.com` | Douyin official live site |
| `amemv.com` | User-specified Douyin suffix |
| `snssdk.com` | User-specified Douyin suffix |
| `douyinvod.com` | User-specified Douyin suffix |
| `douyinpic.com` | User-specified Douyin suffix |

Each entry matches its named host and subdomains, but does not match the registrable parent domain unless that parent is listed. These suffixes are not a claim of complete app/API/CDN coverage; other traffic may use additional domains. Former BackCN entries (`bilibili.com` web hosts, `v.qq.com`, `y.qq.com`, `music.163.com`) were removed at the user's direction: Bilibili and Tencent hosts now follow the explicit `direct` suffixes in `direct-cn.list`, and `music.163.com` falls back to the China GeoIP direct rule. Add further endpoints only when supported by reliable service-domain evidence and, ideally, confirmed in Quantumult X's activity log.

## School, sign-in, Duo, and Okta domain scope

The school set routes the user's school traffic via the generic `proxy` policy, ahead of the broader `proxy-services.list`, so the specific sign-in suffixes below win over the generic `google.com` suffix:

| Rule suffix | Scope |
|---|---|
| `jjc.edu` | Joliet Junior College portal and services |
| `lanecc.edu` | Lane Community College portal (myLane) and student Google email (`@my.lanecc.edu`) |
| `accounts.google.com`, `mail.google.com` | Google account sign-in and school Gmail |
| `microsoftonline.com`, `office.com`, `office365.com` | Microsoft account sign-in and school Office services |
| `mimecast.com` | School email security gateway |
| `duosecurity.com` | Duo two-factor prompts and APIs, e.g. `api-*.duosecurity.com` and `*.login.duosecurity.com` |
| `okta.com`, `oktapreview.com`, `okta-emea.com` | Okta single sign-on orgs, e.g. `<org>.okta.com` (Okta's official required-domain list) |
| `oktacdn.com` | Okta sign-in widget assets |

`duo.com` is intentionally not listed: Duo's end-user prompts, SSO, and APIs are hosted on `duosecurity.com`, not on the `duo.com` marketing/docs site. Okta orgs on a custom sign-in domain (not an `*.okta.com` host) are not covered; add the exact custom host only if a school's login page is observed using one in Quantumult X's activity log.

## Match order and priority

The active profile is arranged as follows:

1. `[filter_local]`: the explicit LAN CIDR ranges mirrored from `lan.list` for local-network traffic.
2. First `[filter_remote]` resource: explicit IPv4/IPv6 LAN CIDRs use `direct` as a remote, auditable complement to the local rule.
3. Next remote resource: the five Douyin suffixes in `cn-media.list` use `proxy`.
4. Next remote resource: school, sign-in, Duo, and Okta suffixes use `proxy`.
5. Next remote resource: selected generic proxy-service suffixes use `proxy`.
6. Last remote resource: existing explicit China service suffixes use `direct`, then its final `geoip, cn, direct` rule handles remaining connections whose resolved IP is in China.
7. `final, proxy` handles traffic that matched none of the above.

Keep `cn-media.list` before the direct-China resource: the latter intentionally contains broad service suffixes such as `bilibili.com`, `douyin.com`, and `qq.com`. Thus `live.douyin.com` can use the more specific proxy route first, while other matching China-service subdomains remain on the existing direct policy. The GeoIP rule stays at the very end of the remote resources, rather than in `[filter_local]`, so it cannot shadow explicit host rules. The profile's generic proxy and direct rules otherwise remain separate.

Financial, government, and work services are not added to the cn-media list. They continue to use existing explicit rules where present; connections to China-resolved IPs otherwise reach the GeoIP-direct fallback. Existing work or global services explicitly covered by `proxy-services.list` remain on the generic `proxy` policy. This is not a promise that every service is fully covered: review actual match logs for your apps and decide whether a separate explicit rule is needed.

A `host-suffix` entry matches the listed domain and its subdomains, not merely strings that happen to end with the same characters; for example, `github.com.attacker.invalid` is not a match for `github.com`.

## No return-to-China policy group

The profile previously offered a `BackCN` selector for return-to-China routing; it was removed at the user's direction, and the cn-media suffixes now use the built-in `proxy` policy. No subscription URL or user-specific mainland node was ever supplied to this repository. If you want return-to-China routing later, define your own policy group in `[policy]` and point the relevant rules at it yourself.

## Optional privacy blocks

The optional reject list includes ad and analytics domains that may also be used by site features, attribution, or embedded content. Blocking them can cause breakage. It is deliberately excluded from the profile. If you choose to use an entry, review it first and configure it as a separate remote resource or add selected entries to `[filter_local]`; rebuild and run the checks afterward.

## Change and test

1. Add or remove a three-column Quantumult X rule in the relevant `.list` file. `lan.list` uses explicit `ip-cidr`/`ip6-cidr` ranges; domain sets use `host-suffix, domain, policy`. Keep `geoip, cn, direct` as the final active rule in `direct-cn.list`.
2. Keep `lan.list` first, cn-media rules second, school rules third, selected generic proxy rules fourth, and direct-China rules with GeoIP fallback last. Avoid broad `host-keyword` matches and speculative domains.
3. Run `python3 tools/build_config.py` to update the generated remote-resource block in `Quantumult-X.conf`.
4. Run `python3 tools/build_config.py --check`, `python3 tools/validate_config.py`, and `python3 tools/test_rules.py`.
5. After publication, update remote resources in Quantumult X and confirm effective policies in its match/activity logs; local tests cannot test the provider's node geography or every app dependency.

The remote lists are served from `raw.githubusercontent.com`; Quantumult X needs network access to that host to download or update them. Regression cases in [`../tests/rule-cases.tsv`](../tests/rule-cases.tsv) cover LAN CIDR membership, Douyin proxy-versus-direct precedence, suffix boundaries, the GeoIP-direct fallback for simulated China IPs, and the final proxy fallback. Do not add a provider subscription, private credentials, or MITM certificate material to this repository.

For resource syntax and parameters, see the official [Quantumult X sample configuration](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf).
