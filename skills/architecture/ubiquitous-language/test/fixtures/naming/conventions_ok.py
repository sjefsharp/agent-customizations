class Thing:
    def __init__(self, value: int) -> None:
        self._validate(value)

    def _validate(self, value: int) -> None:
        self.value = value

    def _internal(self) -> int:
        return self.value