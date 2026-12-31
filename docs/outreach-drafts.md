# Ready-to-send outreach emails (licences C3 / 1.2 and community partners 1.5)

Status: **DRAFTS for you to review and send from your preferred project email** (do not auto-send). All recipient addresses below were verified against official council pages or the ACNC Charity Register on **2026-12-31**.

## Before sending — quick checklist

1. Replace `[Your name]` / `[role / organisation]` and `[your phone number, optional]`. Suggested reply-to email: `SVR-Hub-Dev@outlook.com` (or another project mailbox you monitor daily — C8's 48h feedback commitment applies to partners too, so nominate someone who will read replies).
2. Public repo you can link for transparency: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph
3. Timing note: **Snowy Valleys Council offices are closed for the Christmas break until Monday 4 January 2027** (per official council Contact page, checked 2026-12-31). Sending now is fine — it will sit in the inbox queue — but do not expect a reply or send a follow-up before mid-January.
4. Keep politics neutral in Snowy Valleys correspondence: **do not take a position on de-amalgamation**. Refer only to published public process facts (council transition page / NSW OLG proclamations) and ask who the correct dataset contact is during transition.
5. When replies arrive: record licence text, grantor name/role, and date in `docs/source-inventory.md` and `docs/decision-log.md` (and per-assertion licence metadata for any ingested geometry), and keep community partner correspondence out of the public graph (C5: no personal data in the graph).

---

## Email 1 — Byron Shire Council: flood layer licence confirmation + bushfire attribution

- **To:** `council@byron.nsw.gov.au` (verified on Byron Council website; phone 02 6626 7000)
- **Suggested subject:** Open data licence confirmation request — Byron Flood Planning Area & Bushfire Vegetation Categories layers (community resilience research)

> Dear Byron Shire Council GIS and Flood Planning teams,
>
> We are building an open-source, non-commercial **Community Resilience Knowledge Graph** for NSW (project code and documentation are public here: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph). It combines authoritative NSW government baselayers with community-reported corrections. Our governance rules explicitly forbid overwriting official layers: community corrections are stored separately with source, date, and confidence, and CC-BY attribution is carried on every assertion.
>
> We have tested downloading Byron Shire spatial data published by Council on ArcGIS Online / FeatureServer, and before we write any ingestion contract or publish derived data we want to confirm licence terms in writing (per data.nsw open-data good practice):
>
> 1. **Flood layers** — `Flood Information General` FeatureServer, specifically layer 51 `Flood Planning Area` and layer 7715 `Flood Prone / Prone Land`:
>    - Service: https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Flood_Information_/FeatureServer
>    - ArcGIS Online item: `bb8765da68d84f4bbf4975da86917a67` (the `licenseInfo` field on this item is currently blank).
>    - **Request:** Could you confirm whether these layers are licensed for open reuse under Creative Commons (and which version, e.g. CC BY 4.0), or under specific licence/attribution terms we must follow? If only a subset of the service's layers is openly licensed, please indicate which layers.
>
> 2. **Bushfire layer** — `Bushfire Vegetation Categories` FeatureServer (layer 1403):
>    - Service: https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Bushfire_Vegetation_Categories/FeatureServer
>    - ArcGIS Online item: `7966ece0b64a41d09e861e757395127f`, which states "The data is licensed under Creative Commons CC BY" with link to `https://creativecommons.org/licenses/by/3.0/au/deed.en` (CC BY 3.0 AU), and includes the NSW Bush Fire Prone Land mapping attribution note.
>    - **Request:** Could you confirm this CC BY 3.0 AU statement applies to the current published version, and provide the exact attribution text (and any NSW RFS Bush Fire Prone Land acknowledgement) you require us to display alongside maps or derived outputs?
>
> If a formal open-data request form or data-sharing agreement is required instead of email confirmation, please point us to it and we will complete it.
>
> Thank you for your time — we are happy to share draft attribution wording for your review before any public use of the layers.
>
> Kind regards,
> [Your name]
> [Role / organisation or project team]
> [Reply-to email] | [optional phone]

---

## Email 2 — Snowy Valleys Council: BPL open download, Adelong vector licence, FPA reuse confirmation, transition data contact

- **To:** `info@svc.nsw.gov.au` (verified official email on Snowy Valleys Council "Contact Council" page; phone 1300 275 782)
- **Optional CC:** `comdev@snowyvalleys.nsw.gov.au` (Council Community Development team, from council news page — omit if you prefer single routing via `info@`)
- **Suggested subject:** Spatial data access and licence questions (Bush Fire Prone Land, flood studies) — community resilience research

> Dear Snowy Valleys Council team,
>
> We are an open-source, non-commercial research project building a Community Resilience Knowledge Graph for NSW (public repository: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph). It brings together authoritative NSW government data and community-reported corrections, with strict provenance and licensing rules: we never overwrite official data with community submissions, and we never bulk-use non-open or third-party-restricted layers.
>
> We are including Snowy Valleys as one of two test areas, in part because open local spatial datasets are fewer than in metropolitan/coastal LGAs — and we want to make sure we handle gaps and licences honestly. We would appreciate your help routing these questions to the Planning / GIS team and, where relevant, the de-amalgamation transition team:
>
> 1. **Bush Fire Prone Land (BFPL) polygons:** Where is the current Council-certified Bush Fire Prone Land spatial layer available for bulk download or GIS access? The NSW statewide BFPL download endpoint we located required a login/token, and we could not locate a Council-published open GIS feature service. Is there an open (e.g., CC BY) download link or licence terms you can point us to?
>
> 2. **Adelong flood vector layers (`3rd party licence`):** On the NSW Flood Data Portal (`snowy-valleys-council` organisation), we see:
>    - *Adelong Flood Study - Flood Planning Area*, *Flood Envelopes*, and *GIS Layers* tagged **3rd party licence** (Adelong reports are CC BY 4.0).
>    - Could you clarify who holds the copyright/third-party rights on those Adelong vector layers, and whether Council can authorise open reuse (e.g., CC BY 4.0) for our non-commercial community resilience mapping — or who we should approach? Unless confirmed in writing, we will not ingest those vectors.
>
> 3. **Tumut & Tumbarumba Flood Study Figure Layers (CC BY 4.0) — which layer to cite:** We verified that *Tumut Flood Study - Figure Layers* (CC BY 4.0, updated Nov 2026) and *Tumbarumba Flood Study – Figure Layers* (CC BY 4.0, updated June 2026) contain `FPA_extent` shapefiles in their FPA figure folders, which we selectively extracted using HTTP range requests.
>    - For accurate labelling, could you confirm what `FPA_extent` represents (is it the adopted **Flood Planning Area** under Council's floodplain risk management plan, or a model figure extent?), and provide any standard **attribution wording** Council expects when reusing these CC BY 4.0 layers (including mention of the study author/consultant if required)?
>
> 4. **Dataset custodianship during de-amalgamation:** For ongoing public dataset enquiries and licensing during the transition toward separate Tumut and Tumbarumba local government areas, who is the best contact role (Planning/GIS Manager vs. Transition Office), and are existing open-data URLs expected to remain stable? We will track official proclamation dates and boundary codes through NSW OLG publications.
>
> Thank you for your time. If a formal GIPA or open-data sharing form is the right channel for any part of this request, please let us know and we will submit it that way.
>
> Kind regards,
> [Your name]
> [Role / organisation or project team]
> [Reply-to email] | [optional phone]

---

## Email 3 — Community partner (Byron): Mullumbimby & District Neighbourhood Centre

- **To:** `manager@mdnc.org.au` (verified on ACNC Charity Register public profile; ABN `88 628 199 635`)
- **Website reference (can link in signature line if desired):** https://www.mdnc.org.au/
- **Suggested subject:** Local knowledge & map/listing accuracy — small NSW community resilience research pilot (30 min chat)

> Dear Manager and team at Mullumbimby & District Neighbourhood Centre,
>
> I am reaching out on behalf of a small, non-commercial, open-source NSW research project building a **Community Resilience Knowledge Graph** (open repository: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph). We are working in Byron Shire and Snowy Valleys to test whether a shared map of hazards and community services can be genuinely useful without misrepresenting local conditions.
>
> Neighbourhood centres are often the places that know when an official map or online service listing doesn't match reality on the ground. We are looking for **one community organisation in Byron Shire** willing to do a small, time-boxed validation test with us — for example:
>
> - spending **30 minutes** on a short call or in person to flag obvious errors or missing local detail in a handful of public map layers and community-centre listings; and
> - optionally reviewing **10–15 specific, non-sensitive community-centre/service facts** (e.g., public opening hours, accessibility notes, public contact channels, and local flood-map questions) and telling us what is wrong, stale, or missing.
>
> Our design rules are built around respecting contributors:
>
> - **No personal data in the graph, ever.** We only record organisational and public service facts — never details about identifiable individuals, clients, or staff personal details. (Staff names/titles are only used offline to coordinate with you.)
> - **We never overwrite official sources.** Your organisation's corrections are kept alongside official data, clearly labelled with who said what and when — never silently edited or blended.
> - **Visible status and plain reasons within 48 hours** on every suggestion you send us (where it sits in review, and a clear explanation if anything isn't accepted). Slow or silent rejection is a known failure mode we explicitly test against.
>
> There is no funding ask, no ongoing commitment, and no endorsement required — this is an early research pilot, and feedback on whether the whole process is too burdensome is just as valuable to us. We can share our open-source code and the draft governance rules with you first if helpful.
>
> Would someone on your team be open to a brief chat in the next couple of weeks? I am very happy to work around your schedule.
>
> Warm regards,
> [Your name]
> [Role / organisation]
> [Reply-to email] | [optional phone]

---

## Email 4 — Community partner (Snowy Valleys): Tumut & District Neighbourhood Centre

- **To:** `tumutdnc@bigpond.net.au` (verified on official ACNC Charity Register profile: https://www.acnc.gov.au/charity/charities/2b9d131b-38af-e811-a962-000d3ad24a0d/profile ; ABN `82 232 776 832`)
- **Timing / location context (verified):** 173 Wynyard Street, Tumut; office hours **Tuesday–Thursday, 9:00 am–3:00 pm** (per https://tumutdnc.com.au/contact ). Mention you know they are open Tue–Thu, so it is clear you did not email expecting weekday-9–5 staffing.
- **Suggested subject:** Local knowledge on maps and services — small Snowy Valleys community resilience pilot

> Dear Tumut & District Neighbourhood Centre team,
>
> I am contacting you from a small, non-commercial, open-source NSW research project building a **Community Resilience Knowledge Graph** (public repository: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph). We are testing it in two areas: Byron Shire (which publishes many open map layers) and **Snowy Valleys**, where fewer local map layers and online service lists are openly available.
>
> We specifically chose Snowy Valleys because most places in NSW do **not** have rich council GIS portals. When official map coverage is thin or partial — for example, flood study layers that mainly cover town centres — the biggest danger is a map giving confident but wrong "all clear" answers for surrounding areas. We are looking for **at least one community organisation in the Snowy Valleys region** willing to help us test that a map stays honest when data is sparse.
>
> What that would look like, in practical terms:
>
> - An initial **20–30 minute conversation** (phone or in person — we know your office is open Tuesday–Thursday, 9 am–3 pm) to hear what kinds of local information are hardest to get right, and whether reviewing a tiny test sample is realistic for your workload.
> - Optionally, checking **10–15 non-sensitive community-centre / community-service facts** (such as public hours, public contact details, or what local emergency/community spaces exist) and telling us where official map layers miss local hazards or gaps.
>
> Our commitments to participants:
>
> - **No personal data in the graph, ever.** Only organisational/public service facts and non-identifying aggregates — never information about clients, individuals' circumstances, or staff personal details.
> - **Official sources are never overwritten.** Community observations are stored alongside them, labelled by source and date, with disagreements shown openly.
> - **Visible status and clear reasons within ~48 hours** for anything you submit — never silent or unexplained rejection.
> - **Neutrality on local government boundaries.** Our project takes no position on de-amalgamation; it only uses publicly proclaimed boundary geometry with dates attached.
>
> If you know another local organisation (e.g., in Tumbarumba, Adelong, or Batlow) that might be better placed for this, we would be grateful for a suggestion. No ongoing commitment or public endorsement is required.
>
> Thank you for your work in the community — we appreciate any time you can spare.
>
> Kind regards,
> [Your name]
> [Role / organisation]
> [Reply-to email] | [optional phone]

---

## Optional follow-up list (not first wave — keep load low per C11)

- **Community Foundation for Snowy Valleys Region** (https://cfsnowyvalleys.org.au/ ) — website contact form available (no verified public organisational email found in our check, so not listed as a direct address). Useful if NCOBS/TDNC are unavailable.
- **Bellingen Shire partner hedge** (OzGREEN / Neighbourhood Centres of Bellingen Shire) — retain in reserve per `pilot-lga-shortlist.md` §4; do not approach now to avoid spreading steward capacity across three LGAs before 1.5 is tested in two.
