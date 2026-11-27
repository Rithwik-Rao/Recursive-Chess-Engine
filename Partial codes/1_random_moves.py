import random
import time
import chess

board=chess.Board()

while not board.is_game_over():
    print(board)

    legal_moves=list(board.legal_moves)
    nflm=len(legal_moves)-1

    a=random.randint(0,nflm)
    move=legal_moves[a] 
    board.push(move)
    print("")
    print("")
    time.sleep(2)

print(board)
print(board.result())