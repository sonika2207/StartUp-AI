import re
from logging_config import logger


def compute_retry_wait(exc: Exception, default_wait: float = 1.0) -> float:
    """Return seconds to wait before retrying, honoring provider rate-limit hints."""
    err_str = str(exc)
    err_lower = err_str.lower()
    if "rate limit" not in err_lower and "429" not in err_lower and "rate_limit_exceeded" not in err_lower:
        return default_wait

    min_sec_match = re.search(r"try again in (\d+)m([\d\.]+)s", err_str, re.IGNORECASE)
    ms_match = re.search(r"try again in ([\d\.]+)ms", err_str, re.IGNORECASE)
    sec_match = re.search(r"try again in ([\d\.]+)s", err_str, re.IGNORECASE)

    if min_sec_match:
        wait_time = int(min_sec_match.group(1)) * 60 + float(min_sec_match.group(2)) + 1.5
    elif ms_match:
        wait_time = max(float(ms_match.group(1)) / 1000.0 + 1.5, 2.0)
    elif sec_match:
        wait_time = float(sec_match.group(1)) + 1.5
    else:
        wait_time = 15.0

    logger.info(f"Rate limit detected. Waiting {wait_time:.1f}s before retry...")
    return wait_time
