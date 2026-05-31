# WORKPLAN — SGL-Emergency Bridge MVP

POLICY:
  max_verify_cycles: 2
  test_runner: "python -m pytest -q"
  language: python>=3.14
  no_external_deps: true   # standard library only (xml, hashlib, dataclasses)

## Execution order (topological sort)

1. `sgl/models.py`          — dataclasses (SemanticObject etc.)             @dep:-
2. `sgl/adapters/cap.py`    — CapParser (parse + signature verification)   @dep:models
3. `sgl/normalizer.py`      — NormalizeCap                                  @dep:models,cap
4. `sgl/inference.py`       — InferResourceTypes + CausalRelation          @dep:models,normalizer
5. `sgl/quantity.py`        — QuantityTrack (no standalone AI)             @dep:models,inference
6. `sgl/calibration.py`     — CalibrateConfidence (ECE)                    @dep:models
7. `sgl/governance.py`      — GovernanceGuard (§8.1 policy table)          @dep:models,calibration
8. `sgl/drafter.py`         — DraftEdxlRm (quantity locked)                @dep:models,quantity
9. `sgl/approval.py`        — ApprovalView + EvaluateApproval (anti-bias)  @dep:models,governance
10. `sgl/sicp.py`           — BuildSicp (A2A payload block)                @dep:models
11. `sgl/audit.py`          — AuditStore (append-only hash chain)          @dep:models
12. `sgl/pipeline.py`       — RunBridge orchestration                      @dep:all
13. `sgl/__init__.py`       — package exports                              @dep:all
14. `tests/*`              — 8 test modules                                @dep:pipeline
15. verify                 — run pytest + check evaluation metrics

## status
See status-SglEmergencyBridge.json
