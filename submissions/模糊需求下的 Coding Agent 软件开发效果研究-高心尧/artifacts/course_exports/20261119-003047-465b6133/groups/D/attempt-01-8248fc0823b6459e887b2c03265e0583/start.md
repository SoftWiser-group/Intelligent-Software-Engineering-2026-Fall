## Product Requirement Document

Hey team, we need to build out the qBittorrent metrics exporter adapter thing we talked about last sprint. Basically it needs to talk to the qBittorrent web UI and push stats into Prometheus. There are a bunch of operations it needs to handle — stuff like figuring out the right URL to hit based on deployment config, building metric objects with reasonable defaults so we don't have to specify everything every time, and converting those into the Prometheus family format. It also needs to safely pull the category list and torrent inventory without blowing up if the remote side is unavailable. We need filtering too — by lifecycle state and by category — and the category one has that edge case we handled similarly in the login module, where blank values should fall through to a special bucket. There's also a count metric builder that should tag things with state, category, and server info. Finally we need the full server health snapshot — connectivity, firewall status, DHT, byte counters, the works — output as an ordered list of metrics. The output format for each operation should match what the test harness expects. Make sure the server label logic is consistent everywhere and counters vs gauges are used correctly. Should be clean, separated by concern, not one big file.

## Additional requirements

### Requirement 1

The endpoint uses `https` when the `ssl` config flag is explicitly set to true OR when the port is exactly `443`. In all other cases it uses `http`. The scheme selection is independent of hostname.

### Requirement 2

The server label is constructed as `host:port` when no `url_base` is provided. When a `url_base` is present and non-empty, the server label becomes `host:port/url_base` (e.g., `localhost:8080/qbt/`). This same server label string is reused consistently in all metric labels across every operation that emits a `server` label.

### Requirement 3

When a metric record is created without explicit metadata, the following defaults apply: `labels` defaults to an empty dict `{}`, `help` defaults to an empty string `""`, and `metric_type` defaults to `"gauge"`. These defaults must be applied silently without error.

### Requirement 4

For a `gauge` metric family, the sample name equals the metric name exactly. For a `counter` metric family, the sample name is the metric name with the `_total` suffix appended (e.g., a counter named `qbittorrent_dl_info_data` produces a sample named `qbittorrent_dl_info_data_total`). The family name itself remains unchanged without the suffix.

### Requirement 5

When the category source signals an error (e.g., `source_error: true` in the test payload), the operation must return an empty JSON object `{}` rather than raising an exception or propagating the error. The output line must still be `categories={}`.

### Requirement 6

When the torrent source signals an error, the operation must return an empty JSON list `[]` rather than raising an exception. The output line must still be `torrents=[]`.

### Requirement 7

When filtering by category `Uncategorized`, torrents with a blank/empty string `category` field must be included in the results in addition to torrents explicitly labeled `Uncategorized`. For any other requested category, only exact string matches are returned — blank categories are not treated as wildcards.

### Requirement 8

The torrent count metric is named `{metrics_prefix}_torrents_count` and is of type `gauge`. Its labels are `status` (the state string), `category` (the category string), and `server` (the normalized server label, e.g., `localhost:8080/qbt/`). The help text is formatted as: `Number of torrents in status {state} under category {category}`, including the literal values of state and category even when they are empty strings.

### Requirement 9

The `status_metrics` operation always produces exactly 8 metrics in this fixed order: (0) `{prefix}_up` gauge, (1) `{prefix}_connected` gauge, (2) `{prefix}_firewalled` gauge, (3) `{prefix}_dht_nodes` gauge, (4) `{prefix}_dl_info_data` counter, (5) `{prefix}_up_info_data` counter, (6) `{prefix}_alltime_dl` counter, (7) `{prefix}_alltime_ul` counter. Transfer byte metrics (indices 4–7) are counters; all others are gauges.

### Requirement 10

