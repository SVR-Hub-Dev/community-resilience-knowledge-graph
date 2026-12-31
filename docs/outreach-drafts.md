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

## Message 4 — Designated community partner (Snowy Valleys): The Resilience Hub Incorporated

**Partner status:** agreement **CONFIRMED** (project owner confirmed 2026-12-31). No need to send this as a permission request — send only if you want a written kickoff summary of scope/boundaries and to collect their ABN and preferred organisational email (or trim to a short thank-you + scope recap).

- **How to send (verified public channel):** no public organisational email or phone number is published in the HTML of their site (checked 2026-12-31). Two options:
  1. **Send directly to your existing contact person at The Resilience Hub** (preferred if you already deal with them).
  2. **Official Contact Us form:** https://resiliencehub.org.au/contact-us/ — paste the body below into the message box, and include the subject line as the first line of the message if the form only has name/email/message fields.
  - Deliberately not used: a named individual's email/mobile printed in 2021 news articles — outdated and poor personal-data hygiene (C5).
- **Organisation facts verified (checked 2026-12-31):**
  - Website: https://resiliencehub.org.au/ and https://resiliencehub.org.au/about-us/ — independent, community-led organisation based in **Batlow** (Snowy Valleys Resilience Hub), established following the Dunns Road Bushfire (2020) recovery (from the Batlow Recovery Centre, with Resilience NSW funding). Uses an Asset Based Community Development (ABCD) approach and publishes community **Preparedness Guides** (e.g. https://resiliencehub.org.au/preparedness-guide-batlow/ ).
  - Publicly reported meeting venue in regional notices: 37 Pioneer Street, Batlow (per Transgrid community notices; not printed on the Hub's own static pages — treat as indicative only).
  - **ABN:** not found on public website pages or verified register results in this check — **collect their ABN from them when confirming** (needed for ABN-keyed `cr-organisation` identity per 2.1; do not guess). Not verified as an ACNC-registered charity in our search, so also note non-charity incorporated associations belong in our org spine via local URI + ABN, not ACNC alone (consistent with `identity-spine.md`).
- **Suggested subject:** Working together on Snowy Valleys community maps and services — Community Resilience Knowledge Graph pilot

> Dear The Resilience Hub team,
>
> We would like to work with **The Resilience Hub Incorporated** as our **Snowy Valleys community partner** in a non-commercial, open-source NSW research project — the **Community Resilience Knowledge Graph** (public repository and open governance rules: https://github.com/SVR-Hub-Dev/community-resilience-knowledge-graph ).
>
> We are testing the project in two contrasting areas: Byron Shire (many open council map layers) and Snowy Valleys (far fewer openly published local layers). We chose Snowy Valleys specifically because a resilience information system must work where data is sparse, not only in well-resourced areas. Your work on disaster preparedness, local recovery, and community Preparedness Guides — and your Asset Based Community Development approach — makes your perspective especially valuable.
>
> A specific boundary we want to state up front, because your ABCD work involves identifying community skills and capabilities:
>
> - **No personal data in our graph, ever (C5).** The graph never stores individual-level skill/capability inventories, personal contact details, or information about identifiable individuals. It stores only public organisational/venue facts (such as community centres, public preparedness information points, opening hours, or publicly listed services) and, at most, **aggregated/non-identifying summaries**. Individual-level assets identified through ABCD stay out of the graph entirely.
>
> What a small, time-boxed first step would look like:
>
> - A **30-minute scoping conversation** (at a time that suits your team) to confirm what you are comfortable validating and which topic matters most locally.
> - A first test batch of just **10–15 non-sensitive organisational/venue records** (for example, community centres, public assembly or preparedness information points referenced in preparedness guides) plus **1–2 local map-coverage gaps** you think official layers get wrong — checking both the **spatial** side (hazard/map coverage) and the **service** side (are listings current and accurate?).
>
> How we protect partners and official sources:
>
> - **Official sources are never overwritten.** Community observations sit alongside official records with source, date, and tier labelled; disagreements are tagged openly rather than silently resolved.
> - **Visible status and clear reasons within ~48 hours** for everything you send — including clear explanations if something cannot be accepted. We are explicitly testing that our feedback loop never goes silent.
> - **Strict neutrality on local government boundaries and de-amalgamation.** We know the Hub is a meeting place for diverse local groups. We take no position on boundary changes and model only officially proclaimed boundaries with dates attached.
>
> To set up that first 30-minute chat and make sure we get our organisation records right, could you point us to the best person/role to coordinate with (an **organisational email address** is preferred for ongoing communication), confirm your **organisation's ABN**, and suggest a couple of times that suit?
>
> Thank you for your work in the Snowy Valleys — we are keen to build this in a way that genuinely supports, rather than burdens, community-led resilience work.
>
> Kind regards,
> [Your name]
> [Role / organisation]
> [Reply-to email] | [optional phone]

---

## Reserve contacts (not first wave — keep load low per C11)

- **Tumut & District Neighbourhood Centre Inc** — `tumutdnc@bigpond.net.au` (ACNC-verified public email; ABN `82 232 776 832`), open Tue–Thu 9am–3pm, 173 Wynyard St, Tumut (`https://tumutdnc.com.au/contact`). Keep in reserve if an additional Snowy Valleys validation partner is needed — do not run parallel partner recruitment now that The Resilience Hub is designated.
- **Community Foundation for Snowy Valleys Region** (https://cfsnowyvalleys.org.au/ ) — website contact form only; reserve only.
- **Bellingen Shire partner hedge** (OzGREEN / Neighbourhood Centres of Bellingen Shire) — retain in reserve per `pilot-lga-shortlist.md` §4.
