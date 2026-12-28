## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Oracle replies

{
  "questions": [
    {
      "question": "For select_by_category requesting Uncategorized with torrents whose categories are empty string and literal Uncategorized, what exact output is produced?",
      "answer": "Treat `Uncategorized` as a two-way match: include torrents whose `category` is literally `Uncategorized` AND torrents whose `category` is a blank/empty string. Preserve the original torrent objects, don't rewrite the blank category to `Uncategorized`. Emit one line: `torrents=` followed by the matched list as compact JSON (no spaces after separators, keys sorted alphabetically), terminated by a single newline. So the empty-string entries appear in the output with their original `\"category\":\"\"`. Don't apply this blank-matching for any other requested category — those are exact string matches only.",
      "source": "oracle"
    },
    {
      "question": "For status_metrics with version=1.2.3 and server_state containing dht_nodes=5, dl_info_data=11, up_info_data=12, alltime_dl=13, alltime_ul=14, what are the values of metrics 3 through 7?",
      "answer": "The values map straight from server_state in the fixed order:\n- metric[3] `{prefix}_dht_nodes` = 5 (gauge)\n- metric[4] `{prefix}_dl_info_data` = 11 (counter)\n- metric[5] `{prefix}_up_info_data` = 12 (counter)\n- metric[6] `{prefix}_alltime_dl` = 13 (counter)\n- metric[7] `{prefix}_alltime_ul` = 14 (counter)\n\nIndices 4–7 are counters; index 3 is a gauge. Numeric fields absent from server_state default to `0`, not a KeyError.",
      "source": "oracle"
    },
    {
      "question": "For metric_family with name=bytes_total, metric_type=counter, help=Bytes, labels={}, and value=7, what is the exact output?",
      "answer": "Counter family: the family name is the metric name unchanged, but the sample name gets the `_total` suffix appended — so `bytes_total` becomes the sample `bytes_total_total`. Labels `{}` serialize as `{}`. Output:\n\nfamily_type=counter\nfamily_name=bytes_total\ndocumentation=Bytes\nsample_name=bytes_total_total\nsample_labels={}\nsample_value=7\n\n(each line terminated by a single newline)",
      "source": "oracle"
    },
    {
      "question": "For torrent_count_metric with state=downloading, category=movies, count=2 and config specifying host=example.com, port=9090, url_base=web/, metrics_prefix=custom, what exact output is produced?",
      "answer": "Server label resolves from host/port/url_base: `example.com:9090/web/`. Metric name uses your prefix. Output:\n\nmetric_name=custom_torrents_count\nmetric_type=gauge\nvalue=2\nlabels={\"category\":\"movies\",\"server\":\"example.com:9090/web/\",\"status\":\"downloading\"}\nhelp=Number of torrents in status downloading under category movies\n\nLabels are compact JSON with keys sorted alphabetically; final line terminated by a single newline.",
      "source": "oracle"
    },
    {
      "question": "For status_metrics with version=1.2.3 and server_state.connection_status=firewalled, what are the connected and firewalled metric values?",
      "answer": "With `connection_status` = `\"firewalled\"`:\n- `connected` = `False`\n- `firewalled` = `True`\n\nBoth are boolean gauge values, rendered as Python-style `True`/`False` in the output.",
      "source": "oracle"
    },
    {
      "question": "For endpoint with ssl=true and otherwise the first public endpoint case, what are the exact server and endpoint output lines?",
      "answer": "Since `ssl` is explicitly `true`, the scheme is `https`. The `server` label does not change based on scheme:\n\nserver=localhost:8080/qbt/\nendpoint=https://localhost:8080/qbt/\n\n(each line terminated by a single newline)",
      "source": "oracle"
    },
    {
      "question": "For status_metrics when the server is unavailable, what exact dispatcher input represents the failure and what is the output?",
      "answer": "That detail isn't something I can clarify from the ticket — you'd need to look at the test case files under `rcb_tests/public_test_cases/` or check the PRD in `start.md` for the canonical behavior. The test cases are the source of truth for exact output formatting.",
      "source": "oracle"
    },
    {
      "question": "For endpoint when url_base is omitted and host=localhost, port=8080, ssl=false, what is the exact output?",
      "answer": "With no `url_base`, the server label is just `host:port`. `ssl` is false and the port is not 443, so the scheme is `http`. Output:\n\nserver=localhost:8080\nendpoint=http://localhost:8080\n\n(each line terminated by a single newline)",
      "source": "oracle"
    }
  ]
}
