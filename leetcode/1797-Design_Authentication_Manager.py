class AuthenticationManager:

    def __init__(self, timeToLive: int):
        self.tokens = {}
        self.timeToLive = timeToLive

    def generate(self, tokenId: str, currentTime: int) -> None:
        self.tokens[tokenId] = currentTime + self.timeToLive

    def renew(self, tokenId: str, currentTime: int) -> None:
        if (self.validated(tokenId, currentTime)):
            self.tokens[tokenId] = currentTime + self.timeToLive

    def countUnexpiredTokens(self, currentTime: int) -> int:
        count = 0
        for expTime in self.tokens.values():
            if (currentTime < expTime):
                count +=1
        return count

    def validated(self, tokenId: str, currentTime: int)-> bool:
        if (self.tokens.get(tokenId)!= None):
            if (currentTime < self.tokens.get(tokenId)):
                return True
        return False