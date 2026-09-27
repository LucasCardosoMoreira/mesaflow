from typing import Protocol


class PaymentGateway(Protocol):
    def confirm(self, outcome: str) -> tuple[str, str]: ...


class DemonstrationGateway:
    def confirm(self, outcome: str) -> tuple[str, str]:
        return outcome, "Demonstração — sem cobrança real"


class DeliveryProvider(Protocol):
    def key(self, provider: str, external_id: str) -> str: ...


class DemonstrationDelivery:
    def key(self, provider: str, external_id: str) -> str:
        return f"demo:{provider}:{external_id}"
