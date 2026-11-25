"""Servis katmanının iş kuralı hataları. Route'lar bunları HTTP yanıtına çevirir."""


class ServiceError(Exception):
    """Tüm iş kuralı hatalarının tabanı. `message` kullanıcıya gösterilebilir."""
    status_code = 400

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field


class NotFoundError(ServiceError):
    status_code = 404


class ConflictError(ServiceError):
    """Kayıt mevcut veriyle çelişiyor (bağlı kayıt, tekrarlanan kod, arşivli ürün…)."""
    status_code = 409


class InsufficientStockError(ConflictError):
    def __init__(self, available: int, requested: int, product_name: str = ""):
        name = f"“{product_name}” için " if product_name else ""
        super().__init__(
            f"Yetersiz stok: {name}mevcut {available} adet, çıkış {requested} adet istendi.",
            field="miktar",
        )
        self.available = available
        self.requested = requested
