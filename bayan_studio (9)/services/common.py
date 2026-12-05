"""Shared error type and HTTP behaviour (timeouts, retries) for the AI services."""
import logging
import time

import requests

log = logging.getLogger("services")


class ServiceError(Exception):
    """A failure with a short code that the interface can explain. Never carries keys or content."""

    def __init__(self, service, code, detail=""):
        super().__init__(f"{service}: {code} {detail}".strip())
        self.service, self.code = service, code


def post_json(service, url, key, body, timeout=120, attempts=3, retry_429=True, key_header=None):
    headers = {key_header: key} if key_header else {"Authorization": f"Bearer {key}"} if key else {}
    for attempt in range(attempts):
        last = attempt == attempts - 1
        try:
            reply = requests.post(url, json=body, headers=headers, timeout=timeout)
        except requests.Timeout:
            code = "timeout"
        except requests.ConnectionError:
            code = "unreachable"
        except requests.RequestException:
            raise ServiceError(service, "bad_config")
        else:
            status = reply.status_code
            if status < 300:
                try:
                    return reply.json()
                except ValueError:
                    raise ServiceError(service, "bad_response")
            known = {401: "bad_key", 402: "quota", 403: "not_allowed"}
            if status == 400 and "API_KEY_INVALID" in reply.text:
                raise ServiceError(service, "bad_key")
            if status in known:
                raise ServiceError(service, known[status])
            if status == 429 and "insufficient_quota" in reply.text:
                raise ServiceError(service, "quota")
            if status == 429 and not retry_429:
                raise ServiceError(service, "rate_limited")
            if status != 429 and status < 500:
                raise ServiceError(service, "rejected", str(status))
            code = "rate_limited" if status == 429 else "server_error"
        log.warning("%s attempt %s failed: %s", service, attempt + 1, code)
        if last:
            raise ServiceError(service, code)
        time.sleep(2 ** attempt * 2)
