# 8.13 Object oriented design and patterns
# Example "wrap" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
class MenuService:
    def __init__(self, failures): self.failures, self.calls = failures, 0
    def get(self, day):
        self.calls += 1
        if self.failures:
            self.failures -= 1
            raise ConnectionError("no answer")
        return f"menu of {day}"

class Log:
    def __init__(self, inner): self.inner, self.lines = inner, []
    def get(self, day):
        self.lines.append(day)
        return self.inner.get(day)

class Cache:
    def __init__(self, inner): self.inner, self.kept = inner, {}
    def get(self, day):
        if day not in self.kept: self.kept[day] = self.inner.get(day)
        return self.kept[day]

class Retry:
    def __init__(self, inner, times=3): self.inner, self.times = inner, times
    def get(self, day):
        for n in range(self.times):
            try:
                return self.inner.get(day)
            except ConnectionError:
                if n == self.times - 1: raise

service = MenuService(failures=2)
log = Log(Cache(Retry(service)))
print(log.get("Monday"), "/", log.get("Monday"))
print("log outside:", len(log.lines), "lines,", service.calls, "real calls")

service = MenuService(failures=2)
log = Log(service)
menu = Cache(Retry(log))
print(menu.get("Monday"), "/", menu.get("Monday"))
print("log inside: ", len(log.lines), "lines,", service.calls, "real calls")
