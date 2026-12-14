# balance_observer.py


class IBalanceObserver:
    def update(self, balance, transaction):
        """Handle balance updates."""
        raise NotImplementedError("Subclasses must implement update method.")


class PrintObserver(IBalanceObserver):
    def update(self, balance, transaction):
        """Print the transaction and updated balance."""
        print(f"{transaction} | Balance: ${balance:.2f}")


class LowBalanceAlertObserver(IBalanceObserver):
    def __init__(self, threshold):
        self.threshold = threshold
        self.alert_triggered = False

    def update(self, balance, transaction):
        """Alert if the balance is below the threshold."""
        self.alert_triggered = balance < self.threshold

        if self.alert_triggered:
            print(
                f"Low balance alert: ${balance:.2f} "
                f"is below ${self.threshold:.2f}"
            )
