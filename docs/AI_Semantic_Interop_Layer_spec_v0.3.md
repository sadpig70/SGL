# AI Semantic & Governance Layer for Agent Communication — Spec v0.3

## 0. Document overview

This document defines a middleware layer that **normalizes, infers, and relays
semantics** between different application/agent protocols, and on top of that
**enforces provenance, approval, and audit (governance)**.

The intended audience is engineers working on distributed systems, agent
communication, and disaster-response systems.

The core definition is a single sentence:

> This layer does not replace transport protocols. **It sits on top of existing
> transport/agent protocols (e.g. A2A) and (1) normalizes semantics across
> protocols into a common object, (2) infers unstated follow-up actions and
> required resources, and (3) enforces provenance, confidence, approval, and
> audit on every transformation — a semantic + governance layer.**

The name is unified as **SGL (Semantic & Governance Layer)**. The internal
message convention is **SICP (Semantic Intent Communication Protocol)**, and the
semantic normalization engine is **AISIL (AI Semantic Interoperability core)**.

---

## 1. What it is, and what it is not

We first head off the point engineers most commonly misunderstand when meeting SGL.

```text
SGL_Scope // SGL scope definition (done)
    Is // what SGL does
        SemanticNormalization // protocol message → common semantic object
        CrossProtocolInference // event → follow-up action/required resource inference
        GovernanceEnforcement // enforce provenance/confidence/approval/audit
        ProtocolTranslationDraft // generate a "draft" target-protocol message
    IsNot // what SGL does not do
        TransportReplacement // not a replacement for IP/TCP/QUIC/A2A
        AutonomousCommand // not standalone command execution in life/disaster domains
        FormatConverterOnly // not a simple field-mapping gateway
        UniversalOntologyOwner // not the owner of a single global ontology
```

SGL is a **stateful semantic/governance overlay** operating above the transport
layer. Transport is delegated to existing protocols.

---

## 2. Standards landscape and positioning

SGL was not designed in a vacuum. We first clarify what already-operational
standards cover and what they leave empty. Without understanding this table you
cannot see SGL's reason to exist.

