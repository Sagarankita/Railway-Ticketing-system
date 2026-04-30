import uuid


class PaymentError(Exception):
    """Raised when payment processing fails."""
    pass


class PaymentController:
    """
    Control object that processes payments.

    Args:
        force_fail (bool): When True, raises PaymentError (for testing).
    """

    def process_payment(self, amount, force_fail=False):
        """
        Process payment for the given amount.

        Returns:
            dict  – payment_id, amount, status  (on success)

        Raises:
            PaymentError – when force_fail is True
        """
        if force_fail:
            raise PaymentError("Payment processing failed. Please try again.")

        payment_id = "PAY" + uuid.uuid4().hex[:8].upper()
        return {
            "payment_id": payment_id,
            "amount":     amount,
            "status":     "Success",
        }
