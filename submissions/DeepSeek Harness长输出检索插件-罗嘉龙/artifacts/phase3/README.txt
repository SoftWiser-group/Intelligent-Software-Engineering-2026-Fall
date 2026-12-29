Sanitized experiment bundle. Credentials and local DSH home are excluded.
Output paths and usernames are redacted; raw private logs remain on the originating machine.
Request-message hashes were recalculated after redaction. Exact source snapshots retain original hashes.
The source tree also includes dependency locks, loader support and tests for reproduction; EXPORT-SHA256.json covers all members.
Decompress *.ndjson.gz before inspecting complete model/tool trajectories.
To rescore: decompress the logs in place, then run python documentation/phase3/analyze.py .
That analysis file includes the documented issued-URI ownership fix; sources/ preserves the original frozen analyzer.
summary.json is descriptive for this synthetic matrix, not a code-repair benchmark.
Read phase3/README.md in the project for protocol and limitations.
