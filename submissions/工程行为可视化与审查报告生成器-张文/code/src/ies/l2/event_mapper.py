"""EventMapper：把行为事件关联到受影响的项目节点（``mapping_records``）。

与 :class:`~ies.l2.mapper.ChangeMapper` 同构：把一条 L2 行为事件
（``behavior_events``）关联到其 ``target_path`` 对应的文件节点，产出
``source_event_id → target_node_id`` 的 PHYSICAL 映射（§10.13 阶段 3
「事件关联到文件/符号」）。

关联原则（§10.4 视图 B / §10.7 反向跳转）：
- 只有能由 ``target_path`` 唯一确定文件节点的事件才建立关联；
- 进程 / Git 状态等无文件目标的事件**不强行关联**（返回空，前端标「未关联」）；
- 落到**文件级**——无法确定到方法时就停在文件级并明确标注，不编造符号级归属。
"""

from __future__ import annotations

from ies.l2.enums import MappingMethod, MappingStatus, MappingType
from ies.l2.models import BehaviorEvent, MappingRecord, ProjectNode

# event_type → relation_type（DDL 未加 CHECK，沿用 mapper.py 的参考词表）。
_RELATION_BY_EVENT_TYPE = {
    "file.created": "INTRODUCES",
    "file.modified": "MODIFIES",
    "file.deleted": "REMOVES",
    "file.moved": "MOVES",
}
_RELATION_DEFAULT = "AFFECTS"


def _mapping_id(event_id: str, node_id: str) -> str:
    return f"map:{event_id}:{node_id}"


class EventMapper:
    """把行为事件关联到受影响的项目节点。

    用法：:

        mappings = EventMapper().map_event(event, nodes_by_path)

    ``nodes_by_path`` 是 ``relative_path -> ProjectNode`` 的查找表，由调用方
    用 final 快照优先、base 兜底的方式构建（使被删除文件回退到 base 节点）。
    """

    def map_event(
        self,
        event: BehaviorEvent,
        nodes_by_path: dict[str, ProjectNode],
    ) -> list[MappingRecord]:
        """把一条行为事件映射到文件节点，返回 MappingRecord 列表（可为空）。

        事件无 ``target_path`` 或路径解析不到节点时返回空列表（未关联）。
        """
        path = event.target_path
        if not path:
            return []
        node = nodes_by_path.get(path)
        if node is None:
            return []
        relation = _RELATION_BY_EVENT_TYPE.get(event.event_type, _RELATION_DEFAULT)
        return [
            MappingRecord(
                mapping_id=_mapping_id(event.event_id, node.node_id),
                project_id=event.project_id,
                source_event_id=event.event_id,
                target_node_id=node.node_id,
                mapping_type=MappingType.PHYSICAL,
                relation_type=relation,
                mapping_status=MappingStatus.CONFIRMED,
                confidence=1.0,
                method=MappingMethod.RULE,
                rationale=f"{event.event_type} {event.target_path} -> {node.node_id}",
            )
        ]
