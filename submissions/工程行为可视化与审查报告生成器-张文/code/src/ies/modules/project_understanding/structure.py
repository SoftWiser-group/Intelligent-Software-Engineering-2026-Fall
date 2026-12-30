"""M1 项目结构：从快照提取目录/模块/类/函数（跨语言，经解析器注册表）。"""

from pydantic import BaseModel, Field

from ies.modules.project_understanding.parsers import get_parser
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


class ModuleInfo(BaseModel):
    """单个代码模块的结构信息（顶层类 / 顶层函数 / import）。"""

    path: str
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)
    imports: list[str] = Field(default_factory=list)


class ProjectStructure(BaseModel):
    """项目结构：所有模块的结构信息集合。"""

    root: str = ""
    modules: list[ModuleInfo] = Field(default_factory=list)

    def module_by_path(self, path: str) -> ModuleInfo | None:
        for m in self.modules:
            if m.path == path:
                return m
        return None


class ProjectStructureExtractor:
    """项目结构提取器。"""

    @staticmethod
    def extract(snapshot: WorkspaceSnapshot) -> ProjectStructure:
        modules: list[ModuleInfo] = []
        for path in sorted(snapshot.files):
            parser = get_parser(path)
            if parser is None:
                continue  # 非代码文件 / 尚无解析器的语言
            parsed = parser.parse(snapshot.files[path])
            modules.append(
                ModuleInfo(
                    path=path,
                    classes=[s.name for s in parsed.symbols if s.kind == "CLASS"],
                    functions=[s.name for s in parsed.symbols if s.kind == "FUNCTION"],
                    imports=[i.target for i in parsed.imports],
                )
            )
        return ProjectStructure(root=snapshot.root, modules=modules)
