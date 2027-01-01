class DataRoomMissingError(Exception):
    pass


class NodeError(Exception):
    pass


class NodeNotFoundError(NodeError):
    def __init__(self) -> None:
        super().__init__("Node not found")


class NodeNameConflictError(NodeError):
    def __init__(self, name: str) -> None:
        super().__init__(f'A file or folder named "{name}" already exists here')


class TreeTooDeepError(NodeError):
    def __init__(self) -> None:
        super().__init__("Folders can't be nested any deeper")


class RootNodeError(NodeError):
    def __init__(self, attempted_action: str) -> None:
        super().__init__(f"A Data Room can't be {attempted_action}")


class NodeMoveIntoOwnSubtreeError(NodeError):
    def __init__(self) -> None:
        super().__init__(
            "A folder can't be moved into itself or one of its own subfolders"
        )