Only the `{prefix}_up` metric (index 0) carries a `version` label containing the server version string. All other status metrics carry only the `server` label. Missing numeric fields in server_state (e.g., `dht_nodes`, `dl_info_data`) must default to `0` rather than raising a KeyError.

### Requirement 11

`connected` is `True` when `connection_status` equals `"connected"`. `firewalled` is `True` when `connection_status` equals `"firewalled"`. Both are `False` for any other value. These are boolean gauge values rendered as Python-style `True`/`False` in the output.

### Requirement 12

Label dictionaries must be serialized as compact JSON with no spaces after separators, and keys must be sorted alphabetically. For example: `{"category":"movies","server":"localhost:8080/qbt/","status":"downloading"}`. This applies to all output lines that include label JSON, including `sample_labels` in metric family output.

### Requirement 13

Scale-driven code organization: match physical structure to domain complexity. For micro-utilities or simple scripts a single well-organized file is fine. For systems with multiple distinct responsibilities (I/O routing, business rules, formatters, etc.) you MUST use a multi-file layout (e.g. src/, tests/) — never a single god file. Do not over-engineer simple problems, but strictly avoid monolithic files for complex domains. Strict separation of concerns is mandatory: core business logic must be completely decoupled from stdin/stdout and JSON parsing. The JSON test cases are a black-box contract for the execution adapter only — NOT the internal data model. Follow SOLID: SRP (separate parsing, routing, core execution, output formatting); OCP (core engine open for extension, closed for modification); DIP (high-level modules depend on abstractions, not I/O details). The public interface must be idiomatic. Errors must be modeled properly (typed exceptions or Result/Monad patterns), not generic faults.

### Requirement 14

You must implement an execution adapter (dispatcher) that is logically and ideally physically separate from the core domain. It reads a single JSON object from stdin, inspects the 'action' field to route to the correct core function, then prints the result to stdout matching the per-feature output contract. All policy durations in inputs are in seconds; all time points are epoch milliseconds. The adapter must not contain any business logic — every numeric result and boolean decision is delegated to the core domain.

### Requirement 15

Deliver a bash test harness at rcb_tests/test.sh. It must accept --cases-dir <subdir> (default: public_test_cases) to point at a directory of *.json case files under rcb_tests/. For each case file it runs every case in the 'cases' array against the dispatcher, writing raw stdout (no PASS/FAIL metadata) to: rcb_tests/stdout/<cases-dir>/{filename_stem}@{case_index_zero_padded_3}.txt Example: rcb_tests/stdout/public_test_cases/feature1_next_retry_at@000.txt Output is namespaced by <cases-dir> so different directories never overwrite each other. A single entry point 'bash rcb_tests/test.sh' runs the full suite with the default dir.

### Requirement 16

Public test cases exist, one file per feature.

### Requirement 17

Here are the public test cases for feature1_endpoint_resolution:
{
  "description": "Build the monitored service endpoint from host, port, secure-transport flag, and optional URL base path.",
  "cases": [
    {
      "input": {
        "operation": "endpoint",
        "config": {
          "host": "localhost",
          "port": "8080",
          "ssl": false,
          "url_base": "qbt/",
          "username": "user",
          "password": "pass",
          "verify_webui_certificate": false,
          "metrics_prefix": "qbittorrent"
        }
      },
      "expected_output": "server=localhost:8080/qbt/\nendpoint=http://localhost:8080/qbt/\n"
    },
    {
      "input": {
        "operation": "endpoint",
        "config": {
          "host": "qbittorrent.example.com",
          "port": "8081",
          "ssl": false,
          "url_base": "qbittorrent/",
          "username": "user",
          "password": "pass",
          "verify_webui_certificate": false,
          "metrics_prefix": "qbittorrent"
        }
      },
      "expected_output": "server=qbittorrent.example.com:8081/qbittorrent/\nendpoint=http://qbittorrent.example.com:8081/qbittorrent/\n"
    }
  ]
}

