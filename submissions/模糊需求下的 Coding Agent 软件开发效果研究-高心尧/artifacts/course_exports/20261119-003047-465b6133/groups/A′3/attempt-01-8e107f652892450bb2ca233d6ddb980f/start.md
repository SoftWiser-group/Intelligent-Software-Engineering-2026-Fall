## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Agent assumptions

{
  "questions": [
    {
      "question": "What server label and endpoint should the dispatcher use when endpoint configuration is omitted?",
      "answer": "Assume host=localhost, port=8080, ssl=false, and url_base=qbt/, yielding server=localhost:8080/qbt/ and endpoint=http://localhost:8080/qbt/. The count and status examples use that server label without endpoint settings.",
      "source": "agent_assumption"
    },
    {
      "question": "Which torrent category values belong to the Uncategorized bucket?",
      "answer": "Assume an empty string, null, or missing category belongs to Uncategorized; a literal Uncategorized value also matches. Other category names require an exact match.",
      "source": "agent_assumption"
    },
    {
      "question": "How should connection_status determine the status metrics?",
      "answer": "Assume connected is true for connected and firewalled, firewalled is true only for firewalled, and both are false for other statuses. Missing numeric server-state fields default to 0.",
      "source": "agent_assumption"
    }
  ]
}
