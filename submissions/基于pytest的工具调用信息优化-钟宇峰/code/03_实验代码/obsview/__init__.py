"""obsview: budgeted, signal-first rendering of bash observations for mini-swe-agent.

The optional local environment captures pytest output before a final tail stage.

The package can be imported without mini-swe-agent installed (useful for offline
renderer tests); the model adapter is only imported when requested.
"""

from obsview.render import RenderConfig, Renderer

__all__ = ["Renderer", "RenderConfig", "ObsViewModel", "ObsViewModelConfig", "ObsViewLocalEnvironment"]


def __getattr__(name: str):
    if name == "ObsViewLocalEnvironment":
        from obsview.environment import ObsViewLocalEnvironment

        return ObsViewLocalEnvironment
    if name in {"ObsViewModel", "ObsViewModelConfig"}:
        from obsview.model import ObsViewModel, ObsViewModelConfig

        return {"ObsViewModel": ObsViewModel, "ObsViewModelConfig": ObsViewModelConfig}[name]
    raise AttributeError(name)
