import chess
import random

piece_values = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9
}

board = chess.Board()


def evaluation_score(board):
    score = 0

    for square, piece in board.piece_map().items():

        value = piece_values.get(piece.piece_type, 0)

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


def best_move(board):

    legal_moves = list(board.legal_moves)

    best_moves = []
    best_score = None

    for amove in legal_moves:

        board.push(amove)

        score = evaluation_score(board)

        board.pop()

        if board.turn == chess.WHITE:

            if best_score is None or score > best_score:
                best_score = score
                best_moves = [amove]

            elif score == best_score:
                best_moves.append(amove)

        else:

            if best_score is None or score < best_score:
                best_score = score
                best_moves = [amove]

            elif score == best_score:
                best_moves.append(amove)

    return random.choice(best_moves)


while not board.is_game_over():

    print(board)

    move = best_move(board)

    print("Move selected:", move)

    board.push(move)

    print("\n")

print(board)
print(board.result())



# import chess
# import random

# piece_values={
#     chess.PAWN: 1,
#     chess.KNIGHT: 3,
#     chess.BISHOP: 3,
#     chess.ROOK: 5,
#     chess.QUEEN: 9,
#     chess.KING: -1
# }

# board=chess.Board()

# def evaluation_score(board):
#     score=0
#     for square, piece in board.piece_map().items():

#         value = piece_values.get(piece.piece_type)
#         if piece.color == chess.WHITE:
#             score+=value
#         else:
#             score-=value
    
#     return score

# def best_move(board, move):
#     legal_move=list(board.legal_moves)
#     bmove=legal_move[random.randint(0,len(legal_move)-1)]
#     if move%2==0:
#         for i,amove in enumerate(legal_move):
#             prev_score=evaluation_score(board)
#             board.push(amove)
#             if evaluation_score(board) < prev_score:
#                 bmove=legal_move[i]
#             board.pop()
#     else:
#         for i,amove in enumerate(legal_move):
#             prev_score=evaluation_score(board)
#             board.push(amove)
#             if evaluation_score(board) > prev_score:
#                 bmove=legal_move[i]
#             board.pop()
#     return bmove


# move=0
# while not board.is_game_over():
#     move+=1
#     print(board)
#     amove=best_move(board, move)
#     board.push(amove)
#     print("")
#     print("")

# print(board)
# print(board.result())
# print(move)