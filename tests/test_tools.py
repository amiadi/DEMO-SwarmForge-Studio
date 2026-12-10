from app.tools import ToolSpec, to_openai_schema


def test_to_openai_schema_shape():
    tool = ToolSpec(
        name="get_weather",
        description="Get the weather for a city.",
        parameters={
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
        handler=lambda args: f"sunny in {args['city']}",
    )

    schema = to_openai_schema(tool)

    assert schema == {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the weather for a city.",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    }


def test_tool_handler_runs():
    tool = ToolSpec(
        name="add",
        description="Add two numbers.",
        parameters={"type": "object", "properties": {}},
        handler=lambda args: str(args["a"] + args["b"]),
    )
    assert tool.handler({"a": 2, "b": 3}) == "5"