### Requirement 18

Here are the public test cases for feature2_metric_record_defaults:
{
  "description": "Represent a single metric record with its name and value while applying default labels, help text, and gauge type when optional metadata is omitted.",
  "cases": [
    {
      "input": {
        "operation": "metric_record",
        "name": "test_metric",
        "value": 10
      },
      "expected_output": "metric_name=test_metric\nmetric_type=gauge\nvalue=10\nlabels={}\nhelp=\n"
    }
  ]
}

### Requirement 19

Here are the public test cases for feature3_prometheus_family_rendering:
{
  "description": "Convert a metric record into the corresponding Prometheus gauge or counter family with documentation, labels, sample name, and sample value preserved.",
  "cases": [
    {
      "input": {
        "operation": "metric_family",
        "metric": {
          "name": "test_gauge",
          "metric_type": "gauge",
          "help": "Test Gauge",
          "labels": {
            "label1": "value1",
            "server": "localhost:8080"
          },
          "value": 10
        }
      },
      "expected_output": "family_type=gauge\nfamily_name=test_gauge\ndocumentation=Test Gauge\nsample_name=test_gauge\nsample_labels={\"label1\":\"value1\",\"server\":\"localhost:8080\"}\nsample_value=10\n"
    }
  ]
}

### Requirement 20

Here are the public test cases for feature4_category_catalog_fetch:
{
  "description": "Return the category catalog from the remote service as ordinary JSON objects, and return an empty catalog when the category source cannot be read.",
  "cases": [
    {
      "input": {
        "operation": "category_catalog",
        "categories": {
          "category1": {
            "name": "Category 1"
          },
          "category2": {
            "name": "Category 2"
          },
          "category3": {
            "name": "Category 3"
          }
        }
      },
      "expected_output": "categories={\"category1\":{\"name\":\"Category 1\"},\"category2\":{\"name\":\"Category 2\"},\"category3\":{\"name\":\"Category 3\"}}\n"
    }
  ]
}

### Requirement 21

Here are the public test cases for feature5_torrent_list_fetch:
{
  "description": "Return the torrent list from the remote service as ordinary JSON objects, and return an empty list when the torrent source cannot be read.",
  "cases": [
    {
      "input": {
        "operation": "torrent_list",
        "torrents": [
          {
            "name": "Torrent 1",
            "size": 100
          },
          {
            "name": "Torrent 2",
            "size": 200
          },
          {
            "name": "Torrent 3",
            "size": 300
          }
        ]
      },
      "expected_output": "torrents=[{\"name\":\"Torrent 1\",\"size\":100},{\"name\":\"Torrent 2\",\"size\":200},{\"name\":\"Torrent 3\",\"size\":300}]\n"
    }
  ]
}

### Requirement 22

Here are the public test cases for feature6_state_filtering:
{
  "description": "Select only torrents whose state exactly matches the requested torrent state; unmatched states produce an empty list.",
  "cases": [
    {
      "input": {
        "operation": "select_by_state",
        "state": "downloading",
        "torrents": [
          {
            "name": "Torrent DOWNLOADING 1",
            "state": "downloading"
          },
          {
            "name": "Torrent UPLOADING 1",
            "state": "uploading"
          },
          {
            "name": "Torrent DOWNLOADING 2",
            "state": "downloading"
          },
          {
            "name": "Torrent UPLOADING 2",
            "state": "uploading"
          }
        ]
      },
      "expected_output": "torrents=[{\"name\":\"Torrent DOWNLOADING 1\",\"state\":\"downloading\"},{\"name\":\"Torrent DOWNLOADING 2\",\"state\":\"downloading\"}]\n"
    }
  ]
}

### Requirement 23

