"""EventBus：事件分发（M1 / M2 订阅）。"""

from collections.abc import Callable

from ies.core import Event

Handler = Callable[[Event], None]


class EventBus:
    """简单同步事件总线：订阅者按注册顺序收到每一条事件。"""

    def __init__(self) -> None:
        self._handlers: list[Handler] = []

    def subscribe(self, handler: Handler) -> None:
        self._handlers.append(handler)

    def publish(self, event: Event) -> None:
        for handler in self._handlers:
            handler(event)

    def publish_all(self, events: list[Event]) -> None:
        for event in events:
            self.publish(event)
