# 3.4 Type hints in depth: generics, protocols and checkers
# Example "ty_protocol" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from typing import Protocol, runtime_checkable


@runtime_checkable
class Sender(Protocol):                        # any class with this method fits, no inheritance needed
    def send(self, to: str, text: str) -> bool: ...


class Sms:
    def send(self, to: str, text: str) -> bool:
        print(f"SMS to {to}: {text}")
        return True


class Email:
    def send(self, to: str, text: str) -> bool:
        print(f"Email to {to}: {text}")
        return True


class Pigeon:
    def fly(self) -> None: ...


def notify(channel: Sender, to: str) -> bool:
    return channel.send(to, "Your parcel is out for delivery")


print(notify(Sms(), "98xxxxxx01"), notify(Email(), "asha@mail.com"))
print(isinstance(Sms(), Sender), isinstance(Pigeon(), Sender))   # only checks the method names