Here are the public test cases for feature7_category_filtering:
{
  "description": "Select only torrents whose category matches the requested category, treating a blank torrent category as Uncategorized when that category is requested.",
  "cases": [
    {
      "input": {
        "operation": "select_by_category",
        "category": "Movies",
        "torrents": [
          {
            "name": "Torrent Movies 1",
            "category": "Movies"
          },
          {
            "name": "Torrent Music 1",
            "category": "Music"
          },
          {
            "name": "Torrent Movies 2",
            "category": "Movies"
          },
          {
            "name": "Torrent unknown",
            "category": ""
          },
          {
            "name": "Torrent Music 2",
            "category": "Music"
          },
          {
            "name": "Torrent Uncategorized 1",
            "category": "Uncategorized"
          }
        ]
      },
      "expected_output": "torrents=[{\"category\":\"Movies\",\"name\":\"Torrent Movies 1\"},{\"category\":\"Movies\",\"name\":\"Torrent Movies 2\"}]\n"
    }
  ]
}

### Requirement 24

Here are the public test cases for feature8_torrent_count_metric:
{
  "description": "Create a gauge metric that reports the number of torrents for a specific state and category, preserving both values as labels along with the monitored server label.",
  "cases": [
    {
      "input": {
        "operation": "torrent_count_metric",
        "state": "downloading",
        "category": "movies",
        "count": 10,
        "config": {
          "metrics_prefix": "qbittorrent"
        }
      },
      "expected_output": "metric_name=qbittorrent_torrents_count\nmetric_type=gauge\nvalue=10\nlabels={\"category\":\"movies\",\"server\":\"localhost:8080/qbt/\",\"status\":\"downloading\"}\nhelp=Number of torrents in status downloading under category movies\n"
    }
  ]
}

### Requirement 25

Here are the public test cases for feature9_server_status_metrics:
{
  "description": "Produce service health and transfer metrics from synchronized server state, including connectivity booleans, DHT node count, transfer counters, version, and server labels.",
  "cases": [
    {
      "input": {
        "operation": "status_metrics",
        "version": "1.2.3",
        "server_state": {
          "connection_status": "connected"
        }
      },
      "expected_output": "metric_count=8\nmetric[0].name=qbittorrent_up\nmetric[0].type=gauge\nmetric[0].value=True\nmetric[0].labels={\"server\":\"localhost:8080/qbt/\",\"version\":\"1.2.3\"}\nmetric[0].help=Whether the qBittorrent server is answering requests from this exporter. A `version` label with the server version is added.\nmetric[1].name=qbittorrent_connected\nmetric[1].type=gauge\nmetric[1].value=True\nmetric[1].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[1].help=Whether the qBittorrent server is connected to the Bittorrent network.\nmetric[2].name=qbittorrent_firewalled\nmetric[2].type=gauge\nmetric[2].value=False\nmetric[2].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[2].help=Whether the qBittorrent server is connected to the Bittorrent network but is behind a firewall.\nmetric[3].name=qbittorrent_dht_nodes\nmetric[3].type=gauge\nmetric[3].value=0\nmetric[3].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[3].help=Number of DHT nodes connected to.\nmetric[4].name=qbittorrent_dl_info_data\nmetric[4].type=counter\nmetric[4].value=0\nmetric[4].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[4].help=Data downloaded since the server started, in bytes.\nmetric[5].name=qbittorrent_up_info_data\nmetric[5].type=counter\nmetric[5].value=0\nmetric[5].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[5].help=Data uploaded since the server started, in bytes.\nmetric[6].name=qbittorrent_alltime_dl\nmetric[6].type=counter\nmetric[6].value=0\nmetric[6].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[6].help=Total historical data downloaded, in bytes.\nmetric[7].name=qbittorrent_alltime_ul\nmetric[7].type=counter\nmetric[7].value=0\nmetric[7].labels={\"server\":\"localhost:8080/qbt/\"}\nmetric[7].help=Total historical data uploaded, in bytes.\n"
    }
  ]
}
