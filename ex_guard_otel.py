"""EX GUARD candidate: OpenTelemetry instrumentation of a trusted local gate.
MIT. Synthetic-only; does not establish identity, permissions or a security boundary.
"""
from opentelemetry.trace import Status, StatusCode
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from requests import Session
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from time import monotonic

ALLOW = "READY_FOR_ATOMIC_COMMIT"
HOLD = frozenset({"HOLD_REGISTRY", "HOLD_SOURCE", "HOLD_READ",
    "HOLD_EVIDENCE", "HOLD_INPUTS", "HOLD_APPROVAL", "HOLD_OWNER",
    "HOLD_DUPLICATE", "HOLD_INVALID", "HOLD_GATE_ERROR", "HOLD_MODE"})

class GuardBlocked(Exception):
    pass

class GuardTelemetry:
    def __init__(self, tracer_provider, meter_provider):
        self.tracer = tracer_provider.get_tracer("ex.guard")
        meter = meter_provider.get_meter("ex.guard")
        self.decisions = meter.create_counter("ex.guard.decisions", unit="1")
        self.duration = meter.create_histogram("ex.guard.duration", unit="s")

    def wrap(self, handler, trusted_gate):
        """trusted_gate is an operator-controlled callback, not task data.
        This wrapper deliberately accepts synthetic-only tasks.
        """
        def run(task):
            start = monotonic()
            decision = "HOLD_INVALID"
            # Never record task content, exception detail, model output or secrets.
            with self.tracer.start_as_current_span(
                    "ex.guard.check", record_exception=False,
                    set_status_on_exception=False) as span:
                try:
                    if not isinstance(task, dict) or task.get("mode") != "SYNTHETIC_ONLY":
                        decision = "HOLD_MODE"
                    else:
                        try:
                            result = trusted_gate(task)
                            if isinstance(result, str) and (result == ALLOW or result in HOLD):
                                decision = result
                        except Exception:
                            decision = "HOLD_GATE_ERROR"
                    span.set_attribute("ex.guard.decision", decision)
                    self.decisions.add(1, {"decision": decision})
                    if decision != ALLOW:
                        span.set_status(Status(StatusCode.ERROR))
                        raise GuardBlocked(decision)
                    # READY is not an atomic receipt. Handler must be a local synthetic fixture.
                    try:
                        result = handler(task)
                    except Exception:
                        span.set_attribute("ex.guard.handler", "failed")
                        span.set_status(Status(StatusCode.ERROR))
                        raise
                    span.set_attribute("ex.guard.handler", "completed")
                    span.set_status(Status(StatusCode.OK))
                    return result
                finally:
                    self.duration.record(monotonic() - start, {"decision": decision})
        return run

def register_guarded(conductor, skill_name, handler, trusted_gate, telemetry):
    conductor.register(skill_name, telemetry.wrap(handler, trusted_gate))

def loopback_providers(port=4318):
    """Explicit opt-in; no auto-instrumentation or remote endpoint configuration."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Invalid loopback port")
    resource = Resource({"service.name": "ex-guard-synthetic"})
    traces = TracerProvider(resource=resource, sampler=ALWAYS_ON)
    session = Session()
    session.trust_env = False
    traces.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(
        endpoint=f"http://127.0.0.1:{port}/v1/traces", headers={"x-exir-mode": "synthetic"}, timeout=2, session=session)))
    metrics = MeterProvider(resource=resource, metric_readers=[
        PeriodicExportingMetricReader(OTLPMetricExporter(
            endpoint=f"http://127.0.0.1:{port}/v1/metrics", headers={"x-exir-mode": "synthetic"}, timeout=2, session=session))])
    return traces, metrics
