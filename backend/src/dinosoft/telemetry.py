"""Mise en place d'OpenTelemetry (traces) pour tout le serveur."""

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from dinosoft import __version__

_configured = False


def setup_telemetry(service_name: str, otlp_endpoint: str | None) -> None:
    """Installe le fournisseur de traces global.

    Sans point d'export OTLP, les traces restent en mémoire (aucun envoi réseau) :
    l'atelier fonctionne sans collecteur.
    """
    global _configured
    if _configured:
        return
    resource = Resource.create({SERVICE_NAME: service_name, "service.version": __version__})
    provider = TracerProvider(resource=resource)
    if otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=f"{otlp_endpoint.rstrip('/')}/v1/traces")
        provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    _configured = True


def get_tracer(name: str) -> trace.Tracer:
    """Retourne un traceur pour un module de Dinosoft."""
    return trace.get_tracer(name, __version__)
