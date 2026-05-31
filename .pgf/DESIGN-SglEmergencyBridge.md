# DESIGN — SGL-Emergency Bridge MVP

> PGF design output. Reference doc: `docs/AI_Semantic_Interop_Layer_spec_v0.3.md` §12 MVP.
> Scope: **CAP alert → EDXL-RM resource-request type draft + governance**.
> Core invariants: ① type/quantity separation ② raw source always retained
> ③ uncalibrated confidence=null + forced approval ④ automation-bias-resistant friction.

---

## 1. Gantree — system structure

```text
SglEmergencyBridge // SGL-Emergency Bridge MVP (in-progress) @v:0.3
    Models // common data structures (done)
        SemanticObject // common semantic object (event/location/time/inferred/provenance/trust/audit)
        InferredActions // resource_types + relations + quantities
        ResourceQuantities // status-based quantity track (pending_human_input / rule_estimated / confirmed)
        TrustMeta // confidence(calibrated or null) + calibration_method + requires_human_approval
        GovernanceDecision // allow/require_human/require_authority/block + reasons
        ApprovalView // view shown in friction UI (counter_evidence, low_conf_fields, quantity_locked, pace_guard)
        AuditRecord // immutable audit record
    Adapters // protocol adapters (done)
        CapParser // CAP XML/dict → structured + signature/source verification
            # input: raw CAP (dict or xml str)
            # process: validate required fields → judge signature_valid, source_authority_verified
            # output: ParsedCap + ProvenanceResult
            # criteria: block forged/missing-required messages (>=95%), parse success rate >=99%
    Normalizer // AISIL semantic normalization (done)
        NormalizeCap // ParsedCap → SemanticObject (CAP severity/urgency/certainty mapping)
            # input: ParsedCap
            # process: CAP→NIEM/CAP mapping + enforce raw_source_retained=true
            # output: SemanticObject (inferred empty)
            # criteria: semantic-object creation success >=95%, raw traceability 100%
    Inference // inference engine — type only (done)
        InferResourceTypes // event → resource "type" inference
            # AI_infer_resource_types: event features → resource_types
            # deterministic rule-based impl, AI extension point made explicit
        InferCausalRelation // location→jurisdiction, severity→priority, damage→hospital_query types
        QuantityTrack // quantities on a separate track — no standalone AI (done)
            # rule_based_quantity if external_data, else pending_human_input
            # criteria: 0 standalone-AI quantity estimations
    Calibration // confidence calibration (done)
        CalibrateConfidence // raw_score → calibrated value or null
            # isotonic approximation + ECE; ECE>=0.05 or insufficient samples → null + force_human
            # criteria: assign a value only when ECE<0.05
    Governance // governance guard (done)
        GovernanceGuard // authority/policy/threshold checks → GovernanceDecision
            # encodes §8.1 approval policy table: type_draft=require_human, quantity_confirm=require_human/authority, dispatch=block
            # confidence null → force require_human
    Drafter // target protocol draft (done)
        DraftEdxlRm // SemanticObject + types → EDXL-RM draft (type confirmed, quantity unconfirmed)
            # criteria: quantity is omitted/locked when status != confirmed
    Approval // automation-bias-resistant approval (done)
        BuildApprovalView // build view: counter-evidence on top, force low-confidence ack, quantity lock, pace warning
        EvaluateApproval // apply decision + pace guard (warn on abnormally fast approval)
            # asymmetry: abort 1-click, approval multi-confirmation
    Sicp // SICP block builder (done)
        BuildSicp // SICP 0.3 block for A2A payload (intent/mapping/governance/audit/fallback)
    Audit // immutable audit store (done)
        AuditStore // append-only record + hash chain (tamper detection)
            # criteria: audit log creation rate 100%
    Pipeline // processing-flow orchestration (done)
        RunBridge // Ingest→Normalize→InferType→Quantity→Calibrate→Govern→Draft→Approve→Dispatch→Audit
            # aggregate all step results into BridgeResult, audit append at each step
    Tests // verification (done)
        TestParsing // CAP parse/signature/forgery block
        TestNormalize // semantic-object mapping/raw retention
        TestInferenceTypeOnly // type output + no standalone quantity estimation
        TestCalibration // ECE threshold → null/force_human
        TestGovernance // policy table branching
        TestApprovalAntiBias // quantity gate/low-confidence lock/pace guard
        TestAuditImmutable // hash chain tamper detection
        TestPipelineE2E // CAP→EDXL-RM full flow + evaluation metrics
```

## 2. Core PPR (def)

```python
def run_bridge(raw_cap: dict, calib_history: CalibrationSet,
               external_data: Optional[GeoData] = None,
               human_quantity: Optional[dict] = None) -> BridgeResult:
    """CAP → EDXL-RM type draft + governance, the full flow."""
    # acceptance_criteria:
    #   - raw_source_retained=true always
    #   - if resource_quantities.status != confirmed, draft quantities stay unconfirmed
    #   - if confidence is null, force requires_human_approval=true
    #   - audit append every step, hash chain intact
    parsed, prov = parse_cap(raw_cap)                       # signature/source verification
    if not prov.signature_valid or not prov.source_authority_verified:
        return BridgeResult(blocked=True, reason="unverified_source", audit=...)
    obj = normalize_cap(parsed, prov)                       # common semantic object
    types = AI_infer_resource_types(obj)                    # type only (AI)
    relations = AI_infer_causal_relation(obj)
    quantities = quantity_track(obj, types, external_data, human_quantity)  # no standalone AI
    trust = calibrate_confidence(raw_type_score(obj, types), calib_history)
    decision = governance_guard(obj, types, quantities, trust)
    draft = draft_edxl_rm(obj, types, quantities)          # locked when quantity unconfirmed
    view = build_approval_view(obj, types, quantities, trust, decision)
    sicp = build_sicp(obj, types, quantities, trust, decision)
    audit = audit_store.append_all(parsed, obj, types, quantities, trust, decision, draft)
    return BridgeResult(obj, types, quantities, trust, decision, draft, view, sicp, audit)
```

## 3. Invariants (enforced by tests)

1. **type/quantity separation** — quantities only via rule/human; no AI path (separated in code, guaranteed by tests)
2. **raw retention** — raw_source_retained=true, raw object kept
3. **uncalibrated confidence** — ECE>=0.05 or insufficient samples → confidence=null + force_human
4. **automation bias** — quantity gate, force low-confidence ack, pace guard, abort asymmetry
5. **audit integrity** — append-only + hash chain

## 4. Definition of Done (DoD)

- All leaf nodes implemented + matching tests pass
- Tests measuring the `docs §13` evaluation metrics included (type adequacy, 0 standalone quantity estimations, ECE, raw traceability 100%, audit 100%)
- pytest green