| Standard/protocol | Layer | Covers | Leaves empty (= SGL's place) |
|---|---|---|---|
| CAP (OASIS) | application | all-hazards alert message format | no alert→resource-request inference |
| EDXL-RM (OASIS) | application | resource request/offer message format | no inference of which resource/quantity is needed |
| EDXL-HAVE (OASIS) | application | hospital bed/ER/service status format | (already a standard — not a new integration target) |
| EDXL-DE (OASIS) | distribution | routing/distribution of CAP/RM/HAVE messages | no semantic inference/governance |
| NIEM EM Domain | data model | common disaster-domain data model (canonical) | no AI inference/real-time governance |
| MCP (Anthropic) | agent↔tool | agent access to tools/data | stateless — no audit/policy/lineage |
| A2A (Linux Foundation) | agent↔agent | inter-agent discovery/message/task delegation | stateless — no audit/policy/lineage, no semantic normalization |
| OSI (Open Semantic Interchange) | semantic definition | vendor-neutral semantic-definition sharing format | no runtime inference/disaster-domain governance |

Two key conclusions:

1. **"Format interoperability" in the disaster domain is already largely solved.**
   CAP, EDXL-RM, EDXL-HAVE, EDXL-DE, and NIEM provide a common data model and a
   distribution framework. Therefore SGL must not become a "format converter."
   That market is not empty.
2. **Agent protocols (A2A/MCP) have standardized transport/discovery/delegation,
   but do not natively carry audit/policy/lineage/semantic-normalization.** That
   blank is SGL's place.

So SGL's position is as follows.

```text
SGL_Positioning // positioning (done)
    Transport // transport layer — delegated
        A2A // inter-agent transport/discovery/delegation
        MCP // agent↔tool
        EDXL_DE // disaster message distribution
    SGL_Layer // SGL — the layer on top of A2A/MCP
        ReuseCanonicalModel // reuse existing semantic models like NIEM/OSI (no reinvention)
        AddInference // add the "inference" existing models lack
        AddGovernance // add the "governance" existing protocols lack
```

SGL is **middleware that interprets an A2A message payload as a semantic object,
attaches governance to inferred follow-up actions, and flows it back out over
A2A.**

---

## 3. Reference architecture

```text
SGL_Architecture // overall architecture (in-progress) @v:0.3
    DomainProtocols // domain protocols (application)
        CAP // disaster alert
        EDXL_RM // resource request
        EDXL_HAVE // hospital status (existing standard)
        Drone_API // drone dispatch
        Robot_API // robot cooperation
        IoT_MQTT // smart-city sensors
    SGL_Core // SGL core
        ProtocolAdapter // protocol adapter (parse/signature verification)
        AISIL_Normalizer // semantic normalization → common semantic object
        InferenceEngine // inference engine (type inference / quantity separation)
        ConfidenceCalibrator // confidence calibration
        GovernanceGuard // governance guard (authority/approval/audit)
        TargetDrafter // target-protocol draft generation
    TransportOverlay // transport overlay — delegated
        A2A // inter-agent
        MCP // tool access
        EDXL_DE // disaster distribution
        QUIC_TLS // lower transport
    HumanAuthority // human/institutional control
        ApprovalUI // friction-by-design approval UI
        Override // override/abort authority
        AuditStore // immutable audit store
```

The data flow is always in this order.

```text
SGL_Flow // processing flow (in-progress)
    Ingest // receive source protocol message + verify signature
    Normalize // create common semantic object
    InferType // infer follow-up action/resource "type" (AI)
    EstimateQuantity // estimate resource "quantity" (rule/template + human input)
    Calibrate // attach calibrated confidence score
    Govern // check authority/policy/threshold
    Draft // generate target-protocol draft
    Approve // human/institutional approval (friction by design)
    Dispatch // on approval, send to target protocol
    Audit // immutable record of the whole process
```

---

## 4. Common semantic object

This is SGL's central data structure. However, **this object is not a new
ontology that SGL invents.** As much as possible it reuses the NIEM EM Domain and
OSI semantic definitions, and adds only inference/governance metadata on top.

```yaml
common_semantic_object:
  # --- 1. semantics normalized from existing standards (NIEM/CAP mapping) ---
  event:
    id: "evt-2026-05-31-0001"
    type: "earthquake"          # NIEM EM event taxonomy reference
    severity: "extreme"         # CAP severity mapping
    urgency: "immediate"        # CAP urgency mapping
    certainty: "observed"       # CAP certainty mapping
  location:
    type: "polygon"
    coordinates: [[37.0001,127.0001],[37.0010,127.0001],[37.0010,127.0010]]
  time:
    observed_at: "2026-05-31T10:15:00+09:00"
    valid_until: "2026-05-31T12:15:00+09:00"

  # --- 2. inference SGL adds (absent from existing standards) ---
  inferred_actions:
    resource_types:              # AI inference: "type" only
      - search_and_rescue_team
      - ambulance
      - rescue_robot
      - drone_mapping_unit
    resource_quantities:         # rule/template+human: "quantity" on a separate track
      status: "pending_human_input"   # no standalone AI estimation
      method: null

  # --- 3. governance metadata SGL enforces ---
  provenance:
    source_protocol: "CAP"
    source_message_id: "cap-alert-20260531-001"
    source_authority_verified: true
    signature_valid: true
  trust:
    type_inference_confidence: 0.91   # calibrated value (§6) — null if uncalibrated
    calibration_method: "isotonic-v1"
    requires_human_approval: true
  audit:
    transformation_id: "sgl-transform-20260531-001"
    raw_source_retained: true
    explanation_available: true
```

### 4.1 Stated design limits (read this)

The common semantic object follows the canonical-model pattern and carries two
inherent, chronic limits. Implementers must design assuming them.

```text
CanonicalModel_Limits // canonical model limits (done)
    LossyRisk // loss risk
        # absorbing every protocol's semantics into a single object can make
        # certain protocol-specific fields inexpressible.
        # mitigation: enforce raw_source_retained=true, always keep the raw source in fallback
    BloatRisk // bloat risk
        # as domains grow, the common object expands toward the union of all semantics.
        # mitigation: split into per-domain profiles; keep the core at the minimal common set
```

The source message is **always retained** even after transformation. The common
object is only a view for inference/routing, not the authoritative source.

---

## 5. Inference engine — type / quantity separation

This is the most dangerous and most valuable part of SGL. There is a single
design principle.

> **The AI infers "what type of resource is needed (type)." The AI does not
> estimate "how much is needed (quantity)" on its own.**

Quantity estimation cannot be trusted without external data such as population
density, building structure, and historical-casualty models; in life domains,
unverified quantity inference is a direct danger.

```python
def infer_response(event: SemanticObject) -> InferredActions:
    """event → follow-up action inference. type via AI only, quantity separated."""
    # acceptance_criteria:
    #   - resource_types may be AI-inferred
    #   - resource_quantities allowed only via rule/template or human input
    #   - no standalone AI quantity estimation without external data

    # --- type inference (AI cognitive operation) ---
    types: list[str] = AI_infer_resource_types(event)   # judgment/reasoning
    relations: list[Relation] = AI_infer_causal_relation(event)

    # --- quantity estimation (determinism first, AI only assists) ---
    quantities = ResourceQuantities(status="pending")
    if external_data_available(event.location):
        # rule/template: deterministic estimation from population/building data
        quantities = rule_based_quantity(event, types, load_geo_data(event.location))
        quantities.status = "rule_estimated"
    else:
        # no data → request human input — do not present an AI estimate
        quantities.status = "pending_human_input"

    return InferredActions(types=types, relations=relations, quantities=quantities)
```

### 5.1 Relation inference types (scope of type inference)

| Relation type | Example (type only) |
|---|---|
| event→resource_type | earthquake → search_and_rescue, ambulance, drone_mapping |
| location→jurisdiction | location → identify responsible rescue authority |
| severity→priority | extreme → critical priority |
| damage→hospital_query | many possible injuries → query EDXL-HAVE status |
| event→mapping_needed | flooding/collapse → drone aerial mapping type |

Quantity (`ambulance: 12`) is **not** an output of the table above. It is
determined only on a separate track.

---

## 6. Confidence calibration

The confidence attached to inference **is meaningless and dangerous unless
calibrated.** An uncalibrated score is recorded as `null` in the object.

```python
def calibrate_confidence(raw_score: float, history: CalibrationSet) -> Calibrated:
    """Calibrate the raw model score to match the actual hit rate."""
    # acceptance_criteria:
    #   - the calibration curve is learned from past human approvals/rejections
    #   - reliability-diagram ECE (Expected Calibration Error) < 0.05
    #   - if not calibratable (insufficient data), confidence = null, force human_approval

    calibrated = isotonic_regression(raw_score, history.labels)
    ece = expected_calibration_error(history)
    if ece >= 0.05 or history.size < MIN_SAMPLES:
        return Calibrated(value=None, method=None, fallback="force_human")
    return Calibrated(value=calibrated, method="isotonic-v1")
```

Calibration data is collected continuously from the human approval/rejection
history. That is, the approval UI (§8) is both a governance device and a source
of calibration data.

---

## 7. SICP — message convention over A2A

SICP is not a new transport protocol. It is **a semantic/governance convention
carried in the payload of an A2A message.** A2A handles the envelope and routing,
and SICP handles the meaning, provenance, and approval state of the contents.

```yaml
# the SICP block carried inside A2A message.payload
sicp_version: "0.3"
carrier: "A2A"                  # transport delegated to A2A

intent:
  type: "protocol_bridge"
  source: "public_disaster_alert"
  target: "emergency_resource_request"
  objective: "draft_rescue_resource_request"

semantic_object_ref: "evt-2026-05-31-0001"   # §4 common-semantic-object reference

mapping:
  - rule: "earthquake + extreme + urban -> [SAR, ambulance, drone_mapping] (types only)"
    confidence: 0.91            # §6 calibrated value
    quantity_status: "pending_human_input"

governance:
  source_verified: true
  human_approval_required: true
  authority: "emergency_operation_center"

audit:
  transformation_id: "sgl-transform-20260531-001"
  raw_source_retained: true
  explanation_required: true

fallback:
  mode: "human_operator_review"
  raw_message_available: true
```

The **audit/policy/lineage** that A2A/MCP lack are supplemented by this SICP
block. This is the differentiating value SGL adds to the A2A ecosystem.

---

## 8. Safety design — preventing automation bias

The most common safety-design failure is the assumption "we placed a human
approval step, so it is safe." **Under disaster time pressure, an overloaded
approver passes the AI draft without review (automation bias).** A perfunctory
approval merely shifts responsibility to the human; it does not reduce risk.

Therefore the approval UI includes **intentional friction** in its design.

```text
ApprovalUI_AntiBias // automation-bias-resistant approval UI (designing)
    SurfaceCounterEvidence // the AI highlights its own counter-evidence
        # surface signals that weaken the inference (low-confidence fields, conflicting sources) on top
    HighlightLowConfidence // force acknowledgement of low-confidence fields
        # fields with confidence < threshold or null cannot be approved without an individual check
    QuantityGate // quantity fields are locked without human input
        # if resource_quantities.status != confirmed, dispatch is disabled
    PaceGuard // approval-pace warning
        # if approval time is abnormally short relative to object complexity, warn and re-confirm
    OneClickOverride // override/abort in one click, approval needs multiple confirmations
        # the safe direction (abort) is easy, the dangerous direction (execute) carries friction
```

Design asymmetry principle: **safe actions (abort/reject) are easy, dangerous
actions (dispatch/assignment approval) carry friction.**

### 8.1 Approval policy

| Situation | AI automatic | Human approval | Authority approval |
|---|---|---|---|
| information transform / situation report | allowed | optional | not required |
| resource-request type draft | allowed (draft) | required | required |
| resource-request quantity confirmation | forbidden | required | required |
| actual dispatch order | forbidden | required | mandatory |
| evacuation/hospital assignment | forbidden | required | mandatory |
| robot safe-stop | allowed | after-the-fact report | policy-dependent |

---

## 9. Ontology governance

SGL's real adoption barrier is not technology but **the governance of a shared
semantic model across multiple agencies/nations.** A single global ontology is an
illusion. Even NIEM divides per-domain stewardship among agencies.

```text
Ontology_Governance // ontology governance (designing)
    ReuseFirst // reuse existing models first
        NIEM_EM // disaster-domain core
        OSI // vendor-neutral semantic definitions
        # define a new ontology only for concepts absent from existing models
    DomainProfiles // split into per-domain profiles
        # the core ontology is the minimal common set
        # domain extensions are isolated as plugin profiles (bloat prevention)
    StewardshipModel // name the managing authority
        # register the agency holding version/approval authority for each profile
        VersionRegistry // ontology version registry
        AuthorityRegistry // authority-agency registry
    DriftControl // drift control
        # enforce backward-compat/migration conventions on profile version changes
```

Phase 3 (general semantic layer) is not started before the governance model above
is defined.

---

## 10. Complexity analysis

The number of connection adapters in the hub approach is O(N). However, **the
maintenance cost of the common semantic model itself is not included in this
O(N).**

```text
Complexity_Honest // honest complexity (done)
    AdapterCount // adapter count
        DirectMapping: "O(N^2)"     # direct mapping between protocols
        HubMapping: "O(N)"          # via the common object
    HiddenCost // hidden cost — must be considered
        CanonicalModelMaintenance: "superlinear"
        # the common model must keep all protocol semantics consistent, and as
        # domains grow its maintenance cost can rise faster than the adapter count.
```

"Easy to add a new protocol" holds **only when the common object can express that
protocol's semantics without loss.** When it cannot, the lossy risk of §4.1
materializes, and domain-profile (§9) extension is needed.

---

## 11. Representative use cases

### 11.1 Disaster alert → resource-request draft

```text
UC1_AlertToResource // alert→resource-request (designing)
    CAP_Alert // receive alert + verify signature
    AISIL_Normalize // create common semantic object
    InferType // infer resource types (AI)
    EstimateQuantity // quantity: rule if data available, else human input
    EDXL_RM_Draft // generate EDXL-RM draft
    ApprovalUI // friction-by-design approval
    Dispatch_via_EDXL_DE // distribute on approval
```

### 11.2 Disaster alert → hospital status query (EDXL-HAVE call)

```text
UC2_HospitalStatus // hospital status query (designing)
    SemanticObject // infer potential for many injuries
    HAVE_Query // query bed/ER status via the EDXL-HAVE standard
        # not a new protocol definition — calls the existing HAVE standard
    AggregateCapacity // aggregate available beds/trauma capacity
    ReportToOperator // report the situation to the operator
```

### 11.3 Disaster alert → drone mapping request

```text
UC3_DroneMapping // drone mapping (designing)
    SemanticObject // extract flooded/collapsed areas
    InferType // infer aerial-mapping-needed type
    Drone_API_Draft // draft flight area/priority
    ApprovalUI // approval
    Dispatch // dispatch
```

---

## 12. MVP design — SGL-Emergency Bridge

```text
MVP_SGL_Emergency // MVP (designing)
    Scope // scope: CAP → EDXL-RM type draft + governance
    Input // CAP alert message
    Process // processing
        ParseCAP // parse + verify signature
        Normalize // common semantic object
        InferResourceTypes // AI-infer resource "type" only
        QuantityTrack // quantity: rule or human input (no standalone AI)
        Calibrate // calibrated confidence or null
        GovernanceGuard // authority/threshold/policy
        DraftEDXL_RM // generate draft
        ApprovalUI // friction-by-design approval
        Audit // immutable record
    Output // output
        SemanticObject
        EDXL_RM_Draft // type confirmed, quantity confirmed after approval
        ExplanationReport // inference rationale + counter-evidence
        AuditRecord
```

### 12.1 What the MVP deliberately excludes

- Standalone AI estimation of resource quantities (risky — separate validation track)
- Automatic execution of actual dispatch orders (human/authority approval required)
- General multi-domain bridge (Phase 3, requires governance first)

---

## 13. Evaluation metrics

| Metric | MVP target | Note |
|---|---|---|
| CAP parse success rate | >= 99% | |
| semantic-object creation success | >= 95% | |
| resource **type** inference adequacy | >= 90% | type only |
| standalone-AI resource **quantity** estimation | 0 cases | a safety defect if it occurs |
| confidence calibration ECE | < 0.05 | confidence=null if not met |
| raw traceability | 100% | raw retained |
| audit log creation rate | 100% | |
| approval-friction bypass rate | measure & reduce | rate of abnormally fast approvals |
| forged/ambiguous message block rate | >= 95% | |

Quantity-inference adequacy is **not included** in the MVP metrics, because
quantity is not an AI output. The accuracy of the rule/template is evaluated
independently on a separate validation track.

---

## 14. Risks and responses

| Risk | Response |
|---|---|
| semantic misinterpretation | always retain raw, human review, type/quantity separation |
| uncalibrated confidence | ECE threshold; if not met, confidence=null + forced approval |
| automation bias | friction-by-design approval UI, pace warning, quantity gate |
| canonical model lossy/bloat | raw retention, per-domain profile split |
| absent ontology governance | reuse existing models, stewardship/version registries |
| protocol reinvention | delegate transport to A2A/MCP; SGL is semantics + governance only |
| accountability | immutable audit, approval records, counter-evidence logging |
| latency increase | separate the critical path from the inference path, cache type inference |
| forgery/tampering | signature verification, source-authority check, anomaly detection |

---

## 15. Roadmap

```text
Roadmap // roadmap (designing)
    Phase1 // SGL-Emergency Bridge MVP
        # CAP → EDXL-RM type draft + governance
        # automation level: draft + friction-by-design approval
        # validation: type-inference adequacy, confidence calibration, audit completeness
    Phase2 // Multi-Protocol Emergency over A2A @dep:Phase1
        # connect CAP/EDXL-RM/HAVE/drone/robot over A2A
        # validation: cross-protocol relation-inference accuracy, governance consistency
    Phase3 // General Semantic & Governance Layer @dep:Phase2,Ontology_Governance
        # multi-domain expansion — started after the ontology governance model is established
        # operate domain-profile plugins, authority/version registries
```

---

## 16. Conclusion

SGL is neither a new internet nor a new transport protocol. It is **middleware
that fills the blank — semantic normalization, inference, governance — between the
already-hardening agent-communication ecosystem (A2A/MCP) and the already-mature
disaster standards (CAP/EDXL/NIEM).**

```text
SGL_Thesis // core thesis (done)
    ReuseTransport // delegate transport to A2A/MCP
    ReuseSemanticModel // reuse NIEM/OSI for the semantic model
    AddInference // add inference that did not exist (type only, quantity separated)
    AddCalibratedTrust // attach calibrated confidence
    AddGovernance // enforce provenance/approval/audit
    DesignAgainstBias // design friction against automation bias
```

The most powerful early application is the flow from a disaster alert to a
resource-request draft, but SGL **never commands on its own** at any point in that
flow. It infers, attaches rationale, and hands off to human judgment with
friction.
