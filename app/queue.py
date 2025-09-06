import heapq, time

class PriorityEmailQueue:
    def __init__(self):
        self.heap = []
        self.counter = 0  # to stabilize ordering

    def push(self, email):
        # urgent -> 0 (higher priority), not urgent -> 1
        prio = 0 if email.get("urgent") else 1
        self.counter += 1
        item = (prio, -time.time(), self.counter, email["id"])  # urgent first, newest first
        heapq.heappush(self.heap, item)

    def pop(self):
        if not self.heap:
            return None
        return heapq.heappop(self.heap)

    def as_list(self):
        return list(self.heap)
