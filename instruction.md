There is an Apache-style access log at /app/access.log. Analyze it and write a
JSON summary report to /app/report.json.

The report must be a single JSON object with exactly these three keys:

1. "total_requests" (integer) — the total number of log entries (non-blank
   lines) in access.log.
2. "unique_ips" (integer) — the number of distinct client IP addresses that
   appear in the log (the first field of each line).
3. "top_path" (string) — the request path that was requested most often
   (the path portion of the request line, e.g. "/index.html"). If multiple
   paths are tied for the most requests, use whichever of them appears
   first in the log.

Do not include any other keys. Write the result to /app/report.json as valid
JSON.
