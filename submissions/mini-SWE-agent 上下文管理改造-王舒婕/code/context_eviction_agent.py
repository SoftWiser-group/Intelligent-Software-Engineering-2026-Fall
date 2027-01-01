"""Mergeable mini-SWE-agent base class for component two."""

from copy import deepcopy
from dataclasses import asdict

from context_eviction import TOKENIZER, EvictionConfig, compact_context
from minisweagent.run.benchmarks.utils.common import ProgressTrackingAgent


class ContextEvictionAgent(ProgressTrackingAgent):
    def __init__(
        self, *args, context_token_budget: int = 12_000, context_keep_recent_turns: int = 2, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.eviction_config = EvictionConfig(context_token_budget, context_keep_recent_turns)
        self.component_events: list[dict] = []
        self.instance_memory: dict = {}
        self.context_queries: list[dict] = []
        self._raw_query_messages: list[dict] | None = None

    def run(self, task: str = "", **kwargs) -> dict:
        self.component_events.clear()
        self.instance_memory.clear()
        self.context_queries.clear()
        return super().run(task, **kwargs)

    @property
    def raw_messages(self) -> list[dict]:
        if self._raw_query_messages is not None:
            return self._raw_query_messages
        return self.messages

    def before_query(self) -> None:
        """Optional experience hook. Append messages and events before building the query view."""

    def query(self) -> dict:
        self.before_query()
        raw = self.messages
        context = compact_context(
            raw,
            self.component_events,
            self.instance_id,
            self.eviction_config,
            query_index=self.n_calls + 1,
        )
        view = deepcopy(context.messages)
        view_size = len(view)
        previous_calls = self.n_calls
        # DefaultAgent owns all limits and appends the response through the usual path.
        self._raw_query_messages = raw
        self.messages = view
        try:
            return super().query()
        finally:
            self.messages = raw
            self._raw_query_messages = None
            raw.extend(view[view_size:])
            if self.n_calls > previous_calls:
                self.component_events.extend(context.events)
                self.context_queries.append(context.metrics | {"message_map": context.message_map})

    def serialize(self, *extra_dicts: dict) -> dict:
        return super().serialize(*extra_dicts, {
            "messages": self.raw_messages,
            "component_events": self.component_events,
            "context_eviction": asdict(self.eviction_config) | {
                "tokenizer": TOKENIZER, "queries": self.context_queries,
            },
        })
