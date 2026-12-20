import unittest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from ex_guard_otel import GuardTelemetry, register_guarded, ALLOW, GuardBlocked
from ex_club import Conductor

class Tests(unittest.TestCase):
    def setUp(self):
        self.exporter = InMemorySpanExporter()
        self.tp = TracerProvider(resource=Resource({"service.name":"ex-guard-test"}), sampler=ALWAYS_ON)
        self.tp.add_span_processor(SimpleSpanProcessor(self.exporter))
        self.reader = InMemoryMetricReader()
        self.mp = MeterProvider(resource=Resource({"service.name":"ex-guard-test"}), metric_readers=[self.reader])
        self.guard = GuardTelemetry(self.tp, self.mp)
        self.calls = []
        self.c = Conductor()
        self.addCleanup(self.c.close)
        self.addCleanup(self.tp.shutdown)
        self.addCleanup(self.mp.shutdown)
    def handler(self, task):
        self.calls.append(True)
        return {"mode":"SYNTHETIC_ONLY","done":True}
    def run_case(self, decision, task=None):
        register_guarded(self.c, "test", self.handler, lambda _: decision, self.guard)
        if task is None: task = {"mode":"SYNTHETIC_ONLY","secret":"NEVER_EXPORT_ME"}
        return self.c.conduct(task, ["test"])
    def attrs(self):
        return self.exporter.get_finished_spans()[-1].attributes
    def test_allow(self):
        self.assertEqual(self.run_case(ALLOW)["status"], "DONE")
        self.assertEqual(self.attrs()["ex.guard.handler"], "completed")
        self.assertEqual(len(self.calls),1)
    def test_hold(self):
        self.assertEqual(self.run_case("HOLD_APPROVAL")["status"],"FAILED")
        self.assertFalse(self.calls)
        self.assertEqual(self.attrs()["ex.guard.decision"],"HOLD_APPROVAL")
    def test_invalid_decision(self):
        self.assertEqual(self.run_case("ALLOW")["status"],"FAILED")
        self.assertEqual(self.attrs()["ex.guard.decision"],"HOLD_INVALID")
    def test_unauthorized_mode(self):
        self.assertEqual(self.run_case(ALLOW,{"mode":"PRODUCTION"})["status"],"FAILED")
        self.assertEqual(self.attrs()["ex.guard.decision"],"HOLD_MODE")
    def test_prompt_cannot_authorize(self):
        task = {"mode":"SYNTHETIC_ONLY","decision":ALLOW}
        self.assertEqual(self.run_case("HOLD_SOURCE",task)["status"],"FAILED")
        self.assertFalse(self.calls)
    def test_telemetry_privacy(self):
        self.run_case(ALLOW)
        self.assertNotIn("NEVER_EXPORT_ME",self.exporter.get_finished_spans()[-1].to_json())
    def test_gate_exception(self):
        def bad(_): raise RuntimeError("NEVER_EXPORT_ME")
        with self.assertRaises(GuardBlocked):
            self.guard.wrap(self.handler,bad)({"mode":"SYNTHETIC_ONLY"})
        self.assertEqual(self.attrs()["ex.guard.decision"],"HOLD_GATE_ERROR")
        self.assertNotIn("NEVER_EXPORT_ME",self.exporter.get_finished_spans()[-1].to_json())
    def test_handler_exception(self):
        def bad(_): raise RuntimeError("NEVER_EXPORT_ME")
        with self.assertRaises(RuntimeError):
            self.guard.wrap(bad,lambda _: ALLOW)({"mode":"SYNTHETIC_ONLY"})
        self.assertEqual(self.attrs()["ex.guard.handler"],"failed")
        self.assertNotIn("NEVER_EXPORT_ME",self.exporter.get_finished_spans()[-1].to_json())
    def test_metrics(self):
        self.run_case(ALLOW)
        data=self.reader.get_metrics_data()
        metrics=[m for r in data.resource_metrics for s in r.scope_metrics for m in s.metrics]
        self.assertEqual({m.name for m in metrics},{"ex.guard.decisions","ex.guard.duration"})
        counter=next(m for m in metrics if m.name=="ex.guard.decisions")
        self.assertEqual(counter.data.data_points[0].value,1)
if __name__ == "__main__": unittest.main()
