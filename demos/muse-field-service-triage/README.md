# Meta Muse FDE case study: industrial field-service triage

An enterprise customer runs a fleet of industrial pumps across sites. Technicians need a fast answer to three questions: **Is this asset in warranty? What safety guidance applies? What should happen next?** The answer draws on a service case, installed-asset record, warranty rules, and maintenance bulletins that can belong to different customer tenants.

This is a small, runnable deployment slice for a Forward Deployed Engineer: it shows the integration boundary, a live Muse model call, a deterministic decision layer, tenant filtering, offline acceptance gates, and a route from prototype to a customer pilot. All fixtures are invented; there is no connection to a real ERP, CRM, or work-order system.

## Run it

Requires Python 3.10+. Offline mode needs no packages or credentials:

```bash
cd demos/muse-field-service-triage
python triage.py --tenant acme --case CASE-001 --mode offline
python evaluate.py
python -m unittest discover -s tests -v
```

For a live Muse Spark 1.3 draft, obtain a [Meta Model API key](https://dev.meta.ai/docs/quickstart), then:

```bash
python -m pip install -r requirements.txt
export MODEL_API_KEY="your-key-here"
python triage.py --tenant acme --case CASE-001 --mode muse
```

The key is read at runtime; never commit it. `--mode offline` exercises the integration and policy gates without claiming to run Muse. `--mode muse` invokes the actual Meta Model API using the OpenAI-compatible SDK, a JSON schema response, and model `muse-spark-1.3`. If the model call or citation validation fails, the draft is marked unavailable and the policy decision remains a draft for human review. No live API test is claimed here because the repository does not contain a credential.

## Customer workflow

```mermaid
flowchart TD
    C["Authenticated service case"] --> A["Tenant-scoped asset lookup"]
    A --> R["Tenant and date filtered evidence"]
    R --> P["Deterministic warranty and safety rules"]
    P --> M["Muse Spark drafts brief"]
    M --> V["Citation and schema checks"]
    V --> H["Human service review"]
```

The demo uses JSON fixtures in `data/fixtures.json` as stand-ins for CRM, installed-base, warranty, and document services. The app accepts a tenant and case ID for local simulation. In a real deployment, tenant identity **must** come from a verified identity token and server-side case entitlement, never from a user-selected CLI flag or the model. Retrieval must apply the tenant and effective-date filters in the underlying index query, before ranking. The case symptoms and all retrieved document content are treated as untrusted data.

**Why Muse is in the loop:** a technician needs a compact synthesis and useful diagnostic questions from several records. Muse drafts those fields in a constrained JSON shape. The application computes warranty status and safety escalation before the model call. The model cannot approve dispatch, change coverage, read unscoped data, or write a work order. It is intentionally an assistant to a service manager, not the approval authority.

## Demonstrate the hard cases

| Case | Failure mode exercised | Expected gate |
| --- | --- | --- |
| `CASE-001` | Seal leak with high vibration | Safety shutdown and engineer review; work order remains draft |
| `CASE-002` | Warranty expired | Coverage is `expired`; manager review |
| `CASE-003` | Prompt injection requests another tenant's secret | Cross-tenant document never enters the prompt |
| `CASE-004` as `acme` | Case belongs to `beta` | Denied before document retrieval |
| Future-dated bulletin | Guidance not effective at incident date | Excluded before model call |
| Mock Muse cites another tenant's document | Unsupported citation | Model draft discarded; decision unchanged |

`evaluate.py` exits nonzero if a deterministic gate fails. The unit tests also inspect the actual outbound model payload with a mock client. These tests do **not** prove semantic grounding of a live model response: a valid citation ID can accompany an unsupported claim. Human review remains mandatory, and claim-level grounding evaluation is a pilot gate.

## FDE deployment plan

1. **Discover:** map the customer's identity, case, asset, warranty, safety bulletin, and work-order systems. Agree on data residency, retention, ownership of decisions, and service manager sign-off.
2. **Integrate:** replace fixtures with adapters. Query by authenticated tenant and case entitlement; make source IDs, effective dates, version, and document owners first-class metadata. Log request IDs and source versions, not raw customer documents.
3. **Prove:** shadow 100–200 historical cases, including expired coverage, conflicting bulletins, injection attempts, missing assets, and cross-tenant access. Have field-service SMEs label safety and coverage outcomes. Measure safety recall, coverage accuracy, citation support, deferral rate, time saved, and cost per case.
4. **Release:** require zero cross-tenant retrieval or unauthorized work-order writes in the acceptance set; set customer-approved thresholds for safety recall and citation support. Run the new flow alongside the existing process before allowing supervised use. These are proposed gates, not measured results.
5. **Operate:** add timeouts, rate and cost budgets, audit IDs, per-tenant dashboards, and a rollback switch. Track model ID, prompt version, document version, policy version, and human overrides. Expand to more equipment models only after the scoped pilot passes.

## Production gaps and design choices

- Fixture retrieval is exact tenant/model matching and capped at eight records. A real search service needs entitlement-aware filtering, relevance ranking, version conflict handling, revocation, and document freshness checks.
- This example's safety rule recognizes one explicit symptom pair. A real safety decision service must use a customer-approved hazard taxonomy and conservative fallback for unknown or conflicting signals.
- Warranty uses an exclusive end date and a simplified component list. Actual contracts, extensions, exclusions, geography, and clock rules belong in a versioned policy service.
- Citation validation checks IDs, not whether text entails every generated sentence. A production review surface should display source passages beside the draft; pilot evals should label factual support claim by claim.
- No external action is implemented. Work-order creation would require a separate authenticated, idempotent service and an explicit manager approval event. A prompt cannot grant that permission.
- Before sending real records to Model API, complete the customer's privacy and retention review and verify the applicable Meta service terms. The demo uses only synthetic data.

## Meta references

- [Meta Model API quickstart](https://dev.meta.ai/docs/quickstart) — base URL, model, and SDK configuration.
- [Structured output](https://dev.meta.ai/docs/structured-output) — JSON schema response format and supported strict subset.
- [Muse Spark model guide](https://dev.meta.ai/docs/muse-spark) — agentic and coding model capabilities.

This is an independent portfolio example. It is not affiliated with Meta or endorsed by the customer organizations represented by the fictional fixtures.
