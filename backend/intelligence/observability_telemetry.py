"""Prometheus metrics and OpenTelemetry tracing instrumentation for SEYONEX AI."""

from contextlib import contextmanager
from typing import Dict
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST


class _RingBufferSpanExporter(SpanExporter):
    """Lightweight in-memory span ring buffer for read-only inspection alongside OTel API."""

    def __init__(self, max_spans: int = 200) -> None:
        self.max_spans = max_spans
        self.spans = []

    def export(self, spans):
        for s in spans:
            self.spans.append({
                "name": s.name,
                "trace_id": format(s.context.trace_id, "032x"),
                "span_id": format(s.context.span_id, "016x"),
                "attributes": dict(s.attributes or {}),
                "duration_ms": round(((s.end_time or s.start_time) - s.start_time) / 1e6, 3),
            })
        if len(self.spans) > self.max_spans:
            self.spans = self.spans[-self.max_spans:]
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        return None


_span_buffer = _RingBufferSpanExporter()
_provider = TracerProvider(resource=Resource.create({"service.name": "seyonex-ai-backend"}))
_provider.add_span_processor(SimpleSpanProcessor(_span_buffer))
trace.set_tracer_provider(_provider)
_tracer = trace.get_tracer("seyonex.orchestrator")

# Prometheus Metrics
INVESTIGATIONS_TOTAL = Counter(
    "seyonex_investigations_total",
    "Total autonomous investigations executed",
    ["level", "failure_domain", "diagnosis_status"],
)
INVESTIGATION_DURATION_SECONDS = Histogram(
    "seyonex_investigation_duration_seconds",
    "End-to-end investigation duration in seconds",
    ["level"],
)
AGENT_RUNS_TOTAL = Counter(
    "seyonex_agent_runs_total",
    "Total individual agent step executions",
    ["agent_name", "status"],
)
TOOL_CALLS_TOTAL = Counter(
    "seyonex_read_only_tool_calls_total",
    "Total allowlisted read-only tool calls",
    ["tool_name", "status"],
)
SECURITY_BLOCKS_TOTAL = Counter(
    "seyonex_security_policy_blocks_total",
    "Total blocked non-read-only or unauthorized operations",
    ["policy_type"],
)
APPROVAL_DECISIONS_TOTAL = Counter(
    "seyonex_human_approval_decisions_total",
    "Total human engineer approval decisions recorded (zero auto-execution)",
    ["decision"],
)
READ_ONLY_MODE_GAUGE = Gauge(
    "seyonex_read_only_mode_enforced",
    "Always 1 when strict read-only advisory mode is enforced",
)
READ_ONLY_MODE_GAUGE.set(1)


@contextmanager
def trace_span(name: str, attributes: Dict[str, str] | None = None):
    with _tracer.start_as_current_span(name) as span:
        if attributes:
            for k, v in attributes.items():
                span.set_attribute(k, str(v))
        yield span


def get_recent_otel_spans(limit: int = 30):
    return list(reversed(_span_buffer.spans[-limit:]))


def render_prometheus_metrics():
    return generate_latest(), CONTENT_TYPE_LATEST
