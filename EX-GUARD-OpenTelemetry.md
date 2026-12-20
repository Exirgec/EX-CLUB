# EX GUARD — OpenTelemetry v0.1 (synthetic candidate)
Mission: EXIR-EX69-AI-OBSERVABILITY-001. No paid service or production authorization.
The EX CLUB Conductor is unchanged. Register local synthetic handlers via `register_guarded` from `ex_guard_otel.py`, supplying an operator-owned decision callback and a configured `GuardTelemetry`. The implementation uses OpenTelemetry API/SDK to record trace spans, counters and latency histograms; optional explicit loopback OTLP/HTTP providers send protobuf to a local Collector. Example Collector config: ex-guard-collector.yaml.
Install: `python -m pip install -r requirements-ex-guard.txt`
Test: `python -m unittest -v test_ex_guard_otel test_ex_guard_otlp_wire`
10 tests passed with SDK 1.46.2 against the existing main Conductor (blob ce4677824c7207f5fb5653e1e538f01b72f1b95b), including serialized OTLP traces and metrics at a temporary loopback receiver.
Only enumerated decisions, handler status, counts and duration are exported, never prompt text, payload or exception messages. The sampling policy is always-on for this synthetic candidate.
Important: OpenTelemetry provides observability, not authorization. The decision callback is not an authenticated registry connector; READY does not establish atomic ownership or commit. Direct Conductor paths can bypass the wrapper. No real Collector run, external provider, production deployment or independent audit. Keep real data and credentials out of this test; before production, require a mandatory gateway, scoped permissions, atomic deduplication, authenticated registry, audit and verified deployment authority.
Source: https://opentelemetry.io/docs/languages/python/instrumentation/ ; https://opentelemetry.io/docs/specs/otlp/
