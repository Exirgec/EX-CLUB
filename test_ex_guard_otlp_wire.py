import unittest
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2 import ExportMetricsServiceRequest
from ex_guard_otel import GuardTelemetry, loopback_providers, ALLOW

class WireTest(unittest.TestCase):
    def test_otlp_http_protobuf(self):
        received = {}
        class Receiver(BaseHTTPRequestHandler):
            def do_POST(self):
                body=self.rfile.read(int(self.headers["Content-Length"]))
                received[self.path]=body
                self.send_response(200)
                self.send_header("Content-Type","application/x-protobuf")
                self.send_header("Content-Length","0")
                self.end_headers()
            def log_message(self,*_): pass
        server=HTTPServer(("127.0.0.1",0),Receiver)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            tp,mp=loopback_providers(server.server_port)
            try:
                telemetry=GuardTelemetry(tp,mp)
                telemetry.wrap(lambda _: True,lambda _: ALLOW)({"mode":"SYNTHETIC_ONLY","secret":"DO_NOT_SEND"})
                self.assertTrue(tp.force_flush())
                self.assertTrue(mp.force_flush())
                traces=ExportTraceServiceRequest.FromString(received["/v1/traces"])
                span=traces.resource_spans[0].scope_spans[0].spans[0]
                self.assertEqual(span.name,"ex.guard.check")
                self.assertEqual(len(span.trace_id),16)
                metrics=ExportMetricsServiceRequest.FromString(received["/v1/metrics"])
                names={m.name for r in metrics.resource_metrics for s in r.scope_metrics for m in s.metrics}
                self.assertEqual(names,{"ex.guard.decisions","ex.guard.duration"})
                self.assertFalse(any(b"DO_NOT_SEND" in v for v in received.values()))
            finally:
                mp.shutdown();tp.shutdown()
        finally:
            server.shutdown();server.server_close();thread.join()
