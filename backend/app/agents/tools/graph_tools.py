"""Graph / transmission-chain tool definitions in Claude tool-use format."""

QUERY_GRAPH_OVERVIEW = {
    "name": "query_graph_overview",
    "description": "Retrieve an overview of the financial contagion / transmission graph for a given event. Returns nodes (assets/sectors) and weighted edges.",
    "input_schema": {
        "type": "object",
        "properties": {
            "event_id": {
                "type": "string",
                "description": "The analysis event ID to scope the graph.",
            },
            "depth": {
                "type": "integer",
                "description": "Maximum hop depth from the epicenter node.",
                "default": 3,
            },
        },
        "required": ["event_id"],
    },
}

QUERY_TRANSMISSION_CHAIN = {
    "name": "query_transmission_chain",
    "description": "Trace the transmission chain from a source node to a target node in the financial contagion graph. Returns the path with edge weights and mechanisms.",
    "input_schema": {
        "type": "object",
        "properties": {
            "event_id": {
                "type": "string",
                "description": "The analysis event ID.",
            },
            "source": {
                "type": "string",
                "description": "Source node identifier (e.g. 'US_RATES').",
            },
            "target": {
                "type": "string",
                "description": "Target node identifier (e.g. 'EM_EQUITIES').",
            },
        },
        "required": ["event_id", "source", "target"],
    },
}

GET_NODE_DETAIL = {
    "name": "get_node_detail",
    "description": "Get detailed information about a specific node in the transmission graph, including connections, impact magnitude, and confidence.",
    "input_schema": {
        "type": "object",
        "properties": {
            "event_id": {
                "type": "string",
                "description": "The analysis event ID.",
            },
            "node_id": {
                "type": "string",
                "description": "The node identifier.",
            },
        },
        "required": ["event_id", "node_id"],
    },
}

ALL_GRAPH_TOOLS = [QUERY_GRAPH_OVERVIEW, QUERY_TRANSMISSION_CHAIN, GET_NODE_DETAIL]
