from urllib.parse import urlsplit


def normalize_origin(origin: str) -> str | None:
    try:
        parsed = urlsplit(origin)

        if parsed.scheme not in {"http", "https"}:
            return None

        if not parsed.hostname:
            return None

        if parsed.username or parsed.password:
            return None

        if parsed.path or parsed.query or parsed.fragment:
            return None

        hostname = parsed.hostname.lower()

        if ":" in hostname:
            hostname = f"[{hostname}]"

        port = parsed.port

        if port is not None:
            default_port = (
                parsed.scheme == "http" and port == 80
            ) or (
                parsed.scheme == "https" and port == 443
            )

            if not default_port:
                hostname = f"{hostname}:{port}"

        return f"{parsed.scheme}://{hostname}"

    except ValueError:
        return None


def is_trusted_origin(
    origin: str | None,
    trusted_origins: str,
) -> bool:
    if not origin:
        return False

    normalized_origin = normalize_origin(origin)

    if normalized_origin is None:
        return False

    allowed_origins = {
        normalized
        for item in trusted_origins.split(",")
        if (normalized := normalize_origin(item.strip()))
    }

    return normalized_origin in allowed_origins