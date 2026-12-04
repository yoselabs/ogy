"""The names of ogy's commands, for the text checks below the command line (`ogy.textrefs`): a backticked `ogy <command>` in
the knowledge base names one of them. The command line's parser registers exactly these (a test holds the two equal).

Built here: decision software/writes/decision/addresses-in-text-resolve, answered commands-too.
"""

COMMANDS = frozenset(
    {
        "agent-hook",
        "anchors",
        "answer",
        "check",
        "diagram",
        "diff",
        "dropped",
        "find",
        "glossary",
        "history",
        "hook",
        "impact",
        "init",
        "kinds",
        "mcp",
        "migrate",
        "move",
        "put",
        "remove",
        "reply",
        "review",
        "serve",
        "show",
        "stamp",
        "status",
        "work",
    }
)
