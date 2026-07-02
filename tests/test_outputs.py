import json
from pathlib import Path

REPORT_PATH = Path("/app/report.json")
LOG_PATH = Path("/app/access.log")


def _ground_truth():
    """Compute the correct total_requests, unique_ips, and top_path directly
    from access.log, independent of any agent code."""
    import re
    from collections import Counter

    paths, ips, total = Counter(), set(), 0
    with open(LOG_PATH) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total += 1
            ips.add(line.split()[0])
            m = re.search(r'"(?:GET|POST|PUT|DELETE|HEAD|PATCH) (\S+) ', line)
            if m:
                paths[m.group(1)] += 1
    return total, len(ips), paths.most_common(1)[0][0]


def _load_report():
    assert REPORT_PATH.exists(), "no report.json found at /app/report.json"
    with open(REPORT_PATH) as f:
        return json.load(f)


def test_report_is_valid_json_object_with_required_keys():
    """Criterion 1 (instruction.md): 'Save your findings' as a single JSON
    object at /app/report.json, containing exactly the keys
    total_requests, unique_ips, top_path."""
    report = _load_report()
    assert isinstance(report, dict), "report.json must contain a JSON object"
    required_keys = {"total_requests", "unique_ips", "top_path"}
    assert set(report.keys()) == required_keys, (
        f"expected exactly keys {required_keys}, got {set(report.keys())}"
    )


def test_total_requests_matches_log():
    """Criterion 2 (instruction.md): 'how many requests there were' ->
    total_requests must equal the total number of non-blank lines in
    access.log."""
    report = _load_report()
    total, _, _ = _ground_truth()
    assert report["total_requests"] == total, (
        f"expected total_requests={total}, got {report['total_requests']}"
    )


def test_unique_ips_matches_log():
    """Criterion 3 (instruction.md): 'the clients involved' ->
    unique_ips must equal the count of distinct client IP addresses
    (first whitespace-delimited field of each log line)."""
    report = _load_report()
    _, unique_ips, _ = _ground_truth()
    assert report["unique_ips"] == unique_ips, (
        f"expected unique_ips={unique_ips}, got {report['unique_ips']}"
    )


def test_top_path_matches_log():
    """Criterion 4 (instruction.md): 'which pages were popular' ->
    top_path must equal the request path with the highest number of
    requests (ties broken by first occurrence in the log)."""
    report = _load_report()
    _, _, top_path = _ground_truth()
    assert report["top_path"] == top_path, (
        f"expected top_path={top_path!r}, got {report['top_path']!r}"
    )
