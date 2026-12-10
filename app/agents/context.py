from app.agents.state import StepResult


def render_context(task: str, steps: list[StepResult]) -> str:
    """Builds the prompt an agent sees: the task, plus every prior agent's
    output in order, so each agent in the pipeline can build on the last.
    """
    lines = [f"Task: {task}"]
    for step in steps:
        lines.append(f"\n[{step['agent']}]\n{step['output']}")
    return "\n".join(lines)
