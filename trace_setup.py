from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter

_tracer = None

def init_tracing(service_name: str = "drug_design_app"):
    """Initialize a simple OpenTelemetry tracer with console exporter."""
    global _tracer
    try:
        resource = Resource.create({"service.name": service_name})
        provider = TracerProvider(resource=resource)
        processor = SimpleSpanProcessor(ConsoleSpanExporter())
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer(service_name)
    except Exception:
        # If tracing libs are not available, silently disable tracing
        _tracer = None
    return _tracer

def trace_function(name: str = None):
    """Decorator to trace function execution with a span."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if _tracer:
                span_name = name or func.__name__
                with _tracer.start_as_current_span(span_name):
                    return func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        return wrapper
    return decorator
