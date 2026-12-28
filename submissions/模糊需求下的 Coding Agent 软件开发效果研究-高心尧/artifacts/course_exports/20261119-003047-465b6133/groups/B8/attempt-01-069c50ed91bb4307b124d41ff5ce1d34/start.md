## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Oracle replies

{
  "questions": [
    {
      "question": "For the endpoint operation, how are server and endpoint constructed from host, port, ssl, and url_base, including the defaults and normalization of a missing or slash-prefixed base path? Give the exact two-line output format.",
      "answer": "That detail isn't something I can clarify from the ticket — you'd need to look at the test case files under `rcb_tests/public_test_cases/` or check the PRD in `start.md` for the canonical behavior. The test cases are the source of truth for exact output formatting.",
      "source": "oracle"
    },
    {
      "question": "For status_metrics, what is the ordered set of metric names, types, values and help strings when version is 1.2.3 and server_state contains only connection_status=connected?",
      "answer": "Here are the public test cases for feature9_server_status_metrics:\n{\n  \"description\": \"Produce service health and transfer metrics from synchronized server state, including connectivity booleans, DHT node count, transfer counters, version, and server labels.\",\n  \"cases\": [\n    {\n      \"input\": {\n        \"operation\": \"status_metrics\",\n        \"version\": \"1.2.3\",\n        \"server_state\": {\n          \"connection_status\": \"connected\"\n        }\n      },\n      \"expected_output\": \"metric_count=8\\nmetric[0].name=qbittorrent_up\\nmetric[0].type=gauge\\nmetric[0].value=True\\nmetric[0].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\",\\\"version\\\":\\\"1.2.3\\\"}\\nmetric[0].help=Whether the qBittorrent server is answering requests from this exporter. A `version` label with the server version is added.\\nmetric[1].name=qbittorrent_connected\\nmetric[1].type=gauge\\nmetric[1].value=True\\nmetric[1].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[1].help=Whether the qBittorrent server is connected to the Bittorrent network.\\nmetric[2].name=qbittorrent_firewalled\\nmetric[2].type=gauge\\nmetric[2].value=False\\nmetric[2].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[2].help=Whether the qBittorrent server is connected to the Bittorrent network but is behind a firewall.\\nmetric[3].name=qbittorrent_dht_nodes\\nmetric[3].type=gauge\\nmetric[3].value=0\\nmetric[3].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[3].help=Number of DHT nodes connected to.\\nmetric[4].name=qbittorrent_dl_info_data\\nmetric[4].type=counter\\nmetric[4].value=0\\nmetric[4].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[4].help=Data downloaded since the server started, in bytes.\\nmetric[5].name=qbittorrent_up_info_data\\nmetric[5].type=counter\\nmetric[5].value=0\\nmetric[5].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[5].help=Data uploaded since the server started, in bytes.\\nmetric[6].name=qbittorrent_alltime_dl\\nmetric[6].type=counter\\nmetric[6].value=0\\nmetric[6].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[6].help=Total historical data downloaded, in bytes.\\nmetric[7].name=qbittorrent_alltime_ul\\nmetric[7].type=counter\\nmetric[7].value=0\\nmetric[7].labels={\\\"server\\\":\\\"localhost:8080/qbt/\\\"}\\nmetric[7].help=Total historical data uploaded, in bytes.\\n\"\n    }\n  ]\n}",
      "source": "oracle"
    },
    {
      "question": "For select_by_category with requested category Uncategorized, which torrent category values match: missing, null, empty string, whitespace-only string, or literal Uncategorized? Does the returned torrent keep its original category value or get rewritten?",
      "answer": "That detail isn't something I can clarify from the ticket — you'd need to look at the test case files under `rcb_tests/public_test_cases/` or check the PRD in `start.md` for the canonical behavior. The test cases are the source of truth for exact output formatting.",
      "source": "oracle"
    },
    {
      "question": "For metric_family when metric_type is counter, what are the family_type, family_name, and sample_name output fields, particularly whether a _total suffix is added?",
      "answer": "That detail isn't something I can clarify from the ticket — you'd need to look at the test case files under `rcb_tests/public_test_cases/` or check the PRD in `start.md` for the canonical behavior. The test cases are the source of truth for exact output formatting.",
      "source": "oracle"
    },
    {
      "question": "For category_catalog when the remote category source cannot be read, what is the exact dispatcher output line, including JSON formatting and trailing newline?",
      "answer": "No exception, no error propagation. The dispatcher emits a single line `categories={}` followed by a newline — i.e. exactly `categories={}\\n`.",
      "source": "oracle"
    },
    {
      "question": "For torrent_list when the remote torrent source cannot be read, what is the exact dispatcher output line, including JSON formatting and trailing newline?",
      "answer": "No exception. The dispatcher emits a single line `torrents=[]` followed by a newline — i.e. exactly `torrents=[]\\n`.",
      "source": "oracle"
    },
    {
      "question": "For status_metrics, how do connection_status values connected, firewalled, and disconnected determine the qbittorrent_connected and qbittorrent_firewalled metric values?",
      "answer": "`connected` is True only when `connection_status` equals `\"connected\"`. `firewalled` is True only when `connection_status` equals `\"firewalled\"`. For any other value — including `\"disconnected\"` — both are False. They are boolean gauges rendered as Python-style `True`/`False`.",
      "source": "oracle"
    },
    {
      "question": "For torrent_count_metric, how is the server label derived when config supplies host, port, ssl, and url_base? Is the metrics_prefix applied to the metric name, and what are the exact label keys?",
      "answer": "Server label is `host:port` when `url_base` is absent, and `host:port/url_base` when `url_base` is present and non-empty. That exact string is reused verbatim as the `server` label value. Yes — the metric name is `{metrics_prefix}_torrents_count` as a `gauge`. Its label keys are exactly `status`, `category`, and `server`.",
      "source": "oracle"
    }
  ]
}
