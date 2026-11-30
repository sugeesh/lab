class MedianFinder:

    def __init__(self):
        self.list = []

    def addNum(self, num: int) -> None:
        self.list.append(num)
        self.list.sort()

    def findMedian(self) -> float:

        if (len(self.list) % 2 == 1):
            return self.list[int(len(self.list)/2)]
        first = self.list[int(len(self.list)/2)-1]
        second = self.list[int(len(self.list)/2)]
        return (first + second)/2