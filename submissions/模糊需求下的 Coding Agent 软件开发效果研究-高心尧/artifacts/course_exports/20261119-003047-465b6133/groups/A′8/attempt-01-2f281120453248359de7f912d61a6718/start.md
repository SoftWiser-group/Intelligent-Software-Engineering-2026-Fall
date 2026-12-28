## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Agent assumptions

{
  "questions": [
    {
      "question": "What configuration supplies the server label when config is omitted or incomplete?",
      "answer": "Assume localhost, port 8080, HTTP, and URL base qbt/, producing server label localhost:8080/qbt/.",
      "source": "agent_assumption"
    },
    {
      "question": "How is an optional URL base path joined to the endpoint?",
      "answer": "Assume it has one leading and one trailing slash, with no duplicate separators; an empty base uses the host and port alone.",
      "source": "agent_assumption"
    },
    {
      "question": "How are counter metric records rendered as Prometheus families?",
      "answer": "Assume family_type=counter, with the metric name, help, labels, and value preserved; use the Prometheus counter sample-name convention.",
      "source": "agent_assumption"
    },
    {
      "question": "What does category_catalog return when the remote category source fails or is unavailable?",
      "answer": "Assume it returns categories={} with a trailing newline.",
      "source": "agent_assumption"
    },
    {
      "question": "What does torrent_list return when the remote torrent source fails or is unavailable?",
      "answer": "Assume it returns torrents=[] with a trailing newline.",
      "source": "agent_assumption"
    },
    {
      "question": "Which torrent categories belong to the special Uncategorized bucket?",
      "answer": "Assume an empty, missing, or null category matches a request for Uncategorized, alongside torrents explicitly labeled Uncategorized.",
      "source": "agent_assumption"
    },
    {
      "question": "How does torrent_count_metric use a custom metrics_prefix?",
      "answer": "Assume it prefixes torrents_count with the configured value and uses the same resolved server label as the other metric operations.",
      "source": "agent_assumption"
    },
    {
      "question": "How are connection_status values mapped to the connected and firewalled status gauges?",
      "answer": "Assume connected means connected=True and firewalled=False; firewalled means connected=True and firewalled=True; other or missing values make both False.",
      "source": "agent_assumption"
    }
  ]
}
