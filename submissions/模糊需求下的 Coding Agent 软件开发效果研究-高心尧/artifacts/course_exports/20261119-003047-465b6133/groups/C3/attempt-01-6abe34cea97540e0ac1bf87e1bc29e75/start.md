## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Oracle replies

{
  "questions": [
    {
      "question": "For status_metrics with version 1.2.3 and server_state {\"connection_status\":\"firewalled\",\"dht_nodes\":7,\"dl_info_data\":11,\"up_info_data\":13,\"alltime_dl\":17,\"alltime_ul\":19}, what are the ordered eight metric names, types, values, and labels?",
      "answer": "Ordered status_metrics output for the given state:\n0. qbittorrent_up — gauge — True — labels={\"server\":\"localhost:8080/qbt/\",\"version\":\"1.2.3\"}\n1. qbittorrent_connected — gauge — False — labels={\"server\":\"localhost:8080/qbt/\"}\n2. qbittorrent_firewalled — gauge — True — labels={\"server\":\"localhost:8080/qbt/\"}\n3. qbittorrent_dht_nodes — gauge — 7 — labels={\"server\":\"localhost:8080/qbt/\"}\n4. qbittorrent_dl_info_data — counter — 11 — labels={\"server\":\"localhost:8080/qbt/\"}\n5. qbittorrent_up_info_data — counter — 13 — labels={\"server\":\"localhost:8080/qbt/\"}\n6. qbittorrent_alltime_dl — counter — 17 — labels={\"server\":\"localhost:8080/qbt/\"}\n7. qbittorrent_alltime_ul — counter — 19 — labels={\"server\":\"localhost:8080/qbt/\"}",
      "source": "oracle"
    },
    {
      "question": "For select_by_category requesting Uncategorized with torrents [{\"name\":\"Blank\",\"category\":\"\"},{\"name\":\"Explicit\",\"category\":\"Uncategorized\"},{\"name\":\"Other\",\"category\":\"Movies\"}], what exact torrents output is emitted?",
      "answer": "torrents=[{\"category\":\"\",\"name\":\"Blank\"},{\"category\":\"Uncategorized\",\"name\":\"Explicit\"}]\n",
      "source": "oracle"
    },
    {
      "question": "For metric_family with metric {\"name\":\"bytes_sent\",\"metric_type\":\"counter\",\"help\":\"Bytes sent\",\"labels\":{\"server\":\"host:8080\"},\"value\":12}, what exact output lines are emitted?",
      "answer": "family_type=counter\nfamily_name=bytes_sent\ndocumentation=Bytes sent\nsample_name=bytes_sent_total\nsample_labels={\"server\":\"host:8080\"}\nsample_value=12\n",
      "source": "oracle"
    }
  ]
}
