"""What a run did, step by step."""


def retrospective(run):
    """The steps of a run in the order they ran, with their time."""
    return [(step["name"], step["seconds"]) for step in ordered(run["steps"], set())]


def ordered(steps, seen):
    return [each for step in steps for each in after(step, steps, seen)]


def after(step, steps, seen):
    if step["name"] in seen:
        return []
    seen.add(step["name"])
    return [*ordered([s for s in steps if s["name"] in step.get("needs", ())], seen), step]


def render(rows):
    """The lines that the retro command prints."""
    return [f"{name}: {seconds} s" for name, seconds in rows]
