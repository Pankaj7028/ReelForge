"""ReelForge - automated, review-gated explainer Reels / Shorts factory."""

__version__ = "1.0.0"

try:  # Use the Windows certificate store (works behind TLS-inspecting proxies / custom root CAs).
    import truststore

    truststore.inject_into_ssl()
except Exception:  # pragma: no cover
    pass
